import runpod
import torch
import os
import base64
import time
import traceback
import sys
import subprocess
from huggingface_hub import hf_hub_download
import firebase_admin
from firebase_admin import credentials, firestore

# --- CONFIGURATION & PATH SETUP ---
VERSION = "11.10.12 (STARTUP FIX)"
BASE_PATH = os.path.dirname(os.path.abspath(__file__))

# Setup Models and Temp dirs early
MODELS_DIR = os.path.join(BASE_PATH, "app", "models", "checkpoints")
TEMP_DIR = os.path.join(BASE_PATH, "temp")
os.makedirs(TEMP_DIR, exist_ok=True)

print(f"--- [STARTUP] Version {VERSION} ---")

def setup_paths():
    """Final stable path setup (v11.10.6)"""
    print(f"--- [TOTAL ALIGNMENT] Version {VERSION} ---")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 1. Root /app must be in path to see the 'app' package
    # In Docker, handler.py is at /app/handler.py
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
        print(f"[PATH] Added root: {current_dir}")

    # 2. Add LivePortrait source parent
    # It is located at /app/app/utils/liveportrait_src
    lp_path = os.path.join(current_dir, "app", "utils", "liveportrait_src")
    if os.path.exists(lp_path):
        if lp_path not in sys.path:
            sys.path.insert(0, lp_path)
            print(f"[PATH] Added LP Source: {lp_path}")
    else:
        # Fallback if structure is different
        alt_lp = "/app/app/utils/liveportrait_src"
        if os.path.exists(alt_lp):
            sys.path.insert(0, alt_lp)
            print(f"[PATH] Added Alt LP: {alt_lp}")

setup_paths()

# Global states
db = None
_wrapper = None
_cropper = None

def get_modular_imports():
    """Lazy-load heavy src imports to ensure script starts quickly"""
    try:
        from src.utils.camera import get_rotation_matrix
        from src.utils.video import images2video
        from src.utils.io import load_image_rgb, load_video
        from src.utils.crop import prepare_paste_back, paste_back
        from src.utils.retargeting_utils import calc_eye_close_ratio, calc_lip_close_ratio
        import imageio_ffmpeg as iff
        import cv2
        import numpy as np
        import imageio
        return {
            "get_rotation_matrix": get_rotation_matrix,
            "images2video": images2video,
            "load_video": load_video,
            "prepare_paste_back": prepare_paste_back,
            "paste_back": paste_back,
            "calc_eye_close_ratio": calc_eye_close_ratio,
            "calc_lip_close_ratio": calc_lip_close_ratio,
            "iff": iff,
            "cv2": cv2,
            "np": np,
            "imageio": imageio
        }
    except ImportError as e:
        print(f"[CRITICAL] Import failed: {e}")
        print(f"PYTHONPATH: {sys.path}")
        raise

def init_firebase():
    global db
    if db: return db
    try:
        # 1. Try environment variable (Standard for Cloud/Docker)
        cred_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY")
        if cred_json:
            import json
            cred_dict = json.loads(cred_json)
            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_dict)
                firebase_admin.initialize_app(cred)
            db = firestore.client()
            print(f"[INIT] Firebase initialized from ENV")
            return db

        # 2. Fallback to local file
        cred_path = os.path.join(BASE_PATH, "serviceAccountKey.json")
        if os.path.exists(cred_path):
            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            db = firestore.client()
            print(f"[INIT] Firebase initialized from FILE")
    except Exception as e:
        print(f"[WARN] Firebase failed: {e}")
    return db

# --- UTILS ---
def update_job_status(job_id, status, progress=0, result=None, error=None):
    if not db or not job_id: return
    try:
        data = {
            "status": status,
            "progress": progress,
            "updatedAt": firestore.SERVER_TIMESTAMP,
            "version": VERSION
        }
        if result: data["result"] = result
        if error: data["error"] = error
        db.collection("jobs").document(job_id).set(data, merge=True)
    except Exception as e:
        print(f"[WARN] Failed to update Firebase status: {e}")

def safe_b64decode(b64_str):
    if not b64_str: return b""
    if "," in b64_str: b64_str = b64_str.split(",")[1]
    try: return base64.b64decode(b64_str)
    except: return b""

