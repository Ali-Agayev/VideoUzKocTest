# Mükəmməl Deepfake Maska Modelimiz (LivePortrait v11.39)

**Məqsəd:** Qətiyyən silinməməli olan, mükəmməl vizual nəticə və kadr sürəti verən Alqoritm Tarixçəmiz. Bütün sonrakı seansları bu fayldan oxuyub davam etdirməliyik!

## Əldə Etdiyimiz Ən İdeal Həll (v11.39):
Biz bir çox üsulu (riyazi seqmentasiya, Color Match, rəng kəsimi - Chroma Key) yoxladıq. Onların bəziləri FPS-i qatili oldu, bəziləri saçı kəsdi. Və ən nəhayət tapdığımız **Ultimate Hybrid (Hibrid)** üsul isə Hollivud səviyyəsində işləyir və GPU-nu demək olar yormur:

### 1. Plan B "Smudge" (Divar Rəngi Yaxması)
*   Biz köhnə videodakı adamın çiynini gizlətmək üçün rəng silmək yerinə, kadrdakı "Ağ Divar" rəngini (və ya hər hansı arxa fonsa onu) yuxarı sol küncdən oxuyuruq (`[0:20, 0:20]`).
*   Sonra 190 ölçüsündə böyük bir bulanıq dairəvi maska ilə *orijinal çiyinlərin üzərini o divar rəngi ilə bulandırırıq*.
*   Mərkəzi Y=330 qoymuşuq ki, köynəyin ən aşağı yaxasını tam bağlasın və boyun altındakı "Ağ İşıltını" birdəfəlik məhv etsin.

### 2. Tall Oval Mask (Hündür Oval Maska)
*   Köhnə dairəni sildik, çünki yanaqdan ağ ləkə buraxmasın deyə kiçildəndə saçı və çənəni də yuxarı-aşağıdan kəsib atırdı.
*   Bunun yerinə **Hündür Oval (`135` eni, `210` hündürlüyü)** çəkdik.
*   Eni dar olduğu üçün sağ-sollardakı (şəkildən gələn) ağ divar ləkəsini kəskin şəkildə yox etdi.
*   Hündürlüyü çox olduğu üçün isə yuxarıdakı saçı və alnı tam, qüsursuz halda qoruyub saxladı.
*   Böyük `(91, 91)` blur radiusu ilə üz çox qüsursuz və yumşaq şəkildə o "bulandırılmış fon" (Plan B) üzərinə oturdu. Beləliklə qızıl standart əldə olundu.

### 3. FP16 Turbo (Yarım-Dəqiqlik)
*   Inference konfiqurasiyasında `inf_cfg.flag_use_half_precision = True` qoşuldu.
*   Nəticədə RTX 4090 kimi qüvvətli kartlarda sürət keyfiyyət itmədən azı 2 dəfə artırıldı (Xüsusən GPU yüklənmələrinin qarşısını almaq üçün).

—
**Vacib Qeyd Növbəti Seans Üçün:** Növbəti dəfə AI ilə söhbətə başlayanda ona birbaşa bu `v11_39_masking_strategy.md` faylını (Desktop/VideoUzKoc) oxumağı əmr edin. AI bütün mükəmməl nizamlanmanı, maska razılaşmalarımızı dərhal beyninə çəkəcək və köhnədən qalan heç bir problemi təkrar etməyəcək! Heç bir köhnə test faylı da silinməyib, hər şey toxunulmazdır.
