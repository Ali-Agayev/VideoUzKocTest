import os
import requests
import sys

def download_file(url, path):
    print(f"Yüklənir: {os.path.basename(path)}...")
    try:
        response = requests.get(url, stream=True, allow_redirects=True)
        response.raise_for_status()
        
        # Faylın həqiqi ölçüsünü yoxlayırıq (LFS Pointer olmasın)
        total_size = int(response.headers.get('content-length', 0))
        if total_size < 1000:
            print(f"Xəta: Fayl ölçüsü çox kiçik ({total_size} bytes). URL səhv ola bilər.")
            return False

        with open(path, 'wb') as f:
            downloaded = 0
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    done = int(50 * downloaded / total_size)
                    sys.stdout.write(f"\r[{'=' * done}{' ' * (50-done)}] {downloaded/(1024*1024):.2f}MB / {total_size/(1024*1024):.2f}MB")
                    sys.stdout.flush()
        print(f"\nUğurla yükləndi: {os.path.basename(path)}")
        return True
    except Exception as e:
        print(f"\nXəta: {e}")
        return False

def main():
    # LivePortrait üçün ən etibarlı mənbə (HuggingFace Resolve)
    base_url = "https://huggingface.co/KwaiVGI/LivePortrait/resolve/main"
    # Bəzi repolarda bu qovluq fərqli ola bilər
    models = {
        "appearance_feature_extractor.pth": f"{base_url}/appearance_feature_extractor.pth",
        "motion_extractor.pth": f"{base_url}/motion_extractor.pth",
        "warping_module.pth": f"{base_url}/warping_module.pth",
        "spade_generator.pth": f"{base_url}/spade_generator.pth",
        "stitching_retargeting_module.pth": f"{base_url}/stitching_retargeting_module.pth"
    }

    checkpoint_dir = "app/models/checkpoints"
    os.makedirs(checkpoint_dir, exist_ok=True)

    for name, url in models.items():
        path = os.path.join(checkpoint_dir, name)
        if not download_file(url, path):
            # Alternativ yolu yoxla
            alt_url = f"{base_url}/pretrained_weights/liveportrait/base_models/{name}"
            if name == "stitching_retargeting_module.pth":
                alt_url = f"{base_url}/pretrained_weights/liveportrait/retargeting_models/stitching_retargeting_module.pth"
            
            print(f"Alternativ link cəhd edilir: {name}")
            download_file(alt_url, path)

if __name__ == "__main__":
    main()
