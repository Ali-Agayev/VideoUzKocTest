"""
AI Service - Local Execution Gateway (No RunPod)
"""
import sys
import os
import asyncio
import base64

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

try:
    from handler import process_video, process_voice
except ImportError as e:
    print(f"[WARN] Could not import handler: {e}")
    process_video = None
    process_voice = None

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
        print("[INFO] AIService initialized for LOCAL GPU Execution (Bypassing RunPod)")
    
    async def run_inference(self, image_path: str, video_path: str, output_path: str, **kwargs):
        """Execute inference locally on GPU"""
        print(f"[INFO] Running Local GPU Inference...")
        if not process_video:
            raise ValueError("Handler import failed. Cannot run locally.")
            
        with open(image_path, "rb") as f: i_b64 = base64.b64encode(f.read()).decode()
        with open(video_path, "rb") as f: v_b64 = base64.b64encode(f.read()).decode()
            
        options = kwargs.copy()
        options.pop('on_progress', None) 
        options.pop('on_job_started', None) 
            
        def _run():
            return process_video(i_b64, v_b64, options=options, check_cancelled=kwargs.get('check_cancelled'))
            
        result = await asyncio.to_thread(_run)
        
        if result and isinstance(result, dict) and result.get("status") == "success":
            video_data = result["video"]
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(video_data))
            return output_path
        else:
            raise ValueError(f"Local Processing Error: {result}")

    async def clone_voice(self, src_audio_path: str, tgt_audio_path: str, output_path: str, **kwargs):
        """Execute Voice Cloning locally on GPU"""
        print(f"[INFO] Running Local Voice Clone...")
        if not process_voice:
            raise ValueError("Handler import failed. Cannot run locally.")
        
        with open(src_audio_path, "rb") as f: src_b64 = base64.b64encode(f.read()).decode()
        with open(tgt_audio_path, "rb") as f: tgt_b64 = base64.b64encode(f.read()).decode()
            
        def _run():
            return process_voice(src_b64, tgt_b64)
            
        result = await asyncio.to_thread(_run)
        
        if result and isinstance(result, dict) and result.get("status") == "success":
            audio_data = result["audio"]
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(audio_data))
            return output_path
        else:
            raise ValueError(f"Local Voice Error: {result}")

    async def cancel_on_runpod(self, external_id: str):
        """No-op for local"""
        return None

    def unload(self):
        pass

    def cleanup(self):
        pass

# Singleton instance
ai_service = AIService()

