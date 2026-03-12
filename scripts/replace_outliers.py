"""
replace_outliers.py
Removes flagged low-quality entries from the dataset and replaces them
with better candidates from the reference CSVs, applying size thresholds.
"""
import os, glob, json, gc, sys, subprocess
import pandas as pd

# Add parent dir so we can import batch_extract helpers
sys.path.insert(0, os.path.dirname(__file__))
from batch_extract import get_mesh, extract_features

# ─── Quality thresholds ────────────────────────────────────────────────────
MIN_VERTS = {
    'glia':     50_000,   # real glial cells are large and spongy
    'complete': 100_000,  # complete neurons must have substantial size
    'fragment':      500, # fragments can be small, but not dust
}

def remove_neuron(cat_dir, root_id):
    """Delete all files associated with a given root_id from cat_dir."""
    rid = str(root_id)
    removed = 0
    for pattern in [f'{rid}.json', f'neuron_{rid}_view*.png', f'neuron_{rid}.obj']:
        for f in glob.glob(os.path.join(cat_dir, pattern)):
            os.remove(f)
            removed += 1
    return removed

def download_replacement(root_id, cat_dir, category):
    """Try to download and validate a single replacement neuron."""
    tm = get_mesh(int(root_id))
    if not tm:
        return False

    features = extract_features(tm)
    v = features['vertex_count']

    if v < MIN_VERTS[category]:
        print(f"    skip {root_id}: {v:,} verts < threshold {MIN_VERTS[category]:,}")
        del tm; gc.collect()
        return False

    if features['chunk_count'] == 0:
        print(f"    skip {root_id}: 0 chunks (degenerate mesh)")
        del tm; gc.collect()
        return False

    # Render screenshots
    res = subprocess.run(
        [sys.executable, 'scripts/capture_mesh.py', str(root_id), '--outdir', cat_dir],
        capture_output=True, text=True
    )
    if res.returncode != 0:
        print(f"    capture failed for {root_id}")
        del tm; gc.collect()
        return False

    features['category'] = category
    features['root_id']  = int(root_id)
    with open(os.path.join(cat_dir, f'{root_id}.json'), 'w') as f:
        json.dump(features, f, indent=2)

    print(f"    ✅ {root_id}: {v:,} verts, {features['chunk_count']} chunks")
    del tm; gc.collect()
    return True


def main():
    ref_paths = {
        'glia':     'data/reference_glia.csv',
        'complete': 'data/reference_complete.csv',
        'fragment': 'data/reference_fragment.csv',
    }

    for category, ref_path in ref_paths.items():
        cat_dir = f'data/{category}'
        jsons = glob.glob(os.path.join(cat_dir, '*.json'))
        threshold = MIN_VERTS[category]

        # Find outliers
        outlier_ids = []
        for j in jsons:
            with open(j) as f:
                d = json.load(f)
            v = d.get('vertex_count', 0)
            c = d.get('chunk_count', 0)
            if v < threshold or c == 0:
                outlier_ids.append(d['root_id'])

        if not outlier_ids:
            print(f'{category.upper()}: no outliers, skipping.')
            continue

        print(f'\n{category.upper()}: removing {len(outlier_ids)} outliers...')
        for rid in outlier_ids:
            n = remove_neuron(cat_dir, rid)
            print(f'  removed {rid} ({n} files)')

        # Find replacement candidates: all IDs in reference not already in dataset
        ref_df = pd.read_csv(ref_path, dtype={'root_id': 'Int64'})
        existing = {
            int(os.path.splitext(os.path.basename(j))[0])
            for j in glob.glob(os.path.join(cat_dir, '*.json'))
        }
        candidates = [
            rid for rid in ref_df['root_id'].dropna().tolist()
            if int(rid) not in existing and int(rid) not in outlier_ids
        ]

        print(f'  {len(candidates)} replacement candidates available')
        replaced = 0
        needed   = len(outlier_ids)

        for rid in candidates:
            if replaced >= needed:
                break
            print(f'  trying replacement {rid}...')
            if download_replacement(rid, cat_dir, category):
                replaced += 1

        print(f'  Replaced {replaced}/{needed} outliers for {category.upper()}')

    # Final count
    print('\n=== FINAL COUNTS ===')
    for cat in ['glia', 'complete', 'fragment']:
        n = len(glob.glob(f'data/{cat}/*.json'))
        print(f'  {cat.upper()}: {n}/30')

if __name__ == '__main__':
    main()
