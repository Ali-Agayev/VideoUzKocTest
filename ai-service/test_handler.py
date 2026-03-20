"""
Minimal RunPod Test Handler
Tests endpoint connectivity without heavy dependencies
"""
import runpod
import json

def handler(event):
    """
    Simple test handler that echoes input
    
    Input format:
    {
        "input": {
            "message": "test"
        }
    }
    """
    try:
        input_data = event.get("input", {})
        message = input_data.get("message", "No message provided")
        
        return {
            "status": "success",
            "message": f"RunPod endpoint is working! Received: {message}",
            "input_received": input_data,
            "handler_version": "test-v1"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

if __name__ == "__main__":
    print("Starting RunPod Test Handler...")
    runpod.serverless.start({"handler": handler})
