# SME Banking Intelligence

Azərbaycanda kiçik və orta sahibkarlıq (KOB), ödənişlər və tacir əməliyyatları üzrə müstəqil analitik araşdırma. Layihənin Kapital Bank və Birbank ilə rəsmi əlaqəsi və onların təsdiqi yoxdur.

## Biznes sualı

Tacirlərin POS və onlayn ödənişlərini avtomatik üzləşdirmək əməliyyat yükünü azalda bilərmi? Açıq məlumatlar bazarın miqyasını və ödəniş davranışını izah edir. Məhsulun iqtisadi səmərəliliyini və təsirini ölçmək üçün səlahiyyətli daxili məlumat və müqayisə qrupu olan pilot təklif olunur.

## Əsas nəticələr

| Nəticə | Əhatə və mənbə |
| --- | --- |
| 2024-də 424 437 aktiv mikro, kiçik və orta subyekt; 2023-ə nisbətən +5,8%. Mikro subyektlərin payı 96,8%, kiçiklərin artımı 13,1%, ortaların artımı 11,2%. | ARDSK, 002.xls, Sheet1 B5:G8. |
| 2026 yanvar–oktyabrda ölkədaxili nağdsız POS həcmi 11,70 mlrd AZN (+12,2%), əməliyyat sayı +49,4%. Oktyabrda emitent üzrə orta çek 11,15 AZN. | AMB 4.5, P və Q sütunları; rezident emitentlər. Bankın ekvayrinq dövriyyəsi naməlumdur. |
| 2025-də kart xidmətləri Kapital Bank Qrupunun haqq və komissiya gəlirinin 59,7%-ni təşkil edib. | Konsolidə IFRS 2025, PDF s. 8 və 53; KOB məhsulu üzrə ayrıca nəticə açıqlanmır. |
| ABB Mobil POS Android cihazları dəstəkləyir. Korporativ fiziki POS tarif cədvəlində «Digər» kateqoriyası üzrə 1,65% göstərilir. | Rəsmi səhifələr 11.12.2026 tarixində mətn üzrə yoxlanılıb. Tarifin əhatəsi və keçidlər [mənbə reyestrində](docs/source_manifest.md). |

## Materiallar

[Buraxılış ZIP-i](sme_banking_intelligence_release.zip) və [oflayn panel](dashboard.html).

- [İnteraktiv panelin HTML faylı](dashboard/index.html) və [önizləmə](dashboard/assets/page_p1.png). HTML faylını endirib brauzerdə açmaq mümkündür.
- [Analitik hesabat](reports/SME_Banking_Intelligence_Analitik_Hesabat_AZ.pdf), [rəhbərlik təqdimatı](reports/SME_Banking_Intelligence_Management_Presentation_AZ.pptx) və [qərar memorandumu](reports/Qerar_Memorandumu_AZ.pdf).
- [36 aylıq Excel modeli](model/SME_Merchant_Feasibility_36M_AZN.xlsx), [pilotun ilkin tələbləri](docs/pilot_reconciliation.md) və [daxili məlumat sorğusu](docs/internal_data_request.md).
- [Mənbə reyestri](docs/source_manifest.csv), [emal edilmiş CSV-lər](data/normalized/), [ERD](docs/erd.md), [göstəricilərin tərifləri](docs/metric_definitions.md) və [audit](docs/audit.md).
- [Python emalı](etl/), [SQL sxemi və yoxlamalar](sql/), [SQLite](db/sme_banking.sqlite) və [Power BI müəlliflik materialları](powerbi/). Power BI qovluğunda M, DAX, mövzu, əlaqələr və səhifə spesifikasiyaları var. PBIX və Power BI mühərrikində icra təsdiqi yoxdur.

## Metodologiya və təkrarlama

Rəsmi mənbələr → Python ETL → 7 ölçü və 6 fakt cədvəli → SQLite görünüşləri və yoxlamalar → HTML paneli və analitik hesabat. Excel modeli pilot iqtisadiyyatını ayrıca hesablayır. Fakt sətirlərində mənbə identifikatoru və xana, səhifə və ya sübut sahəsi saxlanılır. Biznes seqmentləri və coğrafi cəmlər iyerarxiya səviyyəsinə görə ayrılır. AMB axın göstəriciləri eyni aylar üzrə cəmlənir, qalıqlar son tarix üzrə müqayisə olunur.

```bash
python3 -m pip install -r requirements.txt
python3 sql/build_db.py
python3 dashboard/export_data.py
python3 dashboard/build_dashboard.py
python3 -m pytest etl/tests -q
```

Bu addımlar paketdəki CSV-lərdən başlayır. Orijinal mənbələrdən təkrar emal üçün `python3 -I etl/etl.py --fetch --raw ./_raw_local` və ya `bash run_all.sh RAW_DIR` istifadə oluna bilər. Tam icra üçün asılılıqlar `requirements.txt` və `run_all.sh` fayllarında göstərilir. Orijinal naşir faylları ayrıca endirilir. Dərc olunan CSV-lər normallaşdırılmış aqreqatlar və mənbə qeydləridir. Naşirlərin materiallarına aid hüquqlar mənbələrdə qüvvədə qalır.

## Məhdudiyyətlər və tövsiyə

ARDSK seriyası 2024-də, AMB seriyası 2026-cı ilin oktyabrında bitir. AMB 4.6 üzrə vahid başlığı və 2025-ci ilin sentyabrından elektron ticarət say seriyasındakı qırılma auditdə izah olunur. Tariflər müşahidə tarixini əks etdirir və paketlərin ödəniş bazaları fərqlidir. Tacir sayı, Birbank Biznes üzrə TPV, gəlir və marja naməlumdur. Excel-də baza girişləri boşdur. Bənövşəyi ssenari hipotetikdir və 36 aylıq geriödəmə həddinə çatmır.

İlk addım daxili məlumatın toplanması və mövcud üzləşdirmə prosesinin müşahidəsidir. Sonra 8 həftə baza ölçümü və 12 həftə müqayisəli pilot təklif olunur. Miqyaslandırma qərarı pilotun qəbul meyarlarından və faktiki girişlərlə hesablanan maliyyə modelindən asılıdır.
