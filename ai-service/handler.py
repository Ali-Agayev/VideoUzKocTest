import runpod
import torch
import os
import base64
import time
import traceback
import sys
import subprocess
from huggingface_hub import hf_hub_download

# --- VERSIONING ---
VERSION = "11.1 (TRUE CAMERA ADAPTATION - Source from video, not image)"

# --- PATH CONFIGURATION ---
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
LP_PATH = os.path.join(BASE_PATH, "app", "utils", "liveportrait_src")
if LP_PATH not in sys.path:
    sys.path.insert(0, LP_PATH)

MODELS_DIR = os.path.join(BASE_PATH, "app", "models", "checkpoints")
TEMP_DIR = os.path.join(BASE_PATH, "temp")
os.makedirs(TEMP_DIR, exist_ok=True)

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
    """Returns (wrapper_instance, cropper_instance) using local imports to be safe"""
    global _wrapper, _cropper
    
    # IMPORT INSIDE TO AVOID SCOPE ISSUES
    from src.config.inference_config import InferenceConfig
    from src.config.crop_config import CropConfig
    from src.live_portrait_wrapper import LivePortraitWrapper
    from src.utils.cropper import Cropper

    if _wrapper is None:
        print(f"--- INIT MODELS v{VERSION} ---")
        download_weights()
        
        inf_cfg = InferenceConfig()
        inf_cfg.flag_use_half_precision = True 
        inf_cfg.checkpoint_F = os.path.join(MODELS_DIR, "liveportrait/base_models/appearance_feature_extractor.pth")
        inf_cfg.checkpoint_M = os.path.join(MODELS_DIR, "liveportrait/base_models/motion_extractor.pth")
        inf_cfg.checkpoint_G = os.path.join(MODELS_DIR, "liveportrait/base_models/spade_generator.pth")
        inf_cfg.checkpoint_W = os.path.join(MODELS_DIR, "liveportrait/base_models/warping_module.pth")
        inf_cfg.checkpoint_S = os.path.join(MODELS_DIR, "liveportrait/retargeting_models/stitching_retargeting_module.pth")
        
        c_cfg = CropConfig()
        c_cfg.insightface_root = os.path.join(MODELS_DIR, "insightface")
        c_cfg.landmark_ckpt_path = os.path.join(MODELS_DIR, "liveportrait/landmark.onnx")
        
        _wrapper = LivePortraitWrapper(inference_cfg=inf_cfg)
        _cropper = Cropper(crop_cfg=c_cfg)
        
    return _wrapper, _cropper

def safe_b64decode(b64_str):
    """Safely decode base64, removing potential data URL prefix"""
    if not b64_str: return b""
    if "," in b64_str:
        b64_str = b64_str.split(",")[1]
    try:
        return base64.b64decode(b64_str)
    except Exception as e:
        print(f"[ERROR] Base64 decode failed: {e}")
        return b""
