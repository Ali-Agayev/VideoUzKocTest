"""
AI Service - Render Gateway (Lightweight)
"""
import sys
import os
import asyncio
import base64
import requests
from app.runpod_client import RunPodClient

class AIService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        print("[INFO] AIService initialized in RENDER mode (RunPod Gateway)")
    
    async def _run_on_runpod(self, image_path: str, video_path: str, output_path: str, **kwargs):
        """Execute inference on RunPod Serverless"""
        print(f"[INFO] RunPod ile emal baslayir...")
        
        api_key = os.getenv("RUNPOD_API_KEY")
        endpoint_id = os.getenv("RUNPOD_ENDPOINT_ID")
        
        if not api_key or not endpoint_id:
            raise ValueError("RUNPOD_API_KEY ve RUNPOD_ENDPOINT_ID tenzimelemeleri tapilmadi!")
            
        client = RunPodClient(api_key, endpoint_id)
        
        # Filter out internal callbacks before sending to RunPod API
        options = kwargs.copy()
        options.pop('on_progress', None) 
        options.pop('on_job_started', None) 
        
        # Submit job asynchronously
        print(f"[INFO] RunPod-a sorgu gonderilir...")
        job_id = await asyncio.to_thread(client.generate_video, image_path, video_path, options=options)
        
        if kwargs.get('on_job_started'):
            kwargs['on_job_started'](job_id)
            
        print(f"[INFO] Job ID: {job_id}. Netice gozlenilir...")
        
        # Wait for completion (Increased timeout to 600s for long videos)
        result = await asyncio.to_thread(client.wait_for_completion, job_id, timeout=600)
        
        # Save result
        print(f"[INFO] Netice yuklenir...")
        
        # Handle different result formats
        video_data = None
        if isinstance(result, dict):
            if result.get('status') == 'error':
                msg = result.get('message') or result.get('error') or "Naməlum xəta"
                raise ValueError(f"RunPod Xətası: {msg}")
            video_data = result.get('video')
        elif isinstance(result, str):
            video_data = result
            
        if video_data:
            if video_data.startswith("http"):
                response = await asyncio.to_thread(requests.get, video_data)
                with open(output_path, "wb") as f:
                    f.write(response.content)
            else:
                with open(output_path, "wb") as f:
                    f.write(base64.b64decode(video_data))
            return output_path
        else:
            raise ValueError(f"RunPod-dan naməlum nəticə formatı: {result}")

    async def run_inference(self, image_path: str, video_path: str, output_path: str, **kwargs):
        """Gateway to RunPod - All parameters passed as kwargs for compatibility"""
        print(f"[INFO] Render Gateway: Routing to RunPod...")
        return await self._run_on_runpod(image_path, video_path, output_path, **kwargs)

    async def clone_voice(self, src_audio_path: str, tgt_audio_path: str, output_path: str, **kwargs):
        """Forward Voice Cloning to RunPod"""
        print(f"[INFO] Routing Voice Clone to RunPod...")
        
        api_key = os.getenv("RUNPOD_API_KEY")
        endpoint_id = os.getenv("RUNPOD_ENDPOINT_ID")
        
        if not api_key or not endpoint_id:
            raise ValueError("RUNPOD API credentials not found!")
            
        client = RunPodClient(api_key, endpoint_id)
        
        # Encode audio files
        with open(src_audio_path, "rb") as f: src_b64 = base64.b64encode(f.read()).decode()
        with open(tgt_audio_path, "rb") as f: tgt_b64 = base64.b64encode(f.read()).decode()
            
        data = {
            "input": {
                "task": "clone_voice",
                "source_audio": src_b64,
                "target_audio": tgt_b64
            }
        }
        
        print(f"[INFO] Submitting Voice Clone Job to RunPod...")
        # Since RunPodClient's built-in clone_voice expects 'text', we send a manual run request for audio-to-audio
        job_res = await asyncio.to_thread(client._make_request, "run", data=data)
        job_id = job_res["id"]
        
        if kwargs.get('on_job_started'):
            kwargs['on_job_started'](job_id)
            
        print(f"[INFO] Voice Clone Job ID: {job_id}. Waiting for completion...")
        result = await asyncio.to_thread(client.wait_for_completion, job_id, timeout=300)
        
        audio_data = None
        if isinstance(result, dict):
            if result.get('status') == 'error':
                raise ValueError(f"RunPod VVoice Error: {result.get('message', 'Unknown')}")
            audio_data = result.get('audio')
            
        if audio_data:
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(audio_data))
            return output_path
        else:
            raise ValueError("No audio returned from RunPod.")

    async def cancel_on_runpod(self, external_id: str):
        """Cancel a job on RunPod"""
        api_key = os.getenv("RUNPOD_API_KEY")
        endpoint_id = os.getenv("RUNPOD_ENDPOINT_ID")
        if api_key and endpoint_id and external_id:
            client = RunPodClient(api_key, endpoint_id)
            return await asyncio.to_thread(client.cancel_job, external_id)
        return None

    def unload(self):
        pass

    def cleanup(self):
        pass

# Singleton instance
ai_service = AIService()

