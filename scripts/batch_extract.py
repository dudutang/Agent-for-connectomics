
import json
import os
import sys
import tracemalloc
import gc
import trimesh
import cloudvolume
import glob
from typing import Dict, Any

def get_mesh(root_id: int):
    file_path = f"neuron_{root_id}.obj"
    if os.path.exists(file_path):
        return trimesh.load(file_path)

    try:
        import caveclient
        client = caveclient.CAVEclient("wclee_aedes_brain")
        client.auth.save_token(token=os.environ.get("CAVE_TOKEN", "YOUR_TOKEN_HERE"), overwrite=True)
        
        os.environ['CLOUDVOLUME_USE_ANONYMOUS'] = "1"
        cv_path = client.info.segmentation_source()
        cv = cloudvolume.CloudVolume(cv_path, use_https=True)
        
        # Use ONLY the exact root_id from the table — no ID resolution
        mesh_dict = cv.mesh.get(root_id)
        if not mesh_dict or root_id not in mesh_dict:
            return None
            
        m = mesh_dict[root_id]
        scaled_vertices = m.vertices / 1000.0
        tm = trimesh.Trimesh(vertices=scaled_vertices, faces=m.faces)
        tm.export(file_path)
        return tm
    except Exception as e:
        print(f"  Skipping {root_id}: {e}")
        return None

def extract_features(tm: trimesh.Trimesh) -> Dict[str, Any]:
    # Compute topological and geometric features
    v_count = len(tm.vertices)
    
    chunks = tm.split()
    chunk_count = len(chunks)
    
    extents = tm.extents 
    
    return {
        "vertex_count": int(v_count),
        "chunk_count": int(chunk_count),
        "extent_x": float(extents[0]),
        "extent_y": float(extents[1]),
        "extent_z": float(extents[2]),
        "max_extent": float(max(extents))
    }

def process_dataset(output_dir="data"):
    import pandas as pd
    
    # Use the 3 clean reference tables (Int64 to preserve exact 18-digit IDs)
    tables = {
        'glia':     pd.read_csv('data/reference_glia.csv',     dtype={'root_id': 'Int64'}),
        'complete': pd.read_csv('data/reference_complete.csv', dtype={'root_id': 'Int64'}),
        'fragment': pd.read_csv('data/reference_fragment.csv', dtype={'root_id': 'Int64'}),
    }
    
    for category, ref_df in tables.items():
        ids = ref_df['root_id'].dropna().tolist()
        print(f"\nProcessing Category: {category.upper()} ({len(ids)} candidates)")
        success_count = 0
        
        # Count existing successes
        cat_dir = os.path.join(output_dir, category)
        os.makedirs(cat_dir, exist_ok=True)
        success_count = len(glob.glob(os.path.join(cat_dir, "*.json")))
        if success_count > 0:
            print(f"  Existing successes: {success_count}/30")

        for i, root_id in enumerate(ids):
            if success_count >= 30:
                print(f"  Target reached for {category}. Moving to next category.")
                break
                
            out_json = os.path.join(cat_dir, f"{root_id}.json")
            if os.path.exists(out_json):
                success_count += 1
                continue
                
            print(f"[{i+1}/{len(ids)}] {root_id} (Successes: {success_count}/30)...", end=" ", flush=True)
            
            # Download mesh using ONLY the exact root_id from the table
            tm = get_mesh(int(root_id))
            if not tm:
                continue
                
            # Render screenshots into the category subfolder
            import subprocess
            res = subprocess.run(
                [sys.executable, "scripts/capture_mesh.py", str(root_id), "--outdir", cat_dir],
                capture_output=True, text=True
            )
            if res.returncode != 0:
                print(f"capture failed")
                continue
                
            features = extract_features(tm)
            
            features['category'] = category
            features['root_id'] = int(root_id)
            
            with open(out_json, 'w') as f:
                json.dump(features, f, indent=2)
                
            success_count += 1
            print(f"OK — {features['vertex_count']:,} verts ({success_count}/30)")
            
            del tm
            gc.collect()

if __name__ == "__main__":
    process_dataset()
