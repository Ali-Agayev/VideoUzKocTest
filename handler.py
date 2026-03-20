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
VERSION = "11.13.0 (VOICE CLONING ON RUNPOD)"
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
    """Lazy-load heavy src imports (v11.11.5 - LOG ALIGNED)"""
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
        
        # Explicit dict creation to avoid any KeyError at source
        mod_dict = {
            "get_rotation_matrix": get_rotation_matrix,
            "images2video": images2video,
            "load_video": load_video,
            "load_image_rgb": load_image_rgb,
            "prepare_paste_back": prepare_paste_back,
            "paste_back": paste_back,
            "calc_eye_close_ratio": calc_eye_close_ratio,
            "calc_lip_close_ratio": calc_lip_close_ratio,
            "iff": iff,
            "cv2": cv2,
            "np": np,
            "imageio": imageio
        }
        
        # Final Verification
        required = ["load_image_rgb", "load_video", "images2video", "cv2", "np"]
        for k in required:
            if k not in mod_dict:
                raise KeyError(f"CRITICAL: Key {k} missing from mod_dict after successful imports!")
        
        return mod_dict
    except Exception as e:
        print(f"[CRITICAL] Import failed: {e}")
        # Add debug info for pathing
        import sys
        print(f"DEBUG sys.path: {sys.path}")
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
        
        # [v11.59] Restored pure PyTorch default precision for MAX SPEED.
        # Manual half precision casting destroyed the computation graph.
        inf_cfg.flag_use_half_precision = False
        
        # RTX 4090 has 24GB VRAM, increase batch size for faster processing
        inf_cfg.mask_crop = None # Reset
        # We can pass batch size later during process_video if needed
        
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

