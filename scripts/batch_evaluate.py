"""
batch_evaluate.py
Automates the evaluation of multiple neurons and generates a markdown report.
"""
import os, sys, json, gc, glob, subprocess
import numpy as np
import pandas as pd
from collections import Counter
from google import genai
from google.genai import types

# Add parent dir to path for imports
sys.path.insert(0, os.path.dirname(__file__))
from batch_extract import get_mesh, extract_features

API_KEY = os.environ.get('GEMINI_API_KEY', 'your_gemini_api_key')
NEURON_IDS = [
    648518347421438200, 648518347452834255, 648518347465528466, 
    648518347480818470, 648518347488449998, 648518347489571245, 
    648518347518929428, 648518347545311156, 648518347546382206, 
    648518347547441890, 648518347567523114, 648518347606711839, 
    648518347682574910, 648518347759129122
]

REPORT_FILE = 'evaluation_report.md'
ARTIFACT_DIR = '/Users/paultang/.gemini/antigravity/brain/dc40796d-aac8-43d5-a018-6b1d23212faa/'

os.environ['GEMINI_API_KEY'] = API_KEY

def log_vec(f):
    return np.array([
        np.log1p(f.get('vertex_count', 0)),
        np.log1p(f.get('chunk_count', 0)),
        f.get('max_extent', 0) / 100.0,
    ])

def get_neighbors(features):
    target_vec = log_vec(features)
    refs = []
    # Use real datasets cleaned earlier
    for cat in ['glia', 'complete', 'fragment']:
        for jf in glob.glob(f'data/{cat}/*.json'):
            with open(jf) as f:
                d = json.load(f)
            d['_class'] = cat
            refs.append(d)
    
    if not refs:
        return []

    dists = sorted([(np.linalg.norm(target_vec - log_vec(r)), r) for r in refs], key=lambda x: x[0])
    return [r for d, r in dists[:3]]

def run_vlm_ensemble(root_id, features, neighbors):
    client = genai.Client(api_key=API_KEY)
    
    neighbor_lines = []
    for r in neighbors:
        neighbor_lines.append(f"- {r['_class'].upper()}: {r['vertex_count']:,} verts, {r['chunk_count']} chunks")
    neighbor_ctx = '\n'.join(neighbor_lines)
    
    prompt = f'''You are a computational neurobiologist classifying a 3D brain mesh segment from the Aedes mosquito brain.
Classify the TARGET SEGMENT into exactly one of: GLIA, FRAGMENT, or COMPLETE.

TARGET SEGMENT GEOMETRY:
- Vertex Count : {features['vertex_count']:,}
- Disconnected Chunks : {features['chunk_count']}
- Max Bounding Box Extent : {features['max_extent']:.1f} micrometers

REFERENCE EXAMPLES (3 nearest geometric neighbors):
{neighbor_ctx}

DIAGNOSTIC CHAIN-OF-THOUGHT (mandatory):
1. SIZE CHECK: Compare scale to fragments (<50k verts), glia (spongy, many chunks), and complete neurons (branchy).
2. VISUAL MORPHOLOGY: Look for wire-like dendritic/axonal branches (=COMPLETE), foamy/spongy texture (=GLIA), or tiny isolated blob (=FRAGMENT).
3. NEIGHBOR CONTEXT: How similar is this to the matches?

End your response with EXACTLY one of:
[CONCLUSION: GLIA]
[CONCLUSION: FRAGMENT]
[CONCLUSION: COMPLETE]
'''
    # Upload images
    images = [f'neuron_{root_id}_view{v}.png' for v in [1,2,3]]
    uploaded = []
    for img in images:
        if os.path.exists(img):
            uploaded.append(client.files.upload(file=img))
    
    if not uploaded:
        return None, {}

    predictions = []
    for i in range(5):
        try:
            resp = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[prompt] + uploaded,
                config=types.GenerateContentConfig(temperature=0.6),
            )
            text = resp.text.upper()
            if '[CONCLUSION: GLIA]' in text:      pred = 'GLIA'
            elif '[CONCLUSION: FRAGMENT]' in text: pred = 'FRAGMENT'
            elif '[CONCLUSION: COMPLETE]' in text: pred = 'COMPLETE'
            else: pred = 'UNKNOWN'
            predictions.append(pred)
        except Exception as e:
            print(f"Error during VLM call for {root_id}: {e}")
    
    # Clean up files
    for f in uploaded:
        try: client.files.delete(name=f.name)
        except: pass

    if not predictions:
        return None, {}
        
    counts = Counter(predictions)
    return counts.most_common(1)[0][0], counts

