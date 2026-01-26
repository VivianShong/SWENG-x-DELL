import pandas as pd
from huggingface_hub import list_repo_files, hf_hub_url

repo_id = "jin-ying-so-cute/ecommerce-user-behavior-data"

# List files to find the data file (e.g., .csv, .parquet)
files = list_repo_files(repo_id, repo_type="dataset")
print(f"Files found: {files}")

# Change 'data.csv' to the actual filename found in step 1
filename = [f for f in files if f.endswith(('.csv', '.parquet', '.jsonl'))][0]
url = hf_hub_url(repo_id, filename, repo_type="dataset")

# Use read_parquet() or read_json() if the file is not csv
df = pd.read_csv(url, nrows=1) 

print("\n--- SCHEMA ---")
print(df.dtypes)