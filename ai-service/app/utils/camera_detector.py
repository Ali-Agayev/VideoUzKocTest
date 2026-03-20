# camera_detector.py - Dynamic Camera Angle Change Detection
# Detects significant camera angle/scale changes for adaptive source re-extraction

import numpy as np
import math

def detect_camera_changes(keypoint_info_list, threshold_angle=15.0, threshold_scale=0.3, min_frame_gap=10):
    """
    Detects frames where camera angle or scale changes significantly.
    
    This function analyzes pose information (pitch, yaw, roll, scale) across frames
    to identify when the camera angle changes enough to warrant re-extracting
    source features for better face adaptation.
    
    Args:
        keypoint_info_list: List of dicts containing 'pitch', 'yaw', 'roll', 'scale' tensors
        threshold_angle: Degrees change to trigger re-adaptation (default 15°)
        threshold_scale: Scale ratio change to trigger re-adaptation (default 0.3 = 30%)
        min_frame_gap: Minimum frames between adaptations to avoid flickering (default 10)
    
    Returns:
        List of frame indices where camera changed significantly
        
    Example:
        >>> x_d_info_lst = [wrapper.get_kp_info(frame) for frame in frames]
        >>> change_indices = detect_camera_changes(x_d_info_lst)
        >>> print(f"Camera changes at frames: {change_indices}")
        Camera changes at frames: [0, 45, 102, 187]
    """
    if not keypoint_info_list or len(keypoint_info_list) < 2:
        return [0]  # Always adapt at first frame
    
    camera_change_indices = [0]  # Always start with frame 0 as reference
    last_change_idx = 0
    
    # Extract reference values from first frame
    ref_info = keypoint_info_list[0]
    ref_pitch = ref_info['pitch'].item() if hasattr(ref_info['pitch'], 'item') else ref_info['pitch']
    ref_yaw = ref_info['yaw'].item() if hasattr(ref_info['yaw'], 'item') else ref_info['yaw']
    ref_roll = ref_info['roll'].item() if hasattr(ref_info['roll'], 'item') else ref_info['roll']
    ref_scale = ref_info['scale'].item() if hasattr(ref_info['scale'], 'item') else ref_info['scale']
    
    for i in range(1, len(keypoint_info_list)):
        # Skip if too close to last change (avoid flickering)
        if i - last_change_idx < min_frame_gap:
            continue
            
        curr_info = keypoint_info_list[i]
        curr_pitch = curr_info['pitch'].item() if hasattr(curr_info['pitch'], 'item') else curr_info['pitch']
        curr_yaw = curr_info['yaw'].item() if hasattr(curr_info['yaw'], 'item') else curr_info['yaw']
        curr_roll = curr_info['roll'].item() if hasattr(curr_info['roll'], 'item') else curr_info['roll']
        curr_scale = curr_info['scale'].item() if hasattr(curr_info['scale'], 'item') else curr_info['scale']
        
        # Calculate angle differences (in radians, convert to degrees)
        pitch_delta = abs(math.degrees(curr_pitch - ref_pitch))
        yaw_delta = abs(math.degrees(curr_yaw - ref_yaw))
        roll_delta = abs(math.degrees(curr_roll - ref_roll))
        
        # Calculate scale ratio change
        scale_ratio = curr_scale / ref_scale if ref_scale > 0 else 1.0
        scale_change = abs(1.0 - scale_ratio)
        
        # Check if any threshold exceeded
        angle_changed = (pitch_delta > threshold_angle or 
                        yaw_delta > threshold_angle or 
                        roll_delta > threshold_angle)
        scale_changed = scale_change > threshold_scale
        
        if angle_changed or scale_changed:
            camera_change_indices.append(i)
            last_change_idx = i
            
            # Update reference to current frame
            ref_pitch = curr_pitch
            ref_yaw = curr_yaw
            ref_roll = curr_roll
            ref_scale = curr_scale
            
            # Debug info
            if angle_changed:
                print(f"[CAMERA] Frame {i}: Angle change detected "
                      f"(pitch={pitch_delta:.1f}°, yaw={yaw_delta:.1f}°, roll={roll_delta:.1f}°)")
            if scale_changed:
                print(f"[CAMERA] Frame {i}: Scale change detected "
                      f"(ratio={scale_ratio:.2f}, change={scale_change*100:.1f}%)")
    
    return camera_change_indices


def get_adaptive_reference_idx(frame_count, safe_offset=2):
    """
    Returns a safe reference frame index, avoiding the first frame which may be blurry.
    
    Args:
        frame_count: Total number of frames
        safe_offset: Number of frames to skip from start (default 2)
    
    Returns:
        Safe reference frame index
    """
    if frame_count >= 5:
        return safe_offset  # Skip first 2 frames
    elif frame_count > 1:
        return 1  # Skip first frame only
    else:
        return 0  # Use first frame if no choice
