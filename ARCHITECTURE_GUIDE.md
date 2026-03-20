# VideoUzKoc - Yeni Arxitektura Bələdçisi (Railway + RunPod)

Bu sənəd layihənin monolit (Tək serverli, Render) strukturundan, sürətli mikroservislər (Çox serverli, Railway + RunPod) arxitekturasına köçürüldüyü **21 Fevral 2026** tarixindəki dəyişiklikləri izah edir. Gələcəkdə hər hansı təkmilləşdirmə ediləcəyi zaman bu sənəddən istifadə olunmalıdır.

---

## 🏗️ 1. Ümumi Struktur (Nə, Harda işləyir?)

Köhnə "Render" serveri ləğv edildi və bütün yük iki yerə blündü:

1.  **Veb API (Railway-də işləyir):** Saytın, bazanın və faylların idarə mərkəzi. Sürətli, yüngüldür. Cəmi 5-6 mb yer tutur. Dağılmır, sönmür, yatmir (Sleep olmur). Saytınıza girən hər kəs birbaşa bu API ilə əlaqə qurur.
2.  **AI Worker (RunPod-da işləyir):** Böyük qardaş. Bütün 15 QB-lıq ağır proqramlar (Səs klonlama, Üz Dəyişmə, Qrafik Kartları) buradadır. Railway ona ancaq "Bu faylları düzəlt!" əmri verir, o da düzəldib geri qaytarır. Yenə də 24 saat işlək və aktiv (Serverless) xidmətdədir.

---

## 🌿 2. GitHub Branch (Budaq) İstiqamətləri

Bütün işlər hal-hazırda **`runpod-build`** branch-ı (budağı) üzərində aparılmışdır.
Siz həm Railway, həm də RunPod serverlərinizdə Deployment mənbəyi kimi **`runpod-build`** branch-ını seçmiş olmalısınız. (Ana `main` budağı artıq çoxdan köhnəlib).

---

## 📂 3. Hansı Fayllar Kimin Üçündür?

Dəyişikliklər zamanı faylların adları və təyinatları da ayrıldı ki, həm Railway həm də RunPod bir github linkində (qovluğunda) dalaşmadan işləyə bilsinlər.

### 🌐 Veb API (Railway Serveri) üçün Fayllar
Bu faylları **YALNIZ** Railway serveri oxuyur və işlədir:
*   `railway.toml`: Railway üçün giriş biletidir. Nixpacks işlətdiyimizi və kodları qurmağı ona nümayiş etdirir. `Dockerfile` istifadəsini məhv edir.
*   `requirements.txt`: İçi boşaldılmış və sadəcə Veb üçün vacib olan 7-8 paket (fastapi, uvicorn, ffmpeg, firebase) olan fayldır.
*   `app/main.py`: İstəklərin gəldiyi (və çökdüyü anları düzəltdiyimiz) əsas Veb limanı.
*   `app/worker.py` (Bir qismi): `worker.py` hələ də Railway daxilindədir ki, videoları formatlasın. Lakin, tərkibindəki ağır "Səs Klonlama (OpenVoice)" və digər AI funksiyaları ləğv edilərək RunPod ünvanına (`app/services/ai_service.py` vasitəsilə) göndərilib.

### 🧠 Süni İntellekt (RunPod Serveri) üçün Fayllar
Bu faylları **YALNIZ** RunPod serveri oxuyur və quraşdırır:
*   `Dockerfile.runpod`: RunPod-un 15 QB-lıq (PyTorch və CUDA platforması olan) qovluğu. (Köhnə adı sadəcə `Dockerfile` idi, Railway qarışdırmasın deyə adını dəyişdik).
*   `requirements-runpod.txt`: Çox ağır və yüzlərlə paket tələb edən əsl Süni İntellekt paketləri siyahısı (`transformers`, `onnxruntime`, `insightface` və s.). `Dockerfile.runpod` yuxarıdakı deyil, **yalnız daxili olaraq bu faylı** götürüb oxuyur.
*   `handler.py`: RunPod Serverless API-nin mərkəzidir. Buraya yeni `clone_voice` funksiyası əlavə edilib ki, Railway Veb səhifədən yalnız səs fayllarını (Audio 1 və Audio 2) bura RunPod-a göndərə bilsin.
*   Bütün `app/utils/openvoice_src`, `liveportrait_src` və model qovluqları ancaq RunPod serverinin ağır prosessorları tərəfindən işlədilir.

