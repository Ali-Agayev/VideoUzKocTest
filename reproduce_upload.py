import requests
import os

BASE_URL = "http://127.0.0.1:8000"

def test_image_upload():
    print("Testing Image Upload...")
    try:
        # Create dummy image
        with open("test_image.jpg", "wb") as f:
            f.write(os.urandom(1024))
            
        files = {'file': ('test_image.jpg', open('test_image.jpg', 'rb'), 'image/jpeg')}
        response = requests.post(f"{BASE_URL}/upload/image", files=files)
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if os.path.exists("test_image.jpg"):
            os.remove("test_image.jpg")

def test_video_upload():
    print("\nTesting Video Upload...")
    try:
        # Create dummy video (empty but with mp4 extension)
        # Note: ffmpeg might fail on empty file, but we want to see HTTP response first
        with open("test_video.mp4", "wb") as f:
            f.write(os.urandom(1024 * 1024)) # 1MB junk
            
        files = {'file': ('test_video.mp4', open('test_video.mp4', 'rb'), 'video/mp4')}
        response = requests.post(f"{BASE_URL}/upload/video", files=files)
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if os.path.exists("test_video.mp4"):
            os.remove("test_video.mp4")

if __name__ == "__main__":
    test_image_upload()
    test_video_upload()
