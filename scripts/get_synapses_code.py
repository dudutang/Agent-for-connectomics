import caveclient
import pandas as pd

# Initialize the client for the wclee_aedes_brain datastack
client = caveclient.CAVEclient("wclee_aedes_brain")
# Set the neuron root ID you want to query
neuron_id = 648518347563802286  # Replaced with the requested ID

print(f"Querying synapses for neuron ID: {neuron_id}")
# Get synapses where this neuron is transmitting the signal (pre-synaptic)
synapses_out = client.materialize.synapse_query(pre_ids=neuron_id)

print(f"Found {len(synapses_out)} output synapses.")
display(synapses_out.head())
# Get synapses where this neuron is receiving the signal (post-synaptic)
synapses_in = client.materialize.synapse_query(post_ids=neuron_id)

print(f"Found {len(synapses_in)} input synapses.")
display(synapses_in.head())
# Since the `nglui` helper is hanging on this heavy dataset, let's build the URL manually!
import urllib.parse
import json

def build_ng_url(root_id):
    # Base neuroglancer state dictionary
    state = {
      "dimensions": {"x": [1.6e-08, "m"], "y": [1.6e-08, "m"], "z": [4.5e-08, "m"]},
      "position": [20922.0, 14675.0, 5567.0],
      "crossSectionScale": 1.0,
      "projectionScale": 50000.0,
      "layers": [
        {
          "type": "image",
          "source": "precomputed://gs://zetta_lee_mosquito_001_alignment_central/img/v2_sharded",
          "name": "imagery"
        },
        {
          "type": "segmentation",
          "source": "graphene://middleauth+https://cave.fanc-fly.com/segmentation/table/wclee_aedes_brain",
          "segments": [str(root_id)],
          "name": "segmentation"
        }
      ],
      "layout": "xy-3d"
    }
    
    # Convert state to JSON, encode it, and append it to the cave-explorer domain
    json_state = json.dumps(state)
    encoded_state = urllib.parse.quote(json_state)
    return f"https://spelunker.cave-explorer.org/#!{encoded_state}"

print("Neuroglancer URL for the selected neuron:")
url = build_ng_url(neuron_id)
print(url)

import os
import cloudvolume
import trimesh

# Tell cloud-volume not to search for Google Cloud permission files
os.environ['CLOUDVOLUME_USE_ANONYMOUS'] = "1"

print(f"Fetching full 3D Mesh for {neuron_id} (this is a massive file, please wait 30-60 secs)...")

try:
    # We bypass meshparty here and use the raw cloud-volume pipe since it is often faster for large files
    cv_path = client.info.segmentation_source()
    cv = cloudvolume.CloudVolume(cv_path, use_https=True)
    
    # This downloads the multi-resolution mesh fragments and stitches them
    mesh_dict = cv.mesh.get(neuron_id)
    
    m = mesh_dict[neuron_id]
    print(f"\nSuccess! Downloaded {len(m.vertices):,} vertices and {len(m.faces):,} faces.")
    
    # Convert to a trimesh object to easily save it to disk
    # Scale from nanometers down to micrometers for manageable sizes
    scaled_vertices = m.vertices / 1000.0
    tm = trimesh.Trimesh(vertices=scaled_vertices, faces=m.faces)
    
    filename = f"neuron_{neuron_id}.obj"
    tm.export(filename)
    print(f"\nSaved 3D Model to: {filename} in your current folder!")
    
except Exception as e:
    print(f"Mesh download failed: {e}")
import plotly.graph_objects as go
import numpy as np

if 'tm' not in locals():
    print("Please run the mesh download cell first!")