def process_video(i_b64, v_b64, options=None, job=None, check_cancelled=None):
    job_id = job.get("id") if job else "local"
    update_job_status(job_id, "processing", progress=5)
    
    print(f"--- Processing Video v{VERSION} ---")
    options = options or {}
    
    # Lazy load modular components
    mod = get_modular_imports()
    cv2, np, imageio = mod["cv2"], mod["np"], mod["imageio"]
    iff, load_video, load_image_rgb = mod["iff"], mod["load_video"], mod["load_image_rgb"]
    images2video, get_rotation_matrix = mod["images2video"], mod["get_rotation_matrix"]
    prepare_paste_back, paste_back = mod["prepare_paste_back"], mod["paste_back"]
    calc_eye_close_ratio, calc_lip_close_ratio = mod["calc_eye_close_ratio"], mod["calc_lip_close_ratio"]

    # Import Utilities from our app package (Paths fixed in setup_paths)
    from src.utils.video import get_fps
    import shutil

    wrapper, cropper = get_models()
    
    uid = str(time.time()).replace(".", "")
    tmp_in_img = os.path.join(TEMP_DIR, f"in_{uid}.png")
    tmp_in_vid = os.path.join(TEMP_DIR, f"in_{uid}.mp4")
    tmp_out_raw = os.path.join(TEMP_DIR, f"raw_{uid}.mp4")
    tmp_out_fin = os.path.join(TEMP_DIR, f"fin_{uid}.mp4")
    split_dir = os.path.join(TEMP_DIR, f"split_{uid}")

    try:
        # Save inputs
        with open(tmp_in_img, "wb") as f: f.write(safe_b64decode(i_b64))
        with open(tmp_in_vid, "wb") as f: f.write(safe_b64decode(v_b64))

        # --- 1. PREPARE SOURCE IDENTITY ---
        print("[PROCESS] Preparing source identity...")
        source_rgb = load_image_rgb(tmp_in_img)
        from src.config.crop_config import CropConfig
        source_crop_ret = cropper.crop_source_image(
            source_rgb, 
            CropConfig(), 
            face_index=options.get("source_face_index", 0)
        )
        if source_crop_ret is None:
            raise ValueError("No face detected in source image!")
        
        I_s = wrapper.prepare_source(source_crop_ret['img_crop_256x256'])
        f_s = wrapper.extract_feature_3d(I_s)
        x_s_info = wrapper.get_kp_info(I_s)
        x_s = wrapper.transform_keypoint(x_s_info)
        x_c_s = x_s_info['kp']
        R_s = get_rotation_matrix(x_s_info['pitch'], x_s_info['yaw'], x_s_info['roll'])
        source_lmk = source_crop_ret['lmk_crop'] # Standard landmarks for ratio calc

        # --- 2. PREPARE DRIVING VIDEO ---
        original_fps = get_fps(tmp_in_vid)
        print(f"[PROCESS] Detected original FPS: {original_fps}")
        
        # [v11.57 RADICAL SIMPLIFICATION] 
        # User requested maximum speed for single-shot talking heads.
        # We completely removed detect_scenes and split_video to skip the 1.5 min FFmpeg parsing overhead.
        # We load the entire video as one single continuous chunk.
        
        d_rgb_lst = load_video(tmp_in_vid)
        if not d_rgb_lst:
            raise ValueError("Failed to load driving video frames!")
            
        video_h, video_w = d_rgb_lst[0].shape[:2]
        I_p_lst_total = []
        frames_done = 0
            
        # --- 3. ANIMATION LOOP ---
        # [v11.18] Normal Tracking for the single continuous video
        ret_d = cropper.crop_driving_video(
            d_rgb_lst, 
            face_index=options.get("driving_face_index", 0)
        )
        
        if not ret_d or len(ret_d.get('frame_crop_lst', [])) == 0:
            print("[PROCESS] NO FACE DETECTED in the driving video. Returning original frames.")
            I_p_lst_total.extend(d_rgb_lst)
        else:
            d_rgb_crop_lst = ret_d['frame_crop_lst']
            driving_lmk_crop_lst = ret_d['lmk_crop_lst']
            d_M_c2o_lst = ret_d['M_c2o_lst']
            
            # Prepare driving keypoints
            d_rgb_crop_256x256_lst = [cv2.resize(_, (256, 256)) for _ in d_rgb_crop_lst]
            I_d_lst = wrapper.prepare_videos(d_rgb_crop_256x256_lst)
            x_d_info_lst = [wrapper.get_kp_info(I_d_lst[i]) for i in range(len(I_d_lst))]
            
            # --- [v11.49] AUTOMATIC REFERENCE ANCHOR ---
            best_ref_idx = 0
            
            min_angle_sum = 999.0
            for k in range(len(x_d_info_lst)):
                p = abs(x_d_info_lst[k]['pitch'].item() if hasattr(x_d_info_lst[k]['pitch'], 'item') else x_d_info_lst[k]['pitch'])
                y = abs(x_d_info_lst[k]['yaw'].item() if hasattr(x_d_info_lst[k]['yaw'], 'item') else x_d_info_lst[k]['yaw'])
                r = abs(x_d_info_lst[k]['roll'].item() if hasattr(x_d_info_lst[k]['roll'], 'item') else x_d_info_lst[k]['roll'])
                total_angle = p + y + r
                if total_angle < min_angle_sum:
                    min_angle_sum = total_angle
                    best_ref_idx = k
            print(f"[PROCESS] Selected frame {best_ref_idx} as optimal neutral reference anchor.")
            
            x_d_0_info_optimal = x_d_info_lst[best_ref_idx]
            
            # Face Swap Mode needs driving pose, scale, translation to paste back onto driving body
            # [v11.62] Dampened expression multiplier from 1.5 to 0.8 to prevent the "huge lips/eyes" ballooning effect.
            vivid_multiplier = options.get("vivid_multiplier", 0.8)
            input_eye_ratio_lst = [calc_eye_close_ratio(_[None]) for _ in driving_lmk_crop_lst]
            input_lip_ratio_lst = [calc_lip_close_ratio(_[None]) for _ in driving_lmk_crop_lst]
            
            # Smart Stretch Ratio commands how much the source identity bends and stretches
            # to fit the driving head's innate shape (useful for tilts/turns matching)
            smart_stretch = options.get("smart_stretch_ratio", 0.60) # Increased to 60% for extreme head turns/tilts

            import concurrent.futures
            import threading
            
            # [v11.67] Thread-safe progress tracking
            progress_lock = threading.Lock()
            frames_done_val = [0]
            total_frames = len(I_d_lst)

            # --- [v11.63] EXTREME MULTI-THREADED RENDERING PIPELINE ---
            # PyTorch GPU runs lightning fast (30ms per frame), but Python/OpenCV CPU calculations 
            # (Gaussian Blurs, Affine Warps, Alpha Blending, Zigzags) were stalling the RTX 4090.
            # We now separate the GPU inference from the CPU rendering, and blast the 
            # rendering across 12 concurrent C++ threads, bypassing the Python GIL entirely!
            
            gpu_results = []
            
            # 1. PURE PYTORCH GPU INFERENCE LOOP
            print(f"[PROCESS] Running High-Speed GPU Inference for {len(I_d_lst)} frames...")
            for i in range(len(I_d_lst)):
                if check_cancelled and check_cancelled():
                    raise Exception("Job cancelled by user")
                
                x_d_i_info = x_d_info_lst[i]
                
                # --- FACE SWAP MOTION TRANSFER & SMART STRETCH ---
                R_new = get_rotation_matrix(x_d_i_info['pitch'], x_d_i_info['yaw'], x_d_i_info['roll'])
                
                base_ratio = (x_d_i_info['scale'][0, 0] / max(x_s_info['scale'][0, 0], 1e-5)).item()
                # [v11.65] RESTORED ORIGINAL SCALE: Fixed the double-chin gap.
                dampened_ratio = 1.0 + (base_ratio - 1.0) * 0.12 
                smart_scale_multiplier = options.get("face_scale", 1.0) * dampened_ratio
                
                scale_new = x_d_i_info['scale'] * smart_scale_multiplier
                t_new = x_d_i_info['t'].clone()
                t_new[..., 2].fill_(0)
                
                # [v11.66] ANTI-MUTANT STABILIZATION: Clamping and slightly lower default (0.80)
                vivid_safe = options.get("vivid_multiplier", 0.80)
                delta_new = (x_d_i_info['exp'] - x_d_0_info_optimal['exp']) * vivid_safe + x_s_info['exp']
                # Hard clamp prevents the keypoints from exploding during extreme driver movements (The Mutant Bug)
                delta_new = torch.clamp(delta_new, -3.5, 3.5)
                
                x_c_blended = x_c_s * (1.0 - smart_stretch) + x_d_0_info_optimal['kp'] * smart_stretch
                x_d_i_new = scale_new * (x_c_blended @ R_new + delta_new) + t_new

                # [v11.64] DISABLED Absolute Retargeting HACK: These added massive extra offsets and caused the cartoon eyes!
                # Note: We forcefully use `if False:` because the frontend API might be explicitly passing `true`!
                if False:
                    eyes_delta = wrapper.retarget_eye(x_s, wrapper.calc_combined_eye_ratio(input_eye_ratio_lst[i], source_lmk))
                    if eyes_delta is not None: x_d_i_new += eyes_delta * 0.2
                if False:
                    lip_delta = wrapper.retarget_lip(x_s, wrapper.calc_combined_lip_ratio(input_lip_ratio_lst[i], source_lmk))
                    if lip_delta is not None: x_d_i_new += lip_delta * 0.2
                
                if options.get("neural_stitching", False):
                    try: x_d_i_new = wrapper.stitching(x_s, x_d_i_new)
                    except Exception: pass

                # --- [v11.59] FAST INFERENCE (Restored from FP16 Crash Bug) ---
                out = wrapper.warp_decode(f_s, x_s, x_d_i_new)
                I_p_i = cv2.resize(wrapper.parse_output(out['out'])[0], (512, 512))
                
                gpu_results.append({
                    'idx': i,
                    'I_p_i': I_p_i,
                    'M_c2o': d_M_c2o_lst[i],
                    'target_bg': d_rgb_lst[i],
                    'lmk_512': driving_lmk_crop_lst[i]
                })

            # 2. PURE C++ OPENCV MULTI-THREADED RENDERER
            print(f"[PROCESS] Blasting OPENCV Rendering across 12 CPU Cores...")
            
            def render_pipeline(payload):
                i = payload['idx']
                I_p_i = payload['I_p_i']
                M_c2o = payload['M_c2o']
                target_bg = payload['target_bg']
                lmk_512 = payload['lmk_512']
                
                # --- [v11.67] PROFESSIONAL COLOR MATCHING (RGB MEAN-SHIFT) ---
                # We sample the forehead area from both the AI face and the original background
                # to calculate the lighting/color gap and "shift" the AI face to match.
                highest_idx = np.argsort(lmk_512[:, 1])[:20]
                forehead_pts = lmk_512[highest_idx].copy()
                
                try:
                    fh_min_x, fh_max_x = int(np.min(forehead_pts[:, 0])), int(np.max(forehead_pts[:, 0]))
                    fh_min_y, fh_max_y = int(np.min(forehead_pts[:, 1])) - 10, int(np.max(forehead_pts[:, 1]))
                    
                    # Ensure coordinates stay in 512x512 bounds
                    fh_min_x, fh_max_x = max(0, fh_min_x), min(511, fh_max_x)
                    fh_min_y, fh_max_y = max(0, fh_min_y), min(511, fh_max_y)

                    if (fh_max_x > fh_min_x) and (fh_max_y > fh_min_y):
                        sample_fh_ai = I_p_i[fh_min_y:fh_max_y, fh_min_x:fh_max_x]
                        
                        # Warp the background back to 512x512 to compare skin tones in the same space
                        M_inv = cv2.invertAffineTransform(M_c2o)
                        I_bg_512 = cv2.warpAffine(target_bg, M_inv, (512, 512))
                        sample_fh_bg = I_bg_512[fh_min_y:fh_max_y, fh_min_x:fh_max_x]
                        
                        if sample_fh_ai.size > 0 and sample_fh_bg.size > 0:
                            mean_ai = np.mean(sample_fh_ai, axis=(0, 1))
                            mean_bg = np.mean(sample_fh_bg, axis=(0, 1))
                            color_diff = mean_bg - mean_ai
                            # Apply 85% of the difference to harmonize skin tones without over-saturating
                            I_p_i = np.clip(I_p_i.astype(np.float32) + color_diff * 0.85, 0, 255).astype(np.uint8)
                except Exception as e:
                    print(f"[DEBUG] Color matching failed for kadr {i}: {e}")

                # [v11.66] Smooth physical forehead dome
                forehead_pts[:, 1] -= 35
                full_face_pts = np.vstack([lmk_512, forehead_pts])
                hull = cv2.convexHull(np.round(full_face_pts).astype(np.int32))
                face_mask = np.zeros((512, 512), dtype=np.uint8)
                cv2.fillPoly(face_mask, [hull], 255)
                
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                face_mask = cv2.erode(face_mask, kernel, iterations=1)
                face_mask_float = cv2.GaussianBlur(face_mask, (15, 15), 0).astype(np.float32) / 255.0
                
                mask_crop_uint8 = (face_mask_float * 255).astype(np.uint8)
                mask_ori = prepare_paste_back(mask_crop_uint8, M_c2o, (video_w, video_h))
                if len(mask_ori.shape) == 2: mask_ori = mask_ori[:, :, np.newaxis]
                
                if options.get("blur_background", False):
                    target_bg = cv2.GaussianBlur(target_bg, (45, 45), 0)
                
                I_p_i_stitched = paste_back(I_p_i, M_c2o, target_bg, mask_ori)
                
                # Update progress via lock to ensure UI doesn't hang
                with progress_lock:
                    frames_done_val[0] += 1
                    if frames_done_val[0] % 5 == 0:
                        prog = min(95, 20 + (frames_done_val[0] * 70 // total_frames))
                        update_job_status(job_id, "processing", progress=prog)
                
                return I_p_i_stitched
                
            # Fire 8 background threads (Lowered from 12 to 8 to prevent CPU thrashing/hangs)
            print(f"[PROCESS] Blasting Rendering across 8 CPU Cores...")
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
                I_p_lst_total = list(executor.map(render_pipeline, gpu_results))
                
            print(f"[PROCESS] Multi-threaded rendering COMPLETE. Moving to FFMPEG...")
            update_job_status(job_id, "processing", progress=92)
            
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        # --- 4. FINALIZE (HIGH QUALITY) ---
        images2video(I_p_lst_total, wfp=tmp_out_raw, fps=original_fps)
        ffmpeg = iff.get_ffmpeg_exe()
        # [v11.14] crf=12 (was 18) = much higher quality, preset=slow for better compression
        ffmpeg_cmd = [
            ffmpeg, "-y",
            "-i", tmp_out_raw, "-i", tmp_in_vid,
            "-map", "0:v:0", "-map", "1:a:0?",
            "-c:v", "libx264", "-crf", "12", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-shortest", tmp_out_fin
        ]
        subprocess.run(ffmpeg_cmd, capture_output=True)

        if os.path.exists(tmp_out_fin):
            with open(tmp_out_fin, "rb") as f:
                res_b64 = base64.b64encode(f.read()).decode()
                update_job_status(job_id, "completed", progress=100, result=res_b64)
                return {"status": "success", "video": res_b64, "version": VERSION}
    except Exception as e:
        error_info = f"{str(e)}\n{traceback.format_exc()}"
        update_job_status(job_id, "error", error=error_info)
        return {"status": "error", "message": str(e), "traceback": traceback.format_exc()}
    finally:
        shutil.rmtree(split_dir, ignore_errors=True)
        for p in [tmp_in_img, tmp_in_vid, tmp_out_raw, tmp_out_fin]:
            if os.path.exists(p): os.remove(p)

def process_voice(source_audio_b64: str, target_audio_b64: str, job=None):
    """
    Process Voice Cloning using OpenVoice V2 on RunPod.
    """
    job_id = job.get("id") if job else "unknown"
    print(f"[PROCESS] Starting voice cloning for job {job_id}")
    
    tmp_src = os.path.join(TEMP_DIR, f"src_{job_id}.wav")
    tmp_tgt = os.path.join(TEMP_DIR, f"tgt_{job_id}.wav")
    tmp_out = os.path.join(TEMP_DIR, f"out_{job_id}.wav")
    
    try:
        # Decode inputs
        with open(tmp_src, "wb") as f: f.write(base64.b64decode(source_audio_b64))
        with open(tmp_tgt, "wb") as f: f.write(base64.b64decode(target_audio_b64))
        
        # Add OpenVoice to path
        ov_path = os.path.join(BASE_PATH, "app", "utils", "openvoice_src")
        if ov_path not in sys.path: sys.path.append(ov_path)
            
        from openvoice.api import ToneColorConverter
        
        checkpoint_dir = os.path.join(ov_path, "checkpoints_v2")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        
        config_path = os.path.join(checkpoint_dir, "converter", "config.json")
        ckpt_path = os.path.join(checkpoint_dir, "converter", "checkpoint.pth")
        
        print("[PROCESS] Loading ToneColorConverter...")
        converter = ToneColorConverter(config_path, device=device, enable_watermark=False)
        converter.load_ckpt(ckpt_path)
        
        base_se_path = os.path.join(checkpoint_dir, "base_speakers", "ses", "en-newest.pth")
        base_se = torch.load(base_se_path, map_location=device)
        
        print("[PROCESS] Extracting Target SE...")
        target_se = converter.extract_se(tmp_tgt)
        
        print("[PROCESS] Converting Voice...")
        converter.convert(
            audio_src_path=tmp_src,
            src_se=base_se,
            tgt_se=target_se,
            output_path=tmp_out,
            tau=0.3
        )
        
        if os.path.exists(tmp_out):
            with open(tmp_out, "rb") as f:
                res_b64 = base64.b64encode(f.read()).decode()
            return {"status": "success", "audio": res_b64, "version": VERSION}
        else:
            raise Exception("Output audio file not generated")
            
    except Exception as e:
        error_info = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[ERROR] Voice cloning failed: {error_info}")
        return {"status": "error", "message": str(e), "traceback": traceback.format_exc()}
    finally:
        # Cleanup
        for p in [tmp_src, tmp_tgt, tmp_out]:
            if os.path.exists(p): os.remove(p)
        if torch.cuda.is_available(): torch.cuda.empty_cache()

def handler(job):
    init_firebase() # Ensure firebase is ready
    job_id = job.get("id")
    inp = job.get("input", {})
    if inp.get("task") == "generate_video":
        update_job_status(job_id, "started", progress=1)
        return process_video(inp.get("image"), inp.get("video"), inp.get("options", {}), job=job)
    
    if inp.get("task") == "clone_voice":
        update_job_status(job_id, "started", progress=1)
        # Note: the client will send 'source_audio' (the speech) and 'target_audio' (the voice pattern)
        return process_voice(inp.get("source_audio"), inp.get("target_audio"), job=job)
        
    return {"status": "error", "message": "Invalid task"}

if __name__ == "__main__":
    runpod.serverless.start({"handler": handler})
