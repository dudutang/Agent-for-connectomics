import caveclient
import numpy as np
import json

def get_synapses_in_bbox(token, bbox_v2_min, bbox_v2_max):
    """
    Query synapses bounded by a 3D box using CAVEclient for the aedes brain.
    Demonstrates handling coordinate scaling between metadata versions (v1 vs v2).
    """
    # 1. Initialize client and authenticate
    client = caveclient.CAVEclient("wclee_aedes_brain")
    client.auth.save_token(token=token, overwrite=True)
    
    # 2. Get voxel resolutions to handle scaling differences between v1 and v2
    meta_v1 = client.materialize.get_table_metadata('synapses')
    res_v1 = meta_v1.get('voxel_resolution', [16, 16, 45])
    
    meta_v2 = client.materialize.get_table_metadata('synapses_v2')
    res_v2 = meta_v2.get('voxel_resolution', [16, 16, 45])
    
    # Prepare bounding box format required by CAVE (list of lists)
    bbox_v2 = [bbox_v2_min, bbox_v2_max]
    
    # Calculate scaling factor to convert v2 coordinates into v1 coordinate space
    scale = np.array(res_v2) / np.array(res_v1)
    bbox_v1 = (np.array(bbox_v2) * scale).astype(int).tolist()

    print(f"Querying BBox v2: {bbox_v2}")
    
    # 3. Query the 'synapses' (v1) table 
    # Use the converted bbox_v1, but request output in res_v2
    # split_positions=True splits the vector columns (x,y,z) into separate columns
    syn_df = client.materialize.query_table(
        'synapses',
        filter_spatial_dict={'ctr_pt_position': bbox_v1},
        split_positions=True,
        desired_resolution=res_v2
    )
    
    # 4. Filter out autapses (synapses where a neuron connects to itself)
    syn_df = syn_df[syn_df['pre_pt_root_id'] != syn_df['post_pt_root_id']]
    
    print(f"Found {len(syn_df)} valid synapses in the bounding box.")
    return syn_df

def create_neuroglancer_annotations(syn_df):
    """
    Converts synapse coordinates into a JSON list of point annotations 
    that can be copied and pasted directly into Spelunker/Neuroglancer.
    """
    # Extract just the xyz coordinates
    coords_df = syn_df[['ctr_pt_position_x','ctr_pt_position_y','ctr_pt_position_z']]
    
    annots = []
    for i, row in coords_df.iterrows():
        pt_dict = {
            "point": [int(row['ctr_pt_position_x']), int(row['ctr_pt_position_y']), int(row['ctr_pt_position_z'])], 
            "type": "point", 
            "id": f"synapse_annot_{i}"
        }
        annots.append(pt_dict)
        
    return annots

if __name__ == "__main__":
    import sys
    
    print("This script is a reference example for CAVEclient usage.")
    print("To run it, uncomment the code below and provide your API token.")
    
    # Token from your flywire/cave account (get it from the auth page)
    # YOUR_TOKEN = os.environ.get("CAVE_TOKEN", "YOUR_TOKEN_HERE")
    
    # Define a bounding box (min_x, min_y, min_z) to (max_x, max_y, max_z)
    # min_pt = [16618, 15100, 5974]
    # offset = [125, 125, 50]
    # max_pt = (np.array(min_pt) + np.array(offset)).tolist()
    
    # df = get_synapses_in_bbox(YOUR_TOKEN, min_pt, max_pt)
    
    # Get JSON annotations for Spelunker
    # annotations = create_neuroglancer_annotations(df)
    # print("\nCopy the following JSON into Spelunker:")
    # print(json.dumps(annotations, indent=2))