def process_video(i_b64, v_b64, options=None):
    print(f"--- Processing Video v{VERSION} ---")
    options = options or {}
    
    # AI QUALITY SETTINGS
    task_type = options.get("task", "generate_video")
    
    # [v9.6 FACE SWAP API]
    # If the user strictly wants to "swap face" (preserve video body),
    # we auto-enable the Hybrid Mode and set optimal parameters.
    if task_type == "face_swap":
        print("[INFO] Task: FACE SWAP (v9.6)")
        options["source_body_missing"] = True  # Force Hybrid Mode
        options["driving_multiplier"] = 1.0    # Keep original video speed
        options["eye_retargeting"] = True
        options["lip_retargeting"] = True
    
    flag_eye_retargeting = options.get("eye_retargeting", True)
    flag_lip_retargeting = options.get("lip_retargeting", True)
    driving_multiplier = options.get("driving_multiplier", 1.0)
    
    # RTX 4090 OPTIMIZATION
    import torch
    torch.backends.cudnn.benchmark = True
    
    # LOCAL IMPORTS FOR UTILS
    import cv2
    import numpy as np
    import imageio
    import shutil
    import shutil
    from src.utils.camera import get_rotation_matrix
    from src.utils.video import images2video
    from src.utils.io import load_image_rgb, load_video
    from src.utils.crop import prepare_paste_back, paste_back
    import imageio_ffmpeg as iff
    # [v10.0] Import Smart Splitter
    from src.utils.video_splitter import detect_scenes, split_video, concat_videos
    # [v10.0] Import Smart Splitter
    from src.utils.video_splitter import detect_scenes, split_video, concat_videos

    wrapper, cropper = get_models()
    
    # [v10.7] DISABLE FP16 for RunPod compatibility (FINAL)
    # RunPod GPU doesn't support LayerNormKernelImpl in half precision
    # Trade-off: Slower (1+ min) but works without errors
    wrapper.inference_cfg.flag_use_half_precision = False
    print(f"[STARTUP] Version: {VERSION}")
    print(f"[STARTUP] FP16 Status: {wrapper.inference_cfg.flag_use_half_precision}")
    
    uid = str(time.time()).replace(".", "")
    tmp_in_img = os.path.join(TEMP_DIR, f"in_{uid}.png")
    tmp_in_vid = os.path.join(TEMP_DIR, f"in_{uid}.mp4")
    tmp_out_raw = os.path.join(TEMP_DIR, f"raw_{uid}.mp4")
    tmp_out_fin = os.path.join(TEMP_DIR, f"fin_{uid}.mp4")
    # [v10.0] Scene Split Dir
    split_dir = os.path.join(TEMP_DIR, f"split_{uid}")
    # [v10.0] Scene Split Dir
    split_dir = os.path.join(TEMP_DIR, f"split_{uid}")
    # [v10.0] Scene Split Dir
    split_dir = os.path.join(TEMP_DIR, f"split_{uid}")

    # Diagnostic data
    diag = {}

    try:
        # 1. Decode and Save Files
        img_bytes = safe_b64decode(i_b64)
        vid_bytes = safe_b64decode(v_b64)
        
        diag["img_size"] = len(img_bytes)
        diag["vid_size"] = len(vid_bytes)
        
        with open(tmp_in_img, "wb") as f: f.write(img_bytes)
        with open(tmp_in_vid, "wb") as f: f.write(vid_bytes)

        # 2. Load Source Image
        src_rgb = None
        try:
            src_rgb = load_image_rgb(tmp_in_img)
        except Exception:
            reader = imageio.get_reader(tmp_in_img)
            src_rgb = next(iter(reader))
            reader.close()

        if src_rgb is None:
            return {"status": "error", "message": "Failed to load source image", "diag": diag}

        # 3. Crop and Prepare Source (v8.9 World-Class Sync)
        # [v9.4 ULTRA-WIDE BODY]
        # Increased scale 2.5 -> 3.5 to include shoulders, chest, and hands.
        # This prevents the "floating head" look by animating the torso.
        cropper.crop_cfg.scale = 3.5
        cropper.crop_cfg.scale_crop_driving_video = 3.5
        cropper.crop_cfg.vy_ratio = -0.1
        cropper.crop_cfg.vy_ratio_crop_driving_video = -0.1
        c_info = cropper.crop_source_image(src_rgb, cropper.crop_cfg)
        if c_info is None: return {"status": "error", "message": "No face found in source image", "diag": diag}

        # [v9.0] PREPARE CLEAN BACKGROUND
        # We clear the original face area so it doesn't leave a "halo" or "ghost"
        source_lmk = c_info['lmk_crop']
        mask_inpaint = np.zeros(src_rgb.shape[:2], dtype=np.uint8)
        hull = cv2.convexHull(source_lmk.astype(np.int32))
        cv2.drawContours(mask_inpaint, [hull], -1, 255, -1)
        # Deep dilation to ensure background behind hair/neck is perfectly clean
        # [v9.3] Increased dilation to 5 (was 3) to kill the "Halo"
        mask_inpaint = cv2.dilate(mask_inpaint, np.ones((51, 51), np.uint8), iterations=5)
        src_rgb_clean = cv2.inpaint(src_rgb, mask_inpaint, 7, cv2.INPAINT_TELEA)
        # The base background is now clean
        src_rgb_base = src_rgb_clean.copy()

        # [v11.1] SOURCE EXTRACTION MOVED TO VIDEO PROCESSING
        # OLD (BROKEN): Extract source from input image
        # This caused misalignment because image pose != video pose
        # NEW: Extract source from video's first frame (see line ~270)
        # 
        # I_s = wrapper.prepare_source(c_info['img_crop_256x256'])
        # x_s_info = wrapper.get_kp_info(I_s)
        # R_s = get_rotation_matrix(x_s_info['pitch'], x_s_info['yaw'], x_s_info['roll'])
        # f_s = wrapper.extract_feature_3d(I_s)
        # x_s = wrapper.transform_keypoint(x_s_info)


        # [v10.0] SCENE DETECTION PIPELINE
        # Instead of processing the whole video at once, we detect scenes and split it.
        print(f"[INFO] Detecting Scenes in {tmp_in_vid}...")
        try:
            scenes = detect_scenes(tmp_in_vid, threshold=27.0)
            chunk_paths = split_video(tmp_in_vid, scenes, split_dir)
            print(f"[INFO] Video split into {len(chunk_paths)} scenes.")
            
            # [v10.6 FORCE VIDEO BODY - ALWAYS]
            # User wants: Face from image + Body from video + Video dimensions
            # This ensures output matches input video resolution
            flag_paste_back_to_video = True
            print("[INFO] FORCED Hybrid Mode: Using video body + video dimensions")
                
        except Exception as e:
            print(f"[WARN] Scene detection failed: {e}. Falling back to single pass.")
            chunk_paths = [tmp_in_vid]

        I_p_lst_total = []

        # PROCESS EACH SCENE CHUNK
        for chunk_idx, chunk_path in enumerate(chunk_paths):
            print(f"--- Processing Scene {chunk_idx+1}/{len(chunk_paths)} ---")
            
            # 4. Load Driving Video Chunk
            d_rgb_lst = load_video(chunk_path)
            if not d_rgb_lst:
                print(f"[WARN] Failed to load chunk {chunk_path}, skipping.")
                continue
            
            # [v10.5] TRACK VIDEO DIMENSIONS
            # Create background canvas matching VIDEO size (not source image size)
            video_h, video_w = d_rgb_lst[0].shape[:2]
            video_bg_canvas = np.zeros((video_h, video_w, 3), dtype=np.uint8)

            # 5. Process Driving Animation (Chunk)
            ret_d = cropper.crop_driving_video(d_rgb_lst)
            if ret_d is None:
                print(f"[WARN] No face in scene {chunk_idx}, appending original frames.")
                I_p_lst_total.extend(d_rgb_lst) 
                continue
            
            d_rgb_crop_lst = ret_d['frame_crop_lst']
            driving_lmk_crop_lst = ret_d['lmk_crop_lst']
            d_M_c2o_lst = ret_d['M_c2o_lst'] 
            
            d_rgb_crop_256x256_lst = [cv2.resize(_, (256, 256)) for _ in d_rgb_crop_lst]
            I_d_lst = wrapper.prepare_videos(d_rgb_crop_256x256_lst)
            
            # [v11.0 DYNAMIC CAMERA ANGLE ADAPTATION]
            # Pre-extract ALL keypoint info to detect camera angle changes
            print(f"[INFO] Extracting keypoint info for {len(I_d_lst)} frames...")
            x_d_info_lst = [wrapper.get_kp_info(I_d_lst[i]) for i in range(len(I_d_lst))]
            
            # Detect camera angle changes using pose analysis
            from app.utils.camera_detector import detect_camera_changes, get_adaptive_reference_idx
            camera_change_indices = detect_camera_changes(
                x_d_info_lst, 
                threshold_angle=options.get("camera_angle_threshold", 15.0),
                threshold_scale=options.get("camera_scale_threshold", 0.3),
                min_frame_gap=options.get("camera_min_gap", 10)
            )
            print(f"[INFO] Camera changes detected at frames: {camera_change_indices}")
            
            # [v11.1] EXTRACT INITIAL SOURCE FROM VIDEO (NOT IMAGE!)
            # This is the KEY FIX: Use video's first frame for source extraction
            # This ensures source pose matches video pose from the start
            initial_source_idx = get_adaptive_reference_idx(len(I_d_lst))
            print(f"[INFO] Extracting initial source features from video frame {initial_source_idx}...")
            
            I_s_initial = I_d_lst[initial_source_idx]
            x_s_info = wrapper.get_kp_info(I_s_initial)
            R_s = get_rotation_matrix(x_s_info['pitch'], x_s_info['yaw'], x_s_info['roll'])
            f_s = wrapper.extract_feature_3d(I_s_initial)
            x_s = wrapper.transform_keypoint(x_s_info)
            
            print(f"[INFO] Initial source pose: pitch={x_s_info['pitch'].item():.3f}, yaw={x_s_info['yaw'].item():.3f}, roll={x_s_info['roll'].item():.3f}")
            
            # Set initial reference frame (skip first frame if possible to avoid blur)
            initial_ref_idx = get_adaptive_reference_idx(len(I_d_lst))
            
            # Initialize current reference (will be updated when camera changes)
            current_ref_idx = initial_ref_idx
            x_d_0_info = x_d_info_lst[current_ref_idx]
            R_d_0 = get_rotation_matrix(x_d_0_info['pitch'], x_d_0_info['yaw'], x_d_0_info['roll'])
            
            # [FIX] Restore missing definitions accidentally deleted
            vivid_multiplier = options.get("vivid_multiplier", 1.3)
            # [v9.5] Hybrid Mode default check (can be overridden by Auto-Reflex above)
            if 'flag_paste_back_to_video' not in locals():
                flag_paste_back_to_video = options.get("source_body_missing", False)
            
            # Pre-calc ratios for this chunk
            from src.utils.retargeting_utils import calc_eye_close_ratio, calc_lip_close_ratio
            input_eye_ratio_lst = [calc_eye_close_ratio(_[None]) for _ in driving_lmk_crop_lst]
            input_lip_ratio_lst = [calc_lip_close_ratio(_[None]) for _ in driving_lmk_crop_lst]

            # 6. Generate Frames (Chunk) with Dynamic Camera Adaptation
            I_p_lst_chunk = []
            for i in range(len(I_d_lst)):
                # [v11.0] DYNAMIC SOURCE RE-EXTRACTION
                # If camera angle changed at this frame, re-extract source features
                if i in camera_change_indices:
                    print(f"[ADAPT] Frame {i}: Camera change detected, re-extracting source features...")
                    I_s_scene = I_d_lst[i]
                    x_s_info = wrapper.get_kp_info(I_s_scene)
                    R_s = get_rotation_matrix(x_s_info['pitch'], x_s_info['yaw'], x_s_info['roll'])
                    f_s = wrapper.extract_feature_3d(I_s_scene)
                    x_s = wrapper.transform_keypoint(x_s_info)
                    
                    # Update reference frame to current frame
                    current_ref_idx = i
                    x_d_0_info = x_d_info_lst[i]
                    R_d_0 = get_rotation_matrix(x_d_0_info['pitch'], x_d_0_info['yaw'], x_d_0_info['roll'])
                
                # Use pre-extracted keypoint info (no need to call get_kp_info again)
                x_d_i_info = x_d_info_lst[i]
                R_d_i = get_rotation_matrix(x_d_i_info['pitch'], x_d_i_info['yaw'], x_d_i_info['roll'])

                
                x_retargeted = x_s.clone()
                delta_new = x_d_i_info['exp'] * vivid_multiplier
                
                if flag_eye_retargeting:
                    c_d_eyes_i = input_eye_ratio_lst[i]
                    combined_eye_ratio = wrapper.calc_combined_eye_ratio(c_d_eyes_i, source_lmk)
                    eyes_delta = wrapper.retarget_eye(x_s, combined_eye_ratio)
                    if eyes_delta is not None: x_retargeted += eyes_delta * vivid_multiplier
                
                if flag_lip_retargeting:
                    c_d_lip_i = input_lip_ratio_lst[i]
                    combined_lip_ratio = wrapper.calc_combined_lip_ratio(c_d_lip_i, source_lmk)
                    lip_delta = wrapper.retarget_lip(x_s, combined_lip_ratio)
                    if lip_delta is not None: x_retargeted += lip_delta * vivid_multiplier

                R_new = R_d_i
                
                if flag_paste_back_to_video:
                    scale_new = x_d_i_info['scale']
                    t_model = x_d_i_info['t']
                else:
                    scale_new = x_s_info['scale'] * (x_d_i_info['scale'] / x_d_0_info['scale'])
                    t_model = x_s_info['t'].clone() 

                x_d_i_new = scale_new * (x_retargeted @ R_new + delta_new) + t_model
                
                out = wrapper.warp_decode(f_s, x_s, x_d_i_new)
                I_p_i = wrapper.parse_output(out['out'])[0]
                I_p_i_512 = cv2.resize(I_p_i, (512, 512))

                # [v10.5] ALWAYS USE VIDEO DIMENSIONS
                # Paste face onto video-sized canvas (not source image size)
                if flag_paste_back_to_video:
                    M_c2o = d_M_c2o_lst[i]
                    bg_img = d_rgb_lst[i] 
                    mask_crop = np.zeros((512, 512), dtype=np.float32)
                    cv2.circle(mask_crop, (256, 256), 245, 1.0, -1)
                    mask_crop = cv2.GaussianBlur(mask_crop, (101, 101), 0)
                    mask_crop_uint8 = (mask_crop * 255).astype(np.uint8)
                    mask_ori = prepare_paste_back(mask_crop_uint8, M_c2o, (video_w, video_h))
                    if len(mask_ori.shape) == 2: mask_ori = mask_ori[:, :, np.newaxis]
                    I_p_i_stitched = paste_back(I_p_i_512, M_c2o, bg_img, mask_ori)
                else:
                    # Use video canvas instead of source image
                    M_c2o_dyn = c_info['M_c2o'].copy()
                    # Scale M_c2o to video dimensions
                    scale_x = video_w / src_rgb_base.shape[1]
                    scale_y = video_h / src_rgb_base.shape[0]
                    M_c2o_scaled = M_c2o_dyn.copy()
                    M_c2o_scaled[0, 2] *= scale_x
                    M_c2o_scaled[1, 2] *= scale_y
                    
                    t_vid_delta = x_d_i_info['t'] - x_d_0_info['t']
                    delta_crop_px = np.array([t_vid_delta[0, 0].item() * 256, t_vid_delta[0, 1].item() * 256])
                    delta_orig_px = M_c2o_scaled[:2, :2] @ delta_crop_px
                    M_c2o_scaled[0, 2] += delta_orig_px[0]
                    M_c2o_scaled[1, 2] += delta_orig_px[1]
                    
                    mask_crop_dyn = np.zeros((512, 512), dtype=np.float32)
                    cv2.circle(mask_crop_dyn, (256, 256), 245, 1.0, -1)
                    mask_crop_dyn = cv2.GaussianBlur(mask_crop_dyn, (181, 181), 0)
                    mask_crop_dyn_uint8 = (mask_crop_dyn * 255).astype(np.uint8)
                    mask_ori_dyn = prepare_paste_back(mask_crop_dyn_uint8, M_c2o_scaled, (video_w, video_h))
                    if len(mask_ori_dyn.shape) == 2: mask_ori_dyn = mask_ori_dyn[:, :, np.newaxis]
                    # Resize source background to video size
                    src_rgb_video_sized = cv2.resize(src_rgb_base, (video_w, video_h))
                    I_p_i_stitched = paste_back(I_p_i_512, M_c2o_scaled, src_rgb_video_sized, mask_ori_dyn)
                
                I_p_lst_chunk.append(I_p_i_stitched)
            
            I_p_lst_total.extend(I_p_lst_chunk)
            del I_d_lst
            del d_rgb_lst

        # Cleanup split dir
        try:
            shutil.rmtree(split_dir)
        except:
            pass
            
        I_p_lst = I_p_lst_total 
        diag["frames_count"] = len(I_p_lst)

        # 7. Finalize Video
        images2video(I_p_lst, wfp=tmp_out_raw, fps=25)
        
        ffmpeg = iff.get_ffmpeg_exe()
        # [v10.4] PRESERVE INPUT VIDEO RESOLUTION
        # Remove hardcoded 720p scaling - output should match input video dimensions
        ffmpeg_cmd = [
            ffmpeg, "-y", "-i", tmp_out_raw, "-i", tmp_in_vid,
            "-map", "0:v:0", "-map", "1:a:0?",
            "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", tmp_out_fin
        ]
        
        res = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
        diag["ffmpeg_ret"] = res.returncode

        if os.path.exists(tmp_out_fin) and os.path.getsize(tmp_out_fin) > 100:
            with open(tmp_out_fin, "rb") as f:
                return {"status": "success", "video": base64.b64encode(f.read()).decode(), "version": VERSION, "diag": diag}
        
        return {"status": "error", "message": "FFmpeg output failure", "diag": diag}

    except Exception as e:
        return {"status": "error", "message": str(e), "diag": diag, "traceback": traceback.format_exc(), "version": VERSION}
    finally:
        for p in [tmp_in_img, tmp_in_vid, tmp_out_raw, tmp_out_fin]:
            if os.path.exists(p): os.remove(p)

def handler(job):
    inp = job.get("input", {})
    if inp.get("task") == "generate_video":
        opts = inp.get("options", {})
        return process_video(inp.get("image"), inp.get("video"), opts)
    return {"status": "error", "message": "Invalid task", "version": VERSION}

if __name__ == "__main__":
    runpod.serverless.start({"handler": handler})