def main():
    if not os.path.exists(REPORT_FILE):
        with open(REPORT_FILE, 'w') as f:
            f.write("# Neuron Evaluation Report\n\n")

    # Keep track of already processed IDs in the report
    processed = set()
    if os.path.exists(REPORT_FILE):
        with open(REPORT_FILE, 'r') as f:
            content = f.read()
            for root_id in NEURON_IDS:
                if f"Neuron {root_id}" in content:
                    processed.add(root_id)

    for root_id in NEURON_IDS:
        if root_id in processed:
            print(f"Skipping {root_id} (already in report).")
            continue
            
        print(f"\nProcessing {root_id}...")
        
        # 1. Mesh & Features
        tm = get_mesh(root_id)
        if not tm:
            print(f"  Skipping {root_id}: Mesh not found.")
            continue
        features = extract_features(tm)
        del tm; gc.collect()
        
        # 2. Screenshots
        print("  Rendering screenshots...")
        subprocess.run([sys.executable, 'scripts/capture_mesh.py', str(root_id)], capture_output=True)
        
        # 3. Copy screenshots to artifact dir
        img_paths = []
        for v in [1,2,3]:
            src = f'neuron_{root_id}_view{v}.png'
            dst = os.path.join(ARTIFACT_DIR, src)
            if os.path.exists(src):
                subprocess.run(['cp', src, dst])
                img_paths.append(src) # Keep relative for markdown if needed or use file://

        # 4. KNN
        neighbors = get_neighbors(features)
        
        # 5. VLM Ensemble
        print("  Running VLM ensemble...")
        final_class, counts = run_vlm_ensemble(root_id, features, neighbors)
        
        if not final_class:
            print(f"  Failed VLM for {root_id}")
            continue

        # 6. Report Append
        print(f"  Result: {final_class} ({counts.get(final_class,0)}/5 votes)")
        with open(REPORT_FILE, 'a') as f:
            f.write(f"## Neuron {root_id}\n\n")
            f.write(f"- **Final Classification**: **{final_class}**\n")
            f.write(f"- **Confidence**: {counts.get(final_class, 0)/5:.2f} ({counts.get(final_class, 0)}/5 votes)\n\n")
            f.write("### Geometric Data\n")
            f.write(f"| Metric | Value |\n|---|---|\n")
            f.write(f"| Vertex Count | {features['vertex_count']:,} |\n")
            f.write(f"| Chunk Count | {features['chunk_count']} |\n")
            f.write(f"| Max Extent | {features['max_extent']:.1f} µm |\n\n")
            
            f.write("### Nearest Neighbors\n")
            for r in neighbors:
                f.write(f"- {r['_class'].upper()}: {r['vertex_count']:,} verts, {r['chunk_count']} chunks, root={r['root_id']}\n")
            f.write("\n")

            f.write("### Screenshots\n\n")
            f.write("````carousel\n")
            for i, p in enumerate(img_paths):
                # Use absolute path for embedding in artifacts
                abs_p = os.path.join(ARTIFACT_DIR, p)
                f.write(f"![View {i+1}](file://{abs_p})\n")
                if i < len(img_paths) - 1:
                    f.write("<!-- slide -->\n")
            f.write("````\n\n")
            f.write("---\n\n")

    print("\nBatch processing complete! Report saved to", REPORT_FILE)

if __name__ == '__main__':
    main()
