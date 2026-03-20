"""
RunPod API Client for VideoUzKoc
Handles communication with RunPod Serverless AI service
"""

import requests
import base64
import os
import time
from typing import Optional, Dict, Any

class RunPodClient:
    def __init__(self, api_key: str, endpoint_id: str):
        self.api_key = api_key
        self.endpoint_id = endpoint_id
        self.base_url = "https://api.runpod.ai/v2"
        
    def _encode_file(self, file_path: str) -> str:
        """Encode file to base64"""
        with open(file_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    
    def _make_request(self, endpoint: str, method: str = "POST", data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make request to RunPod API"""
        url = f"{self.base_url}/{self.endpoint_id}/{endpoint}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        if method == "POST":
            response = requests.post(url, headers=headers, json=data)
        else:
            response = requests.get(url, headers=headers)
        
        response.raise_for_status()
        return response.json()
    
    def generate_video(self, image_path: str, video_path: str, options: Optional[Dict] = None) -> str:
        """
        Generate video using LivePortrait
        
        Args:
            image_path: Path to source image/video
            video_path: Path to driving video
            options: Optional AI settings (eye_retargeting, lip_retargeting, etc.)
            
        Returns:
            job_id: RunPod job ID
        """
        # Encode files
        image_b64 = self._encode_file(image_path)
        video_b64 = self._encode_file(video_path)
        
        # Create request
        data = {
            "input": {
                "task": "generate_video",
                "image": image_b64,
                "video": video_b64,
                "options": options or {}
            }
        }
        
        # Submit job
        response = self._make_request("run", data=data)
        return response["id"]
    
    def clone_voice(self, audio_path: str, text: str) -> str:
        """
        Clone voice using OpenVoice
        
        Args:
            audio_path: Path to reference audio
            text: Text to synthesize
            
        Returns:
            job_id: RunPod job ID
        """
        # Encode audio
        audio_b64 = self._encode_file(audio_path)
        
        # Create request
        data = {
            "input": {
                "task": "clone_voice",
                "audio": audio_b64,
                "text": text
            }
        }
        
        # Submit job
        response = self._make_request("run", data=data)
        return response["id"]
    
    def get_status(self, job_id: str) -> Dict[str, Any]:
        """
        Get job status
        
        Args:
            job_id: RunPod job ID
            
        Returns:
            status: Job status and result
        """
        response = self._make_request(f"status/{job_id}", method="GET")
        return response
    
    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """
        Cancel a running job
        
        Args:
            job_id: RunPod job ID
            
        Returns:
            response: RunPod API response
        """
        response = self._make_request(f"cancel/{job_id}", method="POST")
        return response
    
    def wait_for_completion(self, job_id: str, timeout: int = 600, poll_interval: int = 2) -> Dict[str, Any]:
        """
        Wait for job completion
        
        Args:
            job_id: RunPod job ID
            timeout: Maximum wait time in seconds
            poll_interval: Polling interval in seconds
            
        Returns:
            result: Job result
        """
        start_time = time.time()
        
        while True:
            # Check timeout
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Job {job_id} timed out after {timeout} seconds")
            
            # Get status
            status = self.get_status(job_id)
            
            # Check if completed
            if status["status"] == "COMPLETED":
                return status["output"]
            
            # Check if failed
            if status["status"] == "FAILED":
                raise RuntimeError(f"Job {job_id} failed: {status.get('error', 'Unknown error')}")
            
            # Wait before next poll
            time.sleep(poll_interval)


# Example usage
if __name__ == "__main__":
    # Initialize client
    client = RunPodClient(
        api_key=os.getenv("RUNPOD_API_KEY"),
        endpoint_id=os.getenv("RUNPOD_ENDPOINT_ID")
    )
    
    # Generate video
    job_id = client.generate_video("test_image.jpg", "test_video.mp4")
    print(f"Job submitted: {job_id}")
    
    # Wait for completion
    result = client.wait_for_completion(job_id)
    print(f"Result: {result}")
