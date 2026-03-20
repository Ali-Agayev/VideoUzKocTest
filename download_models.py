import os
import urllib.request

def download_file(url, filename):
    print(f"Yüklənir: {filename}...")
    try:
        urllib.request.urlretrieve(url, filename)
        print(f"Tamamlandı: {filename}")
    except Exception as e:
        print(f"Xəta baş verdi ({filename}): {e}")

def main():
    checkpoint_dir = "app/models/checkpoints"
    os.makedirs(checkpoint_dir, exist_ok=True)

    # Nümunə: LivePortrait üçün lazım olan əsas modellər (HuggingFace və ya GitHub mənbəli)
    # Qeyd: Bu real fayllardır və hər biri 100-500MB arası ola bilər.
    models = {
        "appearance_feature_extractor.pth": "https://huggingface.co/KwaiVGI/LivePortrait/resolve/main/appearance_feature_extractor.pth",
        "motion_extractor.pth": "https://huggingface.co/KwaiVGI/LivePortrait/resolve/main/motion_extractor.pth",
        "warping_module.pth": "https://huggingface.co/KwaiVGI/LivePortrait/resolve/main/warping_module.pth",
        "spade_generator.pth": "https://huggingface.co/KwaiVGI/LivePortrait/resolve/main/spade_generator.pth"
    }

    print("AI modelləri (Weights) yükləmə prosesi başlayır...")
    for name, url in models.items():
        path = os.path.join(checkpoint_dir, name)
        if not os.path.exists(path):
            download_file(url, path)
        else:
            print(f"Fayl artıq mövcuddur: {name}")

    print("\nBütün modellər hazırdır! İndi sistemi yenidən başlatmağınız kifayətdir.")

if __name__ == "__main__":
    main()
    
