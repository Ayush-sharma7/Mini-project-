
import requests
import pandas as pd
from pathlib import Path

url = "https://data.cityofchicago.org/resource/v6vf-nfxy.csv"

params = {
    "$select": "sr_number,sr_type,owner_department,status,origin,created_date,closed_date,city,zip_code,ward,community_area,latitude,longitude",
    "$where": "sr_type != '311 INFORMATION ONLY CALL'",
    "$order": "created_date DESC",
    "$limit": 5000
}

print("Downloading Chicago 311 dataset...")

response = requests.get(url, params=params, timeout=180)
response.raise_for_status()

base = Path(__file__).resolve().parent.parent
output_path = base / "dataset" / "raw" / "chicago_311_sample.csv"

output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_bytes(response.content)

df = pd.read_csv(output_path)

print("\nDownload completed!")
print("HTTP Status:", response.status_code)
print("Records:", len(df))
print("Columns:", len(df.columns))
print("Actual API URL:", response.url)
print("Saved:", output_path)

print("\nColumn names:")
print(df.columns.tolist())

print("\nFirst 5 records:")
print(df.head())
