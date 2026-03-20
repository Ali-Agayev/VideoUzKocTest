import requests
import json
import os

API_KEY = "rpa_1OZPDOTGWBAGB8U22Y9OPUX0AWQPZ2K0EOWWAY837k6qzm"
ENDPOINT_ID = "yqzrh04zvfbqdc"
JOB_ID = "8d1c8011-35eb-4456-8ca0-6cdaadfae385-e1"
STATUS_URL = f"https://api.runpod.ai/v2/{ENDPOINT_ID}/status/{JOB_ID}"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

print(f"Checking status for Job: {JOB_ID}")
response = requests.get(STATUS_URL, headers=headers)
data = response.json()

print("RAW JSON KEYS:", data.keys())
if "output" in data:
    if isinstance(data["output"], dict):
        print("OUTPUT KEYS:", data["output"].keys())
        # print first 100 chars of video if it exists
        if "video" in data["output"]:
            print("Video data found! Length:", len(data["output"]["video"]))
    else:
        print("OUTPUT is not a dict:", data["output"])
else:
    print("No output in response.")

with open("debug_response.json", "w") as f:
    json.dump(data, f, indent=2)
print("Saved raw response to debug_response.json")