# Global model placeholders
_wrapper = None
_cropper = None

def download_weights():
    repo_id = "KlingTeam/LivePortrait"
    files = {
        "insightface/models/buffalo_l/2d106det.onnx": "insightface/models/buffalo_l/2d106det.onnx",
        "insightface/models/buffalo_l/det_10g.onnx": "insightface/models/buffalo_l/det_10g.onnx",
        "liveportrait/base_models/appearance_feature_extractor.pth": "liveportrait/base_models/appearance_feature_extractor.pth",
        "liveportrait/base_models/motion_extractor.pth": "liveportrait/base_models/motion_extractor.pth",
        "liveportrait/base_models/spade_generator.pth": "liveportrait/base_models/spade_generator.pth",
        "liveportrait/base_models/warping_module.pth": "liveportrait/base_models/warping_module.pth",
        "liveportrait/retargeting_models/stitching_retargeting_module.pth": "liveportrait/retargeting_models/stitching_retargeting_module.pth",
        "liveportrait/landmark.onnx": "liveportrait/landmark.onnx"
    }
    for r, l in files.items():
        lp = os.path.join(MODELS_DIR, l)
        if not os.path.exists(lp) or os.path.getsize(lp) < 1000:
            hf_hub_download(repo_id=repo_id, filename=r, local_dir=MODELS_DIR, local_dir_use_symlinks=False, resume_download=True)

def get_models():
    global _wrapper, _cropper
    from src.config.inference_config import InferenceConfig
    from src.config.crop_config import CropConfig
    from src.live_portrait_wrapper import LivePortraitWrapper
    from src.utils.cropper import Cropper

    if _wrapper is None:
        print(f"--- INIT MODELS v{VERSION} ---")
        download_weights()
        
        # Configure Inference
        inf_cfg = InferenceConfig()
        inf_cfg.flag_use_half_precision = False
        
        # Explicitly set weights because the library's relative pathing might fail in nested Docker
        inf_cfg.checkpoint_F = os.path.join(MODELS_DIR, "liveportrait/base_models/appearance_feature_extractor.pth")
        inf_cfg.checkpoint_M = os.path.join(MODELS_DIR, "liveportrait/base_models/motion_extractor.pth")
        inf_cfg.checkpoint_G = os.path.join(MODELS_DIR, "liveportrait/base_models/spade_generator.pth")
        inf_cfg.checkpoint_W = os.path.join(MODELS_DIR, "liveportrait/base_models/warping_module.pth")
        inf_cfg.checkpoint_S = os.path.join(MODELS_DIR, "liveportrait/retargeting_models/stitching_retargeting_module.pth")
        
        # Configure Cropper
        c_cfg = CropConfig()
        c_cfg.insightface_root = os.path.join(MODELS_DIR, "insightface")
        c_cfg.landmark_ckpt_path = os.path.join(MODELS_DIR, "liveportrait/landmark.onnx")
        
        _wrapper = LivePortraitWrapper(inference_cfg=inf_cfg)
        _cropper = Cropper(crop_cfg=c_cfg)
    return _wrapper, _cropper

