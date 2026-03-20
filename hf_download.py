from huggingface_hub import hf_hub_download
import os

def download_models():
    repo_id = "KlingTeam/LivePortrait"
    files = {
        "appearance_feature_extractor.pth": "pretrained_weights/base_models/appearance_feature_extractor.pth",
        "motion_extractor.pth": "pretrained_weights/base_models/motion_extractor.pth",
        "spade_generator.pth": "pretrained_weights/base_models/spade_generator.pth",
        "warping_module.pth": "pretrained_weights/base_models/warping_module.pth"
    }
    
    local_dir = "app/models/checkpoints"
    os.makedirs(local_dir, exist_ok=True)
    
    print(f"Modellər {repo_id} reposundan yüklənir...")
    
    for filename, repo_path in files.items():
        print(f"\n{filename} yüklənir...")
        try:
            path = hf_hub_download(
                repo_id=repo_id,
                filename=repo_path,
                local_dir=local_dir,
                local_dir_use_symlinks=False
            )
            size = os.path.getsize(path) / (1024 * 1024)
            print(f"Yükləndi: {path} ({size:.2f} MB)")
            
            # If the file is in a subdirectory, move it to the root of checkpoints
            target_path = os.path.join(local_dir, filename)
            if path != target_path:
                import shutil
                shutil.move(path, target_path)
                print(f"Köçürüldü: {target_path}")
                
        except Exception as e:
            print(f"Xəta ({filename}): {e}")

if __name__ == "__main__":
    download_models()
