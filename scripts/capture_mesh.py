import sys
import os
import io
import argparse
import caveclient
import cloudvolume
import trimesh
import plotly.graph_objects as go
from PIL import Image

def download_mesh(neuron_id, output_dir="."):
    """Downloads the 3D mesh for a given neuron ID using cloudvolume."""
    print(f"Initializing CAVEclient for wclee_aedes_brain...")
    client = caveclient.CAVEclient("wclee_aedes_brain")
    
    filename = os.path.join(output_dir, f"neuron_{neuron_id}.obj")
    if os.path.exists(filename):
        print(f"Mesh already exists at: {filename}. Loading from disk...")
        tm = trimesh.load(filename)
    else:
        print(f"Fetching full 3D Mesh for {neuron_id} (this is a massive file, please wait 30-60 secs)...")
        os.environ['CLOUDVOLUME_USE_ANONYMOUS'] = "1"
        
        try:
            cv_path = client.info.segmentation_source()
            cv = cloudvolume.CloudVolume(cv_path, use_https=True)
            
            mesh_dict = cv.mesh.get(neuron_id)
            m = mesh_dict[neuron_id]
            print(f"Success! Downloaded {len(m.vertices):,} vertices and {len(m.faces):,} faces.")
            
            # Convert to a trimesh object to easily save it to disk
            # Scale from nanometers down to micrometers for manageable sizes
            scaled_vertices = m.vertices / 1000.0
            tm = trimesh.Trimesh(vertices=scaled_vertices, faces=m.faces)
            
            tm.export(filename)
            print(f"Saved 3D Model to: {filename}")
            
        except Exception as e:
            print(f"Mesh download failed: {e}")
            return None

    # Simplify mesh if it is too massive for Plotly to render easily
    vertex_count = len(tm.vertices)
    if vertex_count > 500000:
        print(f"Mesh is very large ({vertex_count:,} vertices). Simplifying to ~500,000 vertices for faster rendering...")
        ratio = 500000.0 / vertex_count
        tm = tm.simplify_quadric_decimation(face_count=int(len(tm.faces) * ratio))
        print(f"Simplified mesh to {len(tm.vertices):,} vertices.")

    return tm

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
    img_bytes = fig.to_image(format='png', width=800, height=800)
    return Image.open(io.BytesIO(img_bytes))

def capture_screenshots(tm, neuron_id, output_dir="."):
    """Renders the mesh from 3 different viewpoints."""
    print(f"Rendering 3 views of neuron {neuron_id}...")
    
    cameras = [
        dict(eye=dict(x=3, y=0, z=0), up=dict(x=0, y=0, z=1)),
        dict(eye=dict(x=0, y=3, z=0), up=dict(x=0, y=0, z=1)),
        dict(eye=dict(x=2.0, y=2.0, z=2.0), up=dict(x=0, y=0, z=1))
    ]
    
    images = []
    for i, cam in enumerate(cameras):
        print(f"  Rendering view {i+1}/3...")
        try:
            img = render_neuron_view(tm, cam)
            out_path = os.path.join(output_dir, f"neuron_{neuron_id}_view{i+1}.png")
            img.save(out_path)
            print(f"  Saved {out_path}")
            images.append(out_path)
        except Exception as e:
            print(f"  Failed to render view {i+1}: {e}")
            
    return images

def main():
    parser = argparse.ArgumentParser(description="Download and render 3D mesh of a neuron.")
    parser.add_argument("neuron_id", type=int, help="The ID of the neuron to process")
    parser.add_argument("--outdir", type=str, default=".", help="Directory to save the OBJ and PNGs")
    args = parser.parse_args()

    tm = download_mesh(args.neuron_id, args.outdir)
    if tm is not None:
        images = capture_screenshots(tm, args.neuron_id, args.outdir)
        print("Done!")

if __name__ == "__main__":
    main()
