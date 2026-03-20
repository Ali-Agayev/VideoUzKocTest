from huggingface_hub import hf_hub_download
import os
import shutil

def download_models():
    repo_id = "KlingTeam/LivePortrait"
    
    # Define mapping of repo path to local path
    # According to LivePortrait structure:
    # pretrained_weights/
    # ├── insightface/models/buffalo_l/
    # ├── liveportrait/base_models/
    # ├── liveportrait/retargeting_models/
    # └── liveportrait/landmark.onnx
    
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
    
    local_base = "app/models/checkpoints"
    os.makedirs(local_base, exist_ok=True)
    
    print(f"Modellər {repo_id} reposundan yüklənir...")
    
    for repo_path, local_rel_path in files.items():
        print(f"\n{repo_path} yüklənir...")
        try:
            # Download to a temporary location or use the local_dir
            # Note: local_dir will create the same structure as in repo
            # We want it exactly like the repo structure but inside app/models/checkpoints
            path = hf_hub_download(
                repo_id=repo_id,
                filename=repo_path,
                local_dir=local_base,
                local_dir_use_symlinks=False
            )
            print(f"Uğurla yükləndi: {path}")
        except Exception as e:
            print(f"Xəta ({repo_path}): {e}")

if __name__ == "__main__":
    download_models()
