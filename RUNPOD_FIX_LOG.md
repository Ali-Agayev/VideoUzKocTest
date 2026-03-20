# RunPod Module & Path Fix Log

## 🚨 SON VACİB DÜZƏLİŞ: Çox Üzlü Kadrlarda İstənilən Üzü Seçmək (v11.12.6)
*   **Problem 1:** Əgər şəkildə və ya videoda birdən çox adam (üz) varsa, sistem ən böyük üzü avtomatik seçirdi, bəzən bizə arxadakı adam lazım olurdu.
*   **Həlli 1:** `cropper.py` və `handler.py` daxilinə xüsusi Face Index (Üz indeksi) seçmək arqumenti əlavə etdim. Artıq API-yə göndərdiyiniz sorğunun `options` daxilinə `source_face_index` (sizin şəkildəki üz sırası, 0,1,2...) və ya `driving_face_index` (videodakı adamın sırası, 0,1,2...) göndərərək **dəqiq hədəf üzü** barmaqla göstərirmiş kimi işarələyə bilərsiniz!
*   **Problem 2:** Uzun (məs. 10 dəqiqəlik) videoların render olunması.
*   **Həlli 2 / 3D Mapping İzahı:** Sistem uzun videoları RAM dolmadan 10 dəqiqəyə (quruluşa) qədər deşifrələmək üçün hazırdır. Amma siz bunu RunPod Dashboard-da "Endpoint Timeout" hissəsini 600-ə (10 dəq) qaldıraraq təsdiqləməlisiniz, kodda limit yoxdur. 3D məsələsinə gəldikdə isə, LivePortrait hazırda sənayedəki mövcud **ən ideal Süni 3D Neural Mapping** (Neural Morphing) alqoritmidir. Həqiqi "Unreal Engine MetaHuman 3D" effekti bizim 1 saniyədə gördüyümüz işi hər kadr üçün 1 dəqiqəyə render edir. Bizim bu son "Smart Stretch" yeniliyimiz (v11.12.5) elə birbaşa 3D kəllə quruluşunu izləmək məqsədi daşıyır.

*   **Problem:** Göz, dodaq hərəkətləri çox sabit qalırdı, baş çox əyiləndə və ya önərlə çevriləndə uyğunsuzluq olurdu.
*   **Həlli 1:** Göz və ağızın "vivid_multiplier" (Canlılıq dərəcəsi) arqumentini 1.0-dan 1.5-ə qadıraraq ikiqat sürətləndirdim.
*   **Həlli 2 (Smart Face Morphing):** "smart_stretch_ratio" alqoritmini %60-a qədər artırdım. İndi videodakı adam başını sağa-sola tam çəkəndə yeni üz strukturunun sümükləri əyilmiş başın formasına tam yapışacaq şəkildə dartılır. Beləliklə yana dönmə və başı əymə vaxtı çox güclü simmetriya qorunacaq.
*   **Problem 1:** Üz şəkilli bədənə qoyulanda boyun və üz arasında rəng (skin tone) fərqləri qalırdı.
*   **Həlli 1:** `handler.py` daxilində "Skin Tone Matching" alqoritmi əlavə edildi. Yeni üzün rəngo avtomatik olaraq videodakı adamın bədən (boyun) rənginə hesablanıb tənzimlənir.
*   **Problem 2:** Kadr kəskin dəyişəndə və ya üz çox kiçiləndə sistem adamı tapmır və izləməni (tracking) itirirdi.
*   **Həlli 2:** `detect_scenes` arqumentindəki "həssaslıq" həddini (threshold=18.0) aşağı saldım. Beləliklə, üz ən kiçik olduğu və ya kadr dəyişən anlarda belə sistem səhnəni kəsib yenidən (sıfırdan) adamı "tutur" (force tracking).
*   **Həlli:** `handler.py`-da xüsusi riyazi "Dome" (Qübbə) alqoritmi yazdım. 106 ədəd mövcud yüz nöqtəsinə (landmark) əlavə olaraq başın üst hissəsinə 25 yeni riyazi nöqtə hesablayıb əlavə etdim (cəmi 131 nöqtə). Nəticədə 131 nöqtəli xüsusi convex hull maskası yarandı. Bu maska **yalnız üzü və saçı** əhatə edir, küncləri (arxa planı) isə 100% kəsib atır.