def process_video(i_b64, v_b64, options=None, job=None):
    job_id = job.get("id") if job else "local"
    update_job_status(job_id, "processing", progress=5)
    
    print(f"--- Processing Video v{VERSION} ---")
    options = options or {}
    
    # Lazy load modular components
    mod = get_modular_imports()
    cv2 = mod["cv2"]
    np = mod["np"]
    imageio = mod["imageio"]
    iff = mod["iff"]
    load_video = mod["load_video"]
    images2video = mod["images2video"]
    get_rotation_matrix = mod["get_rotation_matrix"]
    prepare_paste_back = mod["prepare_paste_back"]
    paste_back = mod["paste_back"]
    calc_eye_close_ratio = mod["calc_eye_close_ratio"]
    calc_lip_close_ratio = mod["calc_lip_close_ratio"]

    import shutil
    
    # --- AGGRESSIVE UTILITY IMPORT ---
    def find_and_import(module_name, file_name):
        """Helper to find a module file and import it dynamically"""
        for root in ["/app", BASE_PATH]:
            for root_dir, dirs, files in os.walk(root):
                if file_name in files:
                    full_path = os.path.join(root_dir, file_name)
                    print(f"[IMPORT] Found {module_name} at: {full_path}")
                    import importlib.util
                    spec = importlib.util.spec_from_file_location(module_name, full_path)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    return mod
        return None

    # Import Video Splitter
    vs_module = find_and_import("video_splitter", "video_splitter.py")
    if vs_module:
        detect_scenes = vs_module.detect_scenes
        split_video = vs_module.split_video
        concat_videos = vs_module.concat_videos
    else:
        raise ImportError("CRITICAL: video_splitter.py not found in pod!")

    # Import Camera Detector
    cd_module = find_and_import("camera_detector", "camera_detector.py")
    if cd_module:
        detect_camera_changes = cd_module.detect_camera_changes
        get_adaptive_reference_idx = cd_module.get_adaptive_reference_idx
    else:
        # Fallback if camera_detector is missing
        print("[WARN] camera_detector.py not found, using basic logic")
        def detect_camera_changes(*args, **kwargs): return [0]
        def get_adaptive_reference_idx(*args, **kwargs): return 0

    wrapper, cropper = get_models()
    
    uid = str(time.time()).replace(".", "")
    tmp_in_img = os.path.join(TEMP_DIR, f"in_{uid}.png")
    tmp_in_vid = os.path.join(TEMP_DIR, f"in_{uid}.mp4")
    tmp_out_raw = os.path.join(TEMP_DIR, f"raw_{uid}.mp4")
    tmp_out_fin = os.path.join(TEMP_DIR, f"fin_{uid}.mp4")
    split_dir = os.path.join(TEMP_DIR, f"split_{uid}")

    try:
        with open(tmp_in_img, "wb") as f: f.write(safe_b64decode(i_b64))
        with open(tmp_in_vid, "wb") as f: f.write(safe_b64decode(v_b64))

        # Scene Detection
        update_job_status(job_id, "processing", progress=10)
        scenes = detect_scenes(tmp_in_vid)
        os.makedirs(split_dir, exist_ok=True)
        video_segments = split_video(tmp_in_vid, scenes, split_dir)
        
        I_p_lst_total = []
        total_frames_est = 30 * len(video_segments)
        frames_done = 0

        for chunk_idx, segment_path in enumerate(video_segments):
            d_rgb_lst = load_video(segment_path)
            if not d_rgb_lst: continue
            
            video_h, video_w = d_rgb_lst[0].shape[:2]
            ret_d = cropper.crop_driving_video(d_rgb_lst)
            if ret_d is None:
                I_p_lst_total.extend(d_rgb_lst)
                continue
            
            d_rgb_crop_lst = ret_d['frame_crop_lst']
            driving_lmk_crop_lst = ret_d['lmk_crop_lst']
            d_M_c2o_lst = ret_d['M_c2o_lst']
            d_rgb_crop_256x256_lst = [cv2.resize(_, (256, 256)) for _ in d_rgb_crop_lst]
            I_d_lst = wrapper.prepare_videos(d_rgb_crop_256x256_lst)
            x_d_info_lst = [wrapper.get_kp_info(I_d_lst[i]) for i in range(len(I_d_lst))]
            
            camera_change_indices = detect_camera_changes(x_d_info_lst)
            initial_source_idx = get_adaptive_reference_idx(len(I_d_lst))
            
            I_s_initial = I_d_lst[initial_source_idx]
            x_s_info = wrapper.get_kp_info(I_s_initial)
            f_s = wrapper.extract_feature_3d(I_s_initial)
            x_s = wrapper.transform_keypoint(x_s_info)
            source_lmk = driving_lmk_crop_lst[initial_source_idx]
            x_d_0_info = x_d_info_lst[initial_source_idx]
            
            vivid_multiplier = options.get("vivid_multiplier", 1.3)
            input_eye_ratio_lst = [calc_eye_close_ratio(_[None]) for _ in driving_lmk_crop_lst]
            input_lip_ratio_lst = [calc_lip_close_ratio(_[None]) for _ in driving_lmk_crop_lst]

            for i in range(len(I_d_lst)):
                if i in camera_change_indices:
                    I_s_scene = I_d_lst[i]
                    x_s_info = wrapper.get_kp_info(I_s_scene)
                    f_s = wrapper.extract_feature_3d(I_s_scene)
                    x_s = wrapper.transform_keypoint(x_s_info)
                    x_d_0_info = x_d_info_lst[i]

                x_d_i_info = x_d_info_lst[i]
                x_retargeted = x_s.clone()
                delta_new = x_d_i_info['exp'] * vivid_multiplier
                
                if options.get("eye_retargeting", True):
                    combined_eye_ratio = wrapper.calc_combined_eye_ratio(input_eye_ratio_lst[i], source_lmk)
                    eyes_delta = wrapper.retarget_eye(x_s, combined_eye_ratio)
                    if eyes_delta is not None: x_retargeted += eyes_delta * vivid_multiplier
                if options.get("lip_retargeting", True):
                    combined_lip_ratio = wrapper.calc_combined_lip_ratio(input_lip_ratio_lst[i], source_lmk)
                    lip_delta = wrapper.retarget_lip(x_s, combined_lip_ratio)
                    if lip_delta is not None: x_retargeted += lip_delta * vivid_multiplier

                R_new = get_rotation_matrix(x_d_i_info['pitch'], x_d_i_info['yaw'], x_d_i_info['roll'])
                scale_new = x_d_i_info['scale']
                t_model = x_d_i_info['t']

                x_d_i_new = scale_new * (x_retargeted @ R_new + delta_new) + t_model
                out = wrapper.warp_decode(f_s, x_s, x_d_i_new)
                I_p_i = cv2.resize(wrapper.parse_output(out['out'])[0], (512, 512))
                
                M_c2o = d_M_c2o_lst[i]
                mask_crop = cv2.GaussianBlur(cv2.circle(np.zeros((512, 512), dtype=np.float32), (256, 256), 245, 1.0, -1), (101, 101), 0)
                mask_ori = prepare_paste_back((mask_crop * 255).astype(np.uint8), M_c2o, (video_w, video_h))
                if len(mask_ori.shape) == 2: mask_ori = mask_ori[:, :, np.newaxis]
                I_p_i_stitched = paste_back(I_p_i, M_c2o, d_rgb_lst[i], mask_ori)
                I_p_lst_total.append(I_p_i_stitched)
                
                frames_done += 1
                if frames_done % 10 == 0:
                    prog = min(95, 15 + int((frames_done / (total_frames_est or 1)) * 80))
                    try:
                        if job and hasattr(runpod.serverless, "progress"):
                            runpod.serverless.progress(job, prog)
                    except: pass
                    update_job_status(job_id, "processing", progress=prog)

        images2video(I_p_lst_total, wfp=tmp_out_raw, fps=25)
        ffmpeg = iff.get_ffmpeg_exe()
        ffmpeg_cmd = [ffmpeg, "-y", "-i", tmp_out_raw, "-i", tmp_in_vid, "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", tmp_out_fin]
        subprocess.run(ffmpeg_cmd, capture_output=True)

        if os.path.exists(tmp_out_fin):
            with open(tmp_out_fin, "rb") as f:
                res_b64 = base64.b64encode(f.read()).decode()
                update_job_status(job_id, "completed", progress=100, result=res_b64)
                return {"status": "success", "video": res_b64, "version": VERSION}
        return {"status": "error", "message": "FFmpeg output missing"}

    except Exception as e:
        error_info = f"{str(e)}\n{traceback.format_exc()}"
        update_job_status(job_id, "error", error=error_info)
        return {"status": "error", "message": str(e), "traceback": traceback.format_exc()}
    finally:
        shutil.rmtree(split_dir, ignore_errors=True)
        for p in [tmp_in_img, tmp_in_vid, tmp_out_raw, tmp_out_fin]:
            if os.path.exists(p): os.remove(p)

def handler(job):
    init_firebase() # Ensure firebase is ready
    job_id = job.get("id")
    inp = job.get("input", {})
    if inp.get("task") == "generate_video":
        update_job_status(job_id, "started", progress=1)
        return process_video(inp.get("image"), inp.get("video"), inp.get("options", {}), job=job)
    return {"status": "error", "message": "Invalid task"}

if __name__ == "__main__":
    runpod.serverless.start({"handler": handler})
