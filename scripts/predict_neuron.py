
import os
import sys
import json
import numpy as np
import subprocess
import argparse
import glob
from collections import Counter
# For VLM API (Assuming you have litellm, google-genai, or openai installed. Here we use google-genai as an example)
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("Please install google-genai: uv pip install google-genai")
    
from batch_extract import get_mesh, extract_features

def standardize_features(features):
    """Log space is better for huge variance like vertices (10k vs 2M) and chunks (1 vs 1000)"""
    return np.array([
        np.log1p(features.get('vertex_count', 0)),
        np.log1p(features.get('chunk_count', 0)),
        features.get('max_extent', 0) / 100.0  # simple scaling
    ])

def fetch_and_prepare_target(root_id: int):
    print(f"\n[1/4] Preparing Target Neuron: {root_id}")
    # 1. Download Mesh & Extract Features
    tm = get_mesh(root_id)
    if not tm:
        raise ValueError(f"Could not load or download mesh for {root_id}")
    
    features = extract_features(tm)
    print(f"  -> Features Extracted: Vertices={features['vertex_count']}, Chunks={features['chunk_count']}, Max Extent={features['max_extent']:.1f}")
    
    # 2. Capture Screenshots
    print(f"  -> Rendering Screenshots...")
    res = subprocess.run([sys.executable, "scripts/capture_mesh.py", str(root_id)], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"  Warning: screenshot capture had issues: {res.stderr}")
        
    images = [
        f"neuron_{root_id}_view1.png",
        f"neuron_{root_id}_view2.png",
        f"neuron_{root_id}_view3.png"
    ]
    return features, images

def find_geometric_neighbors(target_features, k=3, data_dir="data"):
    print("\n[2/4] Performing Geometric Topology RAG (KNN)...")
    reference_data = []
    
    # Load all json features from data directory
    for class_name in ['glia', 'fragment', 'complete']:
        class_dir = os.path.join(data_dir, class_name)
        if not os.path.exists(class_dir):
            continue
            
        for file in glob.glob(os.path.join(class_dir, "*.json")):
            with open(file, 'r') as f:
                ref = json.load(f)
                ref['class'] = class_name
                reference_data.append(ref)
                
    if not reference_data:
        print("  Warning: No reference data found in 'data/' directory. Proceeding Zero-Shot.")
        return []

    target_vec = standardize_features(target_features)
    
    # Calculate Euclidean distance in topology space
    distances = []
    for ref in reference_data:
        ref_vec = standardize_features(ref)
        dist = np.linalg.norm(target_vec - ref_vec)
        distances.append((dist, ref))
        
    # Sort and take top K
    distances.sort(key=lambda x: x[0])
    top_k = [x[1] for x in distances[:k]]
    
    print(f"  -> Found {len(top_k)} closest morphological matches.")
    for i, match in enumerate(top_k):
        print(f"    Match {i+1}: {match['class'].upper()} (ID: {match['root_id']}) - Distance: {distances[i][0]:.2f}")
    
    return top_k

def invoke_vlm(prompt: str, image_paths: list, num_ensembles=5):
    print(f"\n[3/4] Invoking VLM with {num_ensembles} Ensembles (Diagnostic CoT)...")
    try:
        # Initialize Gemini Client (requires GEMINI_API_KEY env var)
        client = genai.Client()
    except Exception as e:
        print(f"VLM Setup failed: {e}. Ensure GEMINI_API_KEY is set.")
        return []

    # Upload local files to Gemini
    uploaded_files = []
    for img_path in image_paths:
        if os.path.exists(img_path):
            uploaded_files.append(client.files.upload(file=img_path))
            
    contents = [prompt] + uploaded_files
    
    predictions = []
    for i in range(num_ensembles):
        print(f"  -> Running Inference Thread {i+1} / {num_ensembles}...", end="", flush=True)
        try:
            response = client.models.generate_content(
                model='gemini-2.5-pro', # Use latest pro model for complex reasoning
                contents=contents,
                config=types.GenerateContentConfig(
                    temperature=0.7, # Introduce slight variance for ensemble voting
                ),
            )
            # Parse Conclusion
            text = response.text
            pred = "unknown"
            if "[CONCLUSION: GLIA]" in text.upper(): pred = "GLIA"
            elif "[CONCLUSION: FRAGMENT]" in text.upper(): pred = "FRAGMENT"
            elif "[CONCLUSION: COMPLETE]" in text.upper(): pred = "COMPLETE"
            
            predictions.append(pred)
            print(f" [Decided: {pred}]")
            
        except Exception as e:
            print(f" [Failed: {e}]")
            
    # Cleanup files on API side
    for f in uploaded_files:
        client.files.delete(name=f.name)
        
    return predictions

def main(root_id: int):
    # 1. Fetch & Extract
    target_features, target_images = fetch_and_prepare_target(root_id)
    
    # 2. RAG Retrieval
    neighbors = find_geometric_neighbors(target_features, k=3)
    
    # 3. Construct Prompt
    prompt = f"""You are a computational neurobiologist classifying a candidate 3D brain mesh.
Your task is to classify the target object into one of three categories: GLIA, FRAGMENT, or COMPLETE.

TARGET OBJECT METADATA:
- Vertex Count: {target_features['vertex_count']}
- Mesh Fragmentation (Num disconnected chunks): {target_features['chunk_count']}
- Max Extent (microns): {target_features['max_extent']:.1f}

"""
    if neighbors:
        prompt += "Context: Here are mathematically similar known objects from our database for reference:\n"
        for ref in neighbors:
            prompt += f"- Known {ref['class'].upper()}: Vertices={ref['vertex_count']}, Chunks={ref['chunk_count']}\n"
            
    prompt += """
Please analyze the provided screenshots of the TARGET OBJECT alongside its metadata. 
Diagnostic Chain of Thought (MANDATORY):
1. Analyze the vertex count and chunk count. (e.g. Glia often have >1M vertices and >100 chunks due to messy ensheathing membranes in segmentation. Fragments are very small. Complete neurons are highly contiguous, 1-10 chunks).
2. Analyze the visual morphology in the images (Is it 'foamy'/sponge-like? Or does it have clean, tapering, wire-like dendritic branches?).
3. Compare the target features against the nearest neighbors provided in the context.

You MUST end your response with exactly ONE of the following tags:
[CONCLUSION: GLIA]
[CONCLUSION: FRAGMENT]
[CONCLUSION: COMPLETE]
"""

    # 4. Ensemble Prediction
    preds = invoke_vlm(prompt, target_images, num_ensembles=5)
    
    # 5. Calculate Final Probabilities
    print("\n[4/4] Final Probabilities Calculated via Ensemble Voting:")
    if not preds:
        print("Error: No predictions returned.")
        return
        
    counts = Counter(preds)
    total = len(preds)
    for cls in ["GLIA", "FRAGMENT", "COMPLETE"]:
        prob = counts.get(cls, 0) / total
        print(f"  Score_{cls.capitalize()}: {prob:.2f}")
        
    consensus = counts.most_common(1)[0][0]
    print(f"\n=> SYSTEM CLASSIFICATION: {consensus}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate a neuron mesh using VLM and Geometric RAG")
    parser.add_argument("root_id", type=int, help="The CAVE root_id of the neuron segment.")
    args = parser.parse_args()
    
    main(args.root_id)