This document records the critical fixes applied to resolve `ModuleNotFoundError`, `FileNotFoundError`, and `KeyError` issues within the RunPod Docker environment for the VideoUzKoc project.

## 1. Docker Structure Standardization
*   **Problem:** The Dockerfile was copying the `app` directory as `/app/src`, but the Python code used `from app.utils...`.
*   **Fix:** Changed `COPY app /app/src` to `COPY app ./app` in the `Dockerfile`. This ensures the directory structure matches the internal Python package calls.

## 2. Explicit Path Injection (v11.10.6)
*   **Problem:** Python could not consistently find the `src` module inside the nested `liveportrait_src` folder.
*   **Fix:** Refactored `handler.py` to explicitly add the root `/app` and the LivePortrait source path `/app/app/utils/liveportrait_src` to `sys.path` at startup.

## 3. Firebase Authentication via Environment Variables (v11.10.7)
*   **Problem:** `serviceAccountKey.json` is gitignored for security, causing the Docker build to fail when trying to COPY it.
*   **Fix:** 
    *   Removed the COPY command from the `Dockerfile`.
    *   Updated `init_firebase()` in `handler.py` to check for a `FIREBASE_SERVICE_ACCOUNT_KEY` environment variable (JSON string) before falling back to a local file.

## 4. Model Path Symlinks (v11.10.9)
*   **Problem:** The LivePortrait library has hardcoded relative paths (`../../pretrained_weights/`) for model weights, leading to `FileNotFoundError`.
*   **Fix:** Added a `RUN` command in the `Dockerfile` to create a `pretrained_weights` directory and symlink it to our real models directory:
    ```bash
    ln -s /app/app/models/checkpoints/liveportrait /app/app/utils/liveportrait_src/pretrained_weights/liveportrait
    ```

## 5. Cropper `M_c2o_lst` KeyError Fix (v11.10.10)
*   **Problem:** `KeyError: 'M_c2o_lst'` occurred because the `crop_driving_video` function in `cropper.py` was not returning the transformation matrices.
*   **Fix:** Modified `app/utils/liveportrait_src/src/utils/cropper.py` to include `M_c2o_lst` in the return dictionary of the `crop_driving_video` method.

## 6. RunPod Progress & Library Pinning (v11.10.11)
*   **Problem:** `AttributeError: module 'runpod.serverless' has no attribute 'progress'`.
*   **Fix:** 
    *   Pinned `runpod==1.6.2` in `requirements.txt`.
    *   Wrapped the progress call in `hasattr(runpod.serverless, "progress")` checks for extra safety.

## 7. Universal Startup Script (v11.10.12)
*   **Problem:** Need to support both Render (Web API) and RunPod (Serverless) using the same image.
*   **Fix:** Created `start.sh` which checks for `DEPLOY_MODE=web` to run `uvicorn` or defaults to running the RunPod `handler.py`.

---
*Last Updated: 2026-02-19*
## 8. Identity & FPS Correctness (v11.11.2)
*   **Problem:** 
    *   The system was using the first frame of the driving video as the identity reference instead of the provided source image.
    *   The output video was forced to 25 FPS, causing speed issues if the original video differed.
    *   Video dimensions were not being strictly preserved.
*   **Fix:**
    *   Explicitly loaded and cropped `tmp_in_img` at the start of `process_video` to set the `f_s` (identity feature) and `x_s` (source keypoints).
    *   Implemented `get_fps(tmp_in_vid)` to detect original frame rate and pass it to the video writer.
    *   Cleaned up redundant dynamic import logic (`find_and_import`) to improve startup speed and stability.

## 9. Modular Import KeyError Fix (v11.11.3)
*   **Problem:** `KeyError: 'load_image_rgb'`. In the previous cleanup, the function was imported but not added to the returned dictionary.
*   **Fix:** Added `"load_image_rgb": load_image_rgb` to the `get_modular_imports` return dictionary in `handler.py`.
