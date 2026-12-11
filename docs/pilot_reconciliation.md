# Pilot: tacir ödənişlərinin avtomatik üzləşdirilməsi (merchant payment reconciliation)

**Status:** dizayn. Pilot keçirilməyib və nəticə yoxdur. Göstəricilər daxili məlumat əldə edildikdən sonra `int_v_recon_kpis` görünüşü ilə ölçülür.

## Problem fərziyyəsi
KOB tacirləri POS/onlayn ödənişlərin hesablaşmasını (gözlənilən və köçürülən məbləğ, komissiya, geri qaytarma) əl ilə üzləşdirirlər. Pilot fərziyyəsi belədir: Birbank Biznes kabinetində avtomatik üzləşdirmə hesabatı və istisna növbəsi istisnaların həll vaxtını qısaldar, tacir müraciətlərini azaldar və bununla da churn riskini aşağı salar. Bu, sübut deyil, yoxlanılacaq fərziyyədir.

## Dizayn
- **Populyasiya:** pilotdan əvvəlki 3 ayda ən azı 1 aktiv POS/onlayn terminalı olan KOB tacirləri.
- **Təsadüfi bölgü:** stratified randomization. Strata: ölçü (mikro/kiçik/orta) × fəaliyyət bölməsi (ticarət / nəqliyyat / digər) × iqtisadi region (Bakı / digər) × aylıq tranzaksiya kvartili. Hər stratda 50/50 treatment və comparison qrupu yaradılır; bölgü `int_pilot_assignment` cədvəlinə yazılır.
- **Ölçülən müqayisə qrupu:** comparison qrupu mövcud prosesi saxlayır. Hər iki qrup eyni KPI-larla, eyni dövrdə ölçülür.
- **Dövrlər:** 8 həftə baseline, sonra 12 həftə pilot. Təsir difference-in-differences ilə qiymətləndirilir (treatment Δ − comparison Δ), tacir səviyyəsində klasterləşdirilmiş standart xəta ilə.
- **Həcm:** tələb olunan nümunə baseline variasiyasından hesablanır (80% güc, α = 0,05). Hədəf effektin aşkar olunması mümkün deyilsə, pilot genişləndirilir və ya effekt hədəfi yenidən təsdiqlənir.

## Qəbul meyarları (baseline-dan sonra təsdiqlənəcək ilkin hədəflər)

| # | KPI | Meyar |
|---|---|---|
| 1 | Avtomatik uyğunlaşma payı (treatment) | ≥ 95% hesablaşma sətri əl müdaxiləsi olmadan |
| 2 | İstisnaların həll vaxtı | comparison qrupuna nisbətən DiD üzrə ≥ 30% qısa, statistik əhəmiyyətli |
| 3 | Tacir müraciətləri (üzləşdirmə mövzusu) | comparison-dan pis deyil (non-inferiority, marja +5%) |
| 4 | 90 günlük churn | comparison-dan pis deyil (marja +1 faiz bəndi) |
| 5 | Məlumat keyfiyyəti | GL ilə TPV fərqi ≤ ±0,5%; FK bütövlüyü 100% |

**Qərar qaydası:** 1–5 ödənilərsə miqyaslandırma; 1–2 ödənilib 3–4 pisləşərsə, dizayn düzəlişi və təkrar test; 1 və ya 2 ödənilməzsə, dayandırma.

## Risklər
Spillover (eyni sahibkarın iki filialı fərqli qruplarda), mövsümilik (baseline/pilot fərqli aylar; DiD bunu qismən nəzarətdə saxlayır), novelty effekti (son 4 həftə ayrıca hesabatlanır).

## Biznes tələbləri (BRD)

| ID | İlkin tələb | Qəbul sübutu |
| --- | --- | --- |
| BR-01 | Tacirin ödəniş, hesablaşma və komissiya məlumatı arasında fərqləri görünən etmək. | Uyğunlaşma, vaxt və tacir müraciətləri müqayisə qrupu ilə ölçülür. |
| BR-02 | Maliyyə və məlumat keyfiyyətini qorumaq. | TPV–baş kitab uzlaşması və xarici açar yoxlaması yuxarıdakı hədlərə cavab verir. |
| BR-03 | Məhsul qərarını səlahiyyətli ölçmələrə bağlamaq. | Pilot nəticələri, risklər və maliyyə modelinin faktiki girişləri qərar sənədində göstərilir. |

Maraqlı tərəflərlə təsdiq gözlənilir. Məlumat sahibi və səlahiyyətlər pilotdan əvvəl müəyyənləşdirilməlidir.

## Cari və hədəf proses

**AS-IS, yoxlanacaq fərziyyə.** Tacir əməliyyat və hesablaşma qeydlərini çıxarır → komissiya və geri qaytarmaları əl ilə yoxlayır → fərqi dəstəyə yönəldir. Müsahibə və proses müşahidəsi ilə faktiki addımlar, mənbələr və gözləmə müddətləri dəqiqləşdirilməlidir.

**TO-BE, təklif.** Əməliyyat və hesablaşma qeydləri alınır → müəyyənləşdirilmiş qaydalarla uyğunlaşdırılır → uyğunlaşan sətirlər hesabatda, qeyri-müəyyən sətirlər istisna növbəsində göstərilir → operator həlli və səbəbi qeyd edir → pilot KPI-ları hesablanır.

## Məhsul tələbləri (PRD), istifadəçi hekayələri və qəbul meyarları

| ID | İstifadəçi hekayəsi | Yoxlanıla bilən qəbul meyarı |
| --- | --- | --- |
| PR-01 | Tacir kimi gözlənilən və köçürülmüş məbləği bir yerdə görmək istəyirəm. | İcazəli tacirin dövr üzrə hesabatında məbləğ, valyuta, komissiya və status görünür. Digər tacirin qeydləri görünmür. |
| PR-02 | Operator kimi mübahisəli sətirləri araşdırmaq istəyirəm. | Uyğunluq tapılmayanda və ya bir neçə namizəd olanda sətir növbəyə düşür. Eyni məlumatın təkrar emalı dublikat yaratmır. Həll edildikdə qərar, vaxt və səbəb saxlanılır. |
| PR-03 | Analitik kimi pilotun təsirini ölçmək istəyirəm. | Hər iki qrup, baza və pilot dövrləri üzrə eyni KPI tərifi tətbiq olunur. Nümunə kifayət etmədikdə nəticə açıq işarələnir. |

İlk versiyanın əhatəsi hesabat, uyğunlaşdırma və istisna növbəsidir. Tarif dəyişiklikləri və avtomatik pul köçürmələri pilotun əhatəsindən kənardır.
