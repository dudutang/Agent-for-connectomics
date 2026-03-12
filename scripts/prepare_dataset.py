
import pandas as pd
import os
import json

def prepare_dataset(csv_path="aedes_main.csv", output_dir="data"):
    print(f"Loading {csv_path}...")
    # CRITICAL: read as Int64 to prevent float64 rounding of 18-digit neuron IDs
    df = pd.read_csv(csv_path, dtype={'root_id': 'Int64', 'supervoxel_id': 'Int64'})
    
    # 1. Glia
    glia_df = df[df['superclass'] == 'glia']
    
    # 2. Complete Neurons
    # PREFERENCE: Has soma_xyz AND (superclass == 'central' or 'descending_neuron')
    soma_df = df[(df['soma_xyz'].notna()) & (df['superclass'].isin(['central', 'descending_neuron']))]
    # SUPPLEMENT: superclass == 'central' and status == 'adequate'
    adequate_df = df[(df['superclass'] == 'central') & (df['status'] == 'adequate') & (df['soma_xyz'].isna())]
    
    complete_pool = pd.concat([soma_df, adequate_df])
    
    # 3. Fragments
    # In table: status in ['fragment', 'incomplete', 'large_fragment']
    frag_df = df[df['status'].isin(['fragment', 'incomplete', 'large_fragment'])]
    
    print(f"Total Available => Glia: {len(glia_df)}, Complete (Pool): {len(complete_pool)}, Fragments: {len(frag_df)}")
    
    # Stratified Sampling: We take a large pool (500) for complete/frag to find valid ones.
    # We will prioritize the SOMA neurons by sorting them to the top of the sample if possible.
    n_samples = 500
    
    # Sample and ensure we have root_ids
    glia_sample = glia_df.dropna(subset=['root_id']).sample(min(200, len(glia_df)), random_state=42)
    # For complete, we'll take all soma neurons first, then sample the rest
    soma_ids = soma_df.dropna(subset=['root_id'])['root_id'].astype(int).tolist()
    other_complete = adequate_df.dropna(subset=['root_id']).sample(min(n_samples, len(adequate_df)), random_state=42)
    
    frag_sample = frag_df.dropna(subset=['root_id']).sample(min(n_samples, len(frag_df)), random_state=42)
    
    # Combine
    dataset = {
        'glia': glia_sample['root_id'].astype(int).tolist(),
        'complete': soma_ids + other_complete['root_id'].astype(int).tolist(),
        'fragment': frag_sample['root_id'].astype(int).tolist()
    }
    
    # Create directories
    os.makedirs(output_dir, exist_ok=True)
    for cls in dataset.keys():
        os.makedirs(os.path.join(output_dir, cls), exist_ok=True)
        
    # Save the manifest
    manifest_path = os.path.join(output_dir, 'dataset_manifest.json')
    with open(manifest_path, 'w') as f:
        json.dump(dataset, f, indent=2)
        
    print(f"Dataset sampled! Saved manifest to {manifest_path}")
    print(f"Sampled => Glia: {len(dataset['glia'])}, Complete: {len(dataset['complete'])}, Fragment: {len(dataset['fragment'])}")

if __name__ == "__main__":
    prepare_dataset()
