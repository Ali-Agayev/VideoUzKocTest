"""
Test RunPod endpoint locally before deploying
"""
import requests
import time
import json

# Configuration
API_KEY = "rpa_1OZPDOTGWBAGB8U22Y9OPUX0AWQPZ2K0EOWWAY837k6qzm"
ENDPOINT_ID = "9b7rqpkv2wfm0"  # Update this after creating new endpoint
BASE_URL = f"https://api.runpod.ai/v2/{ENDPOINT_ID}"

def test_endpoint():
    """Test RunPod endpoint"""
    print(f"Testing endpoint: {ENDPOINT_ID}")
    print(f"URL: {BASE_URL}")
    
    # Submit job
    print("\n1. Submitting test job...")
    response = requests.post(
        f"{BASE_URL}/run",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "input": {
                "message": "Hello from test!"
            }
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code != 200:
        print("❌ Failed to submit job")
        return
    
    result = response.json()
    job_id = result.get("id")
    
    if not job_id:
        print("❌ No job ID received")
        return
    
    print(f"✅ Job submitted: {job_id}")
    
    # Poll for result
    print("\n2. Waiting for result...")
    max_attempts = 30
    for i in range(max_attempts):
        time.sleep(2)
        
        status_response = requests.get(
            f"{BASE_URL}/status/{job_id}",
            headers={"Authorization": f"Bearer {API_KEY}"}
        )
        
        if status_response.status_code != 200:
            print(f"❌ Status check failed: {status_response.status_code}")
            continue
        
        status_data = status_response.json()
        status = status_data.get("status")
        
        print(f"Attempt {i+1}/{max_attempts}: Status = {status}")
        
        if status == "COMPLETED":
            print("\n✅ Job completed!")
            print(f"Result: {json.dumps(status_data.get('output'), indent=2)}")
            return
        elif status == "FAILED":
            print(f"\n❌ Job failed: {status_data.get('error')}")
            return
    
    print("\n⏱️ Timeout waiting for result")

if __name__ == "__main__":
    test_endpoint()
