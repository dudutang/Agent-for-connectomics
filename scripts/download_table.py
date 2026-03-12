
import caveclient
import seaserpent as ss
import pandas as pd
import os

# Initialize CAVEclient
client = caveclient.CAVEclient("wclee_aedes_brain")
your_token = os.environ.get("CAVE_TOKEN", "YOUR_TOKEN_HERE")
client.auth.save_token(token=your_token, overwrite=True)

print("CAVEclient initialized.")

# Flytable authentication
# Note: ss.get_auth_token might be interactive or might just return a token.
# The user provided an auth_token in the ss.Table call, so I'll prioritize that.
flytable_server = "https://flytable.mrc-lmb.cam.ac.uk/"
flytable_token = "582bec07ca63ba5b8735d7c344e39a5791430ea4"

print(f"Connecting to Flytable at {flytable_server}...")

# Initialize Table
table = ss.Table(
    "aedes_main",
    "aedes",
    server=flytable_server,
    auth_token=flytable_token,
)

print("Downloading table 'aedes_main' (this may take a moment)...")
df = table.to_frame()

print(f"Success! Downloaded {len(df)} rows.")

# Save to CSV
output_path = "aedes_main.csv"
df.to_csv(output_path, index=False)
print(f"Table saved locally to: {output_path}")