else:
    v = tm.vertices
    f = tm.faces
    
    # --- Step 1: Query CAVE for the nucleus/soma location ---
    soma_trace = None
    soma_status = "No soma found in nuclei_v1_aedes table."
    try:
        nuclei_df = client.materialize.query_table(
            'nuclei_v1_aedes',
            filter_equal_dict={'pt_root_id': neuron_id}
        )
        if len(nuclei_df) > 0:
            # pt_position is in voxel units [x, y, z] at 16x16x45 nm resolution
            pos_vox = nuclei_df.iloc[0]['pt_position']
            # Convert from voxels to micrometers (same scaling as the mesh)
            soma_nm = np.array([pos_vox[0] * 16, pos_vox[1] * 16, pos_vox[2] * 45])
            soma_um = soma_nm / 1000.0
            soma_status = f"Soma found at voxel {pos_vox} → {soma_um.round(1)} um"
            soma_trace = go.Scatter3d(
                x=[soma_um[0]], y=[soma_um[1]], z=[soma_um[2]],
                mode='markers',
                marker=dict(size=12, color='red', symbol='circle', opacity=1.0),
                name='Cell Body (Soma)'
            )
        else:
            soma_status = "Neuron has no matching nucleus in the nuclei_v1_aedes table."
    except Exception as e:
        soma_status = f"Could not query soma table: {e}"
    
    print(soma_status)
    
    # --- Step 2: Build the 3D mesh plot ---
    traces = [
        go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2],
            i=f[:, 0], j=f[:, 1], k=f[:, 2],
            color='lightblue',
            opacity=0.9,
            name='Neuron Mesh',
            lighting=dict(ambient=0.3, diffuse=0.8, specular=0.5, roughness=0.5),
            lightposition=dict(x=100, y=200, z=0)
        )
    ]
    if soma_trace:
        traces.append(soma_trace)
    
    fig = go.Figure(data=traces)
    fig.update_layout(
        title=f"3D Mesh + Soma: Neuron {neuron_id}",
        scene=dict(
            xaxis_title='X (um)',
            yaxis_title='Y (um)',
            zaxis_title='Z (um)',
            bgcolor='black',
            aspectmode='data'
        ),
        paper_bgcolor='black',
        font_color='white',
        legend=dict(bgcolor='rgba(0,0,0,0.5)')
    )
    fig.show()
import os
import io
import numpy as np
import plotly.graph_objects as go
from google import genai
from google.genai import types as genai_types
from PIL import Image

# --- Configuration ---
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY_HERE"  # Replace with your key from aistudio.google.com
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

def render_neuron_view(tm, camera):
    """Render the mesh from a given camera angle and return a PIL Image."""
    v = tm.vertices
    f = tm.faces
    fig = go.Figure(data=[
        go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2],
            i=f[:, 0], j=f[:, 1], k=f[:, 2],
            color='cyan', opacity=1.0,
            lighting=dict(ambient=0.4, diffuse=0.9, specular=0.3),
        )
    ])
    fig.update_layout(
        scene=dict(camera=camera, bgcolor='black', aspectmode='data',
                   xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False)),
        paper_bgcolor='black',
        margin=dict(l=0, r=0, t=0, b=0)
    )
    img_bytes = fig.to_image(format='png', width=600, height=600)
    return Image.open(io.BytesIO(img_bytes))

def ai_detect_soma(tm, nid):
    """Render 3 views and ask Gemini if there's a soma."""
    print(f"Rendering 3 views of neuron {nid}...")
    
    cameras = [
        dict(eye=dict(x=2, y=0, z=0), up=dict(x=0, y=0, z=1)),
        dict(eye=dict(x=0, y=2, z=0), up=dict(x=0, y=0, z=1)),
        dict(eye=dict(x=1.2, y=1.2, z=1.2), up=dict(x=0, y=0, z=1))
    ]
    
    images = []
    for i, cam in enumerate(cameras):
        print(f"  Rendering view {i+1}/3...")
        img = render_neuron_view(tm, cam)
        img.save(f"neuron_{nid}_view{i+1}.png")
        images.append(img)
    
    print("\nSending images to Gemini Vision...")
    
    prompt = """
    These are 3 views (side, front, isometric) of a 3D neuron mesh from an electron microscopy connectome.
    
    A 'cell body' or 'soma' is a large, rounded, bulbous blob where the nucleus lives.
    It is much larger and rounder than the thin axon/dendrite branches extending from it.

    Please answer:
    1. Does this neuron appear to have a cell body (soma)?
    2. If yes: where is it (left/right/center, top/bottom, which view)?
    3. If no: what do you see (thin branches only, fragment, etc.)?
    4. Confidence: LOW / MEDIUM / HIGH

    Format:
    Has soma: [YES/NO]
    Location: [description or N/A]
    Confidence: [LOW/MEDIUM/HIGH]
    Reasoning: [1-2 sentences]
    """

    # Build content parts: prompt text + 3 images
    contents = [prompt]
    for img in images:
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        contents.append(genai_types.Part.from_bytes(data=buf.getvalue(), mime_type='image/png'))

    response = gemini_client.models.generate_content(
        model='gemini-2.0-flash',
        contents=contents
    )
    return response.text

# --- Run the analysis ---
if 'tm' in locals():
    result = ai_detect_soma(tm, neuron_id)
    print("\n======= Gemini Vision Analysis =======")
    print(result)
else:
    print("Please run the mesh download cell first so 'tm' is defined!")
