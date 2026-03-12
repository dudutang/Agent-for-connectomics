# Accessing Connectome Data via CAVEclient

The `caveclient` library is the primary programmatic interface for querying connectomics data, such as synapses, annotations, and metadata, from the Connectome Annotation Versioning Engine (CAVE) infrastructure.

## 1. Authentication and Initialization

Before querying data, you must initialize the client with the specific datastack name (e.g., `wclee_aedes_brain`) and provide your API token.

```python
import caveclient

# Initialize client for a specific datastack
client = caveclient.CAVEclient("wclee_aedes_brain")

# Save token locally (only needs to be done once per machine)
client.auth.save_token(token="YOUR_API_TOKEN", overwrite=True)
```

## 2. Discovering Tables and Metadata

The CAVE materialization engine stores data in various tables (e.g., `synapses`, `synapses_v2`). You can list available tables and get their metadata.

```python
# List all tables
tables = client.materialize.get_tables()

# Get resolution metadata for a table (critical for coordinate scaling)
meta_v1 = client.materialize.get_table_metadata('synapses')
res_v1 = meta_v1.get('voxel_resolution', [16, 16, 45])
```

## 3. Spatial Queries and Coordinate Scaling

When querying objects like synapses within a specific 3D region (Bounding Box), you must account for voxel resolutions. Different tables (e.g., v1 vs v2 alignments) might operate in different coordinate spaces.

To query a table (e.g., `synapses`) using coordinates defined in a different resolution space (e.g., `synapses_v2`), you must scale the bounding box.

```python
import numpy as np

# Example: Convert a bounding box from v2 space to v1 space
bbox_v2 = [[16618, 15100, 5974], [16743, 15225, 6024]]

scale = np.array(res_v2) / np.array(res_v1)
bbox_v1 = (np.array(bbox_v2) * scale).astype(int).tolist()
```

## 4. Querying Synapse Tables

Use `query_table` to fetch data. You can apply spatial filters and request the output coordinates in a specific resolution.

```python
# Query the v1 synapses table using the v1 bounding box,
# but request the output data to be scaled back to v2 resolution.
syn_df = client.materialize.query_table(
    table='synapses',
    filter_spatial_dict={'ctr_pt_position': bbox_v1},
    split_positions=True,        # Splits (x,y,z) arrays into separate _x, _y, _z columns
    desired_resolution=res_v2    # Output coordinates will be in v2 scale
)

# Common Filter: Remove autapses (synapses connecting a neuron to itself)
syn_df = syn_df[syn_df['pre_pt_root_id'] != syn_df['post_pt_root_id']]
```

## 5. Integrating with Neuroglancer (Spelunker)

To visualize queried synapses in Neuroglancer, convert the `(x, y, z)` coordinates from the dataframe into a JSON list of point annotations. This JSON can be pasted directly into Neuroglancer's annotation layers.

```python
annots = []
for i, row in syn_df.iterrows():
    pt_dict = {
        "point": [int(row['ctr_pt_position_x']), int(row['ctr_pt_position_y']), int(row['ctr_pt_position_z'])], 
        "type": "point", 
        "id": f"synapse_{i}"
    }
    annots.append(pt_dict)

import json
# Copy this string and paste it into Spelunker's annotation tool
json_string = json.dumps(annots)
```