---

## 🔑 4. Environment Variables (Şifrələr və Açar Dəyişənlər)

Gələcəkdə server köçürmək, yoxlamaq üçün bu iki növ şifrədən istifadə olunmalıdır.

**A) Railway (Veb API) üçün vacib olanlar:**
*   `FIREBASE_SERVICE_ACCOUNT_KEY`: Bütün `serviceAccountKey.json` daxili kodunu ehtiva edir.
*   `RUNPOD_API_KEY`: Sizin ödənişli RunPod hesabınızı API ilə birləşdirir.
*   `RUNPOD_ENDPOINT_ID`: Hazırki işləyən RunPod Endpoint-iniz.
*(Bunlar yoxdursa Railway Firebase-ə və Süni intellektə qoşulmadan (lal və kar kimi) işləyəcək.*

**B) React "Frontend-React" (.env) üçün:**
*   `VITE_API_URL=https://videouzkoc-production.up.railway.app`
*(Köhnə Render linki bütövlüklə silindi).*

Bunlar mütləq olaraq bu cür qalmalı və işlədilməlidir.

---

## 🚀 5. Deployment Təcridi (Railway vs RunPod)

Layihəmizdəki eyni GitHub repozitoriyası (və ya Branch) serverlər tərəfindən oxunsa da, onların bir-birinə qarışmamasının və conflict (münaqişə) yaratmamasının xüsusi bir səbəbi var. Bu sistem qəsdən aşağıdakı kimi qurulub:

### A) Railway (Veb API) Necə İşləyir?
Railway-də Docker sistemi **tamamilə ləğv edilib**.
* Kodlar oxunanda Railway ilk növbədə **`railway.toml`** faylını axtarır.
* `railway.toml` içərisində `provider = "nixpacks"` yazılıb. Bu o deməkdir ki, Railway-ə "Dockerfile axtarma! Sən `nixpacks` adlı öz daxili sisteminlə qurulumu et" əmri verilib.
* Nixpacks sistemi yüngüldür, sadəcə `requirements.txt` içindəki veb paketləri və `ffmpeg`-i yükləyib API-ni hazır edir. Yəni Railway **`Dockerfile.runpod`** faylını görsə belə, onu tamamilə iqnor edir.

### B) RunPod (AI Worker) Necə İşləyir?
RunPod paneli daxilində konfiqurasiya edərkən **"Dockerfile Path"** (Dockerfile Yolu) hissəsinə əllə xüsusi bir ad yazılıb: **`Dockerfile.runpod`**
* RunPod, Railway-in etdiyinin tam tərsinə, veb fayllara və ya `railway.toml`-a baxmır. Birbaşa gəlib göstərilən `Dockerfile.runpod` faylını oxuyur.
* O faylın daxilində isə əmr verilib ki, gedib yalnız **`requirements-runpod.txt`** faylını oxusun. 
* Nəticədə RunPod ancaq süni intellekt üçün lazım olan nəhəng 15-20 GB-lıq kitabxanaları (PyTorch, Transformers, CUDA) quraşdırır.
* Həmçinin arxadakı **GitHub Actions** (bot) yalnız kodlar dəyişəndə `.github/workflows/docker-build.yml` vasitəsilə `Dockerfile.runpod` faylını paketləyib RunPod üçün (`agayevali/videouzkoc-ai:latest` adı ilə) Docker Hub-a göndərir.

Bu təcrid olunmuş sistem sayəsində hər iki platforma bir-birindən asılı olmadan, özlərinə aid olan fayllarla qüsursuz və ən yüksək performansla işləyirlər.

---
**Tarix:** 21 Fevral, 2026.
**Məqsəd:** Sonrakı Agent işləri və ya sizin öz istifadəniz üçün Bələdçi sənədidir.
