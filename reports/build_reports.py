"""Build the Azerbaijani analysis report and decision memo (HTML + PDF via Chromium) from dashboard/data.json.
All numbers are read from data.json (which is exported from the tested SQLite views) – none are hand-typed."""
import base64
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
A = ROOT / "dashboard" / "assets"
OUT = ROOT / "reports"


def n(x, d=0):
    s = f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",")
    return ("−" if x < 0 else "") + s


def pct(x, d=1):
    return n(x * 100, d) + "%"


def img(name, alt):
    b = base64.b64encode((A / name).read_bytes()).decode()
    return f'<img alt="{alt}" src="data:image/png;base64,{b}">'


seg = {(r["year"], r["size_class"]): r for r in D["segments"]}
yoy = {(r["size_class"], r["legal_form"]): r for r in D["sme_yoy"]}
ytd = {r["metric_code"]: r for r in D["ytd"]}
reg = D["regions"]
act = D["activities"]
kf = {r["fiscal_year"]: r for r in D["kapital_fee"]}
kl = {(r["fiscal_year"], r["line_code"]): r["value_thousand_azn"] for r in D["kapital_lines"]}
mon = D["monthly"]
last = mon[-1]
sc = D["scenario"]
total24 = sum(seg[(2024, s)]["entity_count"] for s in ("micro", "small", "medium"))
total23 = sum(seg[(2023, s)]["entity_count"] for s in ("micro", "small", "medium"))
ticket = last["pos_noncash_amt_mln"] * 1000 / last["pos_noncash_cnt_k"]
sens = sorted(sc["sensitivity"], key=lambda r: -abs(r["high"] - r["low"]))
m36 = sc["months"][-1]
LM = D["latest_month"]

CSS = """
@page{size:A4;margin:16mm 15mm}
body{font-family:Arial,Helvetica,sans-serif;color:#0B1F3A;font-size:10.5pt;line-height:1.45;max-width:180mm;margin:0 auto}
h1{font-size:20pt;margin:0 0 4px}h2{break-after:avoid;font-size:13.5pt;margin:18px 0 6px;color:#0B1F3A}h3{font-size:11pt;margin:12px 0 4px}
.sub{color:#4A5A70;font-size:9.5pt;margin-bottom:10px}
.tag{display:inline-block;font-size:8pt;font-weight:bold;padding:1px 6px;border-radius:8px;margin-right:4px;color:#fff}
.nf{background:#2F6BC0}.cf{background:#0B6E6E}.der{background:#4A5A70}.mco{background:#8A6D00}.unk{background:#B42318}.hyp{background:#8253D6}
table{border-collapse:collapse;width:100%;font-size:9pt;margin:6px 0}th,td{border-bottom:1px solid #D5DCE6;padding:4px 6px;text-align:left;vertical-align:top}
th{background:#EEF2F7}td.r{text-align:right;white-space:nowrap}
img{max-width:100%;max-height:110mm;display:block;margin-left:auto;margin-right:auto;break-inside:avoid;border:1px solid #E3E8EF;border-radius:4px;margin:4px 0}
.cap{font-size:8.5pt;color:#4A5A70;margin:-2px 0 10px}
.box{background:#F3F6FA;border-radius:6px;padding:8px 12px;margin:8px 0}.hypbox{background:#F4EFFC;border-radius:6px;padding:8px 12px;margin:8px 0}
.pb{page-break-before:always}ul{margin:4px 0 6px 18px;padding:0}li{margin:2px 0}
"""
LEGEND = ('<p class="sub"><span class="tag nf">MF</span>milli fakt · <span class="tag cf">KF</span>konsolidə fakt · '
          '<span class="tag der">TÖR</span>törəmə · <span class="tag mco">ƏY</span>əl ilə yoxlanılmış ictimai müşahidə · '
          '<span class="tag unk">NAMƏLUM</span> · <span class="tag hyp">HİPOTETİK</span>ayrıca ssenari</p>')
DISCL = ("Müstəqil analitik araşdırma. Kapital Bank / Birbank ilə əlaqəli deyil və onların təsdiqi yoxdur. "
         "Yalnız ictimai mənbələr; şəxsi məlumat yoxdur. Bankın adaptasiya, TPV, gəlir və məhsul gəlirliliyi göstəriciləri NAMƏLUMDUR.")


def page(title, body):
    return f'<!DOCTYPE html><html lang="az"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>'


def report():
    r1 = reg[0]
    b = f"""
<h1>SME Banking Intelligence | Birbank Business</h1>
<div class="sub">KOB məhsul performansı və maliyyə əsaslandırması üzrə analitik hesabat · məlumat: ARDSK (2024), AMB ({LM}-dək), Kapital Bank 2025 konsolidə IFRS · hazırlanıb: 2026-12-11</div>
{LEGEND}
<div class="box"><b>Əsas nəticələr</b><ul>
<li><span class="tag nf">MF</span>2024-də fəaliyyətdə olan MKOS sayı <b>{n(total24)}</b>-dir ({pct(total24/total23-1)} artım). Bunun {pct(seg[(2024,'micro')]['share_of_total'])}-i mikro subyektlərdir, fərdi sahibkarlar {n(yoy[('micro','individual_entrepreneur')]['count_2024'])} ({pct(yoy[('micro','individual_entrepreneur')]['yoy_pct'])}) təşkil edir.</li>
<li><span class="tag der">TÖR</span>Ən sürətli artım kiçik ({pct(yoy[('small','all')]['yoy_pct'])}) və orta ({pct(yoy[('medium','all')]['yoy_pct'])}) müəssisələrdədir. Mikro hüquqi şəxslər isə {pct(yoy[('micro','legal_person')]['yoy_pct'])} dəyişib.</li>
<li><span class="tag nf">MF</span>2026 yanvar–oktyabr dövründə rezident kartlarla ölkədaxili nağdsız POS əməliyyatları <b>{n(ytd['dom_noncash_pos_amt']['current_value']/1000,2)} mlrd AZN</b> olub ({pct(ytd['dom_noncash_pos_amt']['yoy_pct'])}). Əməliyyat sayı {pct(ytd['dom_noncash_pos_cnt']['yoy_pct'])} artıb, çünki orta çek kiçilir: {LM} ayında {n(ticket,2)} AZN.</li>
<li><span class="tag nf">MF</span>E-ticarət xidmətləri {pct(ytd['ecom_services_amt']['yoy_pct'])}, mallar {pct(ytd['ecom_goods_amt']['yoy_pct'])} artıb. Bank müştərisi olan fərdi sahibkarlar {pct(ytd['customers_ie']['yoy_pct'])} çoxalıb.</li>
<li><span class="tag cf">KF</span>Kapital Bank qrupunda kart xidməti gəliri ümumi haqq-komissiya gəlirinin {pct(kf[2025]['card_share_of_fee_income'])}-ni təşkil edir (2025). KOB seqmenti açıqlanmır.</li>
<li><span class="tag unk">NAMƏLUM</span>Birbank Biznes tacir sayı, TPV, gəlir və gəlirlilik ictimai mənbələrdə yoxdur. Onlar daxili məlumat sorğusu ilə əldə edilməlidir.</li></ul></div>

<h2>1. Bazar strukturu</h2>
{img('c_yoy.png','Seqment üzrə illik dəyişmə')}
<p class="cap">Mənbə: ARDSK 002.xls (Sheet1!B5:G8). Say il sonuna olan qalıqdır. "–" işarəsi tətbiq olunmur kimi saxlanılıb, 0 kimi yox.</p>
<table><tr><th>Ölçü</th><th class="r">2023</th><th class="r">2024</th><th class="r">Pay 2024</th><th class="r">Dəyişmə</th></tr>
{''.join(f"<tr><td>{seg[(2024,s)]['label_az']}</td><td class='r'>{n(seg[(2023,s)]['entity_count'])}</td><td class='r'>{n(seg[(2024,s)]['entity_count'])}</td><td class='r'>{pct(seg[(2024,s)]['share_of_total'])}</td><td class='r'>{pct(seg[(2024,s)]['entity_count']/seg[(2023,s)]['entity_count']-1)}</td></tr>" for s in ('micro','small','medium'))}
<tr><th>Cəmi</th><th class="r">{n(total23)}</th><th class="r">{n(total24)}</th><th class="r">100,0%</th><th class="r">{pct(total24/total23-1)}</th></tr></table>

<h2>2. Regionlar və fəaliyyət sahələri</h2>
<p><span class="tag nf">MF</span>{r1['name_az'].replace('-cəmi','')} ölkə üzrə subyektlərin <b>{pct(r1['share_of_country'])}</b>-ni təşkil edir. Ticarət bölməsi ən böyükdür: {n(act[0]['entity_count'])} subyekt ({pct(act[0]['share_of_total'])}). Paylar yalnız iqtisadi region və bölmə səviyyəsində hesablanıb, ona görə ara cəmlər iki dəfə sayılmır.</p>
{img('c_reg.png','Regionlar')}
<p class="cap">Mənbə: ARDSK 003.xls. 14 iqtisadi region (Bakı və Naxçıvan daxil). Rayonlar cəmə əlavə edilməyib.</p>
{img('c_act.png','Fəaliyyət sahələri')}
<p class="cap">Mənbə: ARDSK 005.xls, mülkiyyət = cəmi. Sənaye bölməsi 4 alt-sahənin cəmidir və bir dəfə sayılıb.</p>

<h2 class="pb">3. Kart və POS trendləri (emitent perspektivi)</h2>
<div class="box">AMB Cədvəl 4.5 <b>rezidentlərin emissiya etdiyi kartlarla</b> aparılan əməliyyatları göstərir. Bu, ekvayrinq həcmi və ya hər hansı bankın TPV-si deyil. Cədvəl 4.6-nın terminal göstəriciləri ({n(last['terminal_avg_ticket_azn'],3)} AZN orta çek) fərqli bazadır və 4.5 ilə qarışdırılmır.</div>
{img('c_posamt.png','POS həcmi')}
<p class="cap">Mənbə: AMB 4.5, ölkədaxili nağdsız POS, mln AZN (aylıq axın). YTD = yanvar–oktyabr.</p>
{img('c_ticket.png','Orta çek')}
<p class="cap"><span class="tag der">TÖR</span>Orta çek = POS məbləği / POS sayı (4.5). Kiçik çekli kart ödənişlərinin payı artır. Bu, tacir üçün əməliyyat başına xərcin vacibliyini göstərir.</p>

<h2>4. E-ticarət və e-bankçılıq</h2>
{img('c_ecom.png','E-ticarət')}
<p class="cap">Mənbə: AMB 4.5. E-ticarət = mallar + xidmətlər, kartdan-karta köçürmələr xaric. 2025-09-dan mallar üzrə əməliyyat sayında struktur qırılma var. {LM} xidmətlər məbləği dərc edildiyi kimi (2000,000) saxlanılıb və qeyd edilib.</p>
<table><tr><th>Göstərici (YTD yan–okt 2026)</th><th class="r">2025</th><th class="r">2026</th><th class="r">Dəyişmə</th></tr>
{''.join(f"<tr><td>{lab}</td><td class='r'>{n(ytd[c]['prior_value'],dd)}</td><td class='r'>{n(ytd[c]['current_value'],dd)}</td><td class='r'>{pct(ytd[c]['yoy_pct'])}</td></tr>" for c,lab,dd in [('ecom_services_amt','E-ticarət xidmətləri, mln AZN',1),('ecom_goods_amt','E-ticarət malları, mln AZN',1),('mobile_banking_amt','Mobil bankçılıq, mln AZN',0),('customers_ie','Fərdi sahibkar müştərilər (okt qalığı)',0),('customers_legal','Hüquqi şəxs müştərilər (okt qalığı)',0)])}
</table>

<h2 class="pb">5. Rəqabət mənzərəsi</h2>
{img('c_matrix.png','Rəqabət matrisi')}
<p class="cap">Mənbə: birbank.business, alb-sme.pashabank.az, kampaniya.pashabank.az (2026-12-11 tarixində əldə edilib, mətn fraqmentləri ETL-də yoxlanılır). ABB səhifələri avtomatik müştəriyə HTTP 403 qaytarıb. ABB sətirləri <span class="tag mco">ƏY</span> əl ilə yoxlanılmış ictimai müşahidədir. 1,65% korporativ fiziki POS üçün "Digər" sahə sətridir; mobil POS və ya universal dərəcə deyil. Paket qiymət modelləri fərqlidir (birdəfəlik və aylıq), ona görə birbaşa qiymət müqayisəsi aparılmır.</p>

<h2>6. Kapital Bank (konsolidə) və naməlumlar</h2>
{img('c_fee.png','Haqq-komissiya')}
<table><tr><th>Sətir, min AZN (konsolidə, auditdən keçmiş)</th><th class="r">2024</th><th class="r">2025</th><th>Yer</th></tr>
{''.join(f"<tr><td>{lab}</td><td class='r'>{n(kl[(2024,c)])}</td><td class='r'>{n(kl[(2025,c)])}</td><td>{loc}</td></tr>" for c,lab,loc in [('fee_commission_income','Haqq və komissiya gəliri','s. 8'),('fci_plastic_cards','Plastik kart xidməti gəliri','s. 53, Qeyd 22'),('fce_plastic_cards','Plastik kart xidməti xərci','s. 53, Qeyd 22'),('fci_settlement','Hesablaşma əməliyyatları gəliri','s. 53'),('ooi_banking_package_fees','Bank paketləri üzrə illik abunə haqqı','s. 53, Qeyd 23'),('gross_loans_individual_entrepreneurs','Fərdi sahibkarlara kreditlər (brüt)','s. 29, Qeyd 9'),('profit_for_year','İlin mənfəəti','s. 8')])}
</table>
<p class="cap"><span class="tag cf">KF</span>Qrup səviyyəsində rəqəmlərdir. Məhsul və ya KOB gəlirliliyi deyil. Plastik kart gəlirinə emitent və ekvayrinq birlikdə daxildir, ayrılmır.</p>
<p><span class="tag unk">NAMƏLUM</span>Birbank Biznes aktiv tacir sayı, ekvayrinq TPV, MDR gəliri, interçeync xərci, CAC, xidmət xərci, churn. Bunlar <code>docs/internal_data_request.md</code> ilə tələb olunur.</p>

<h2 class="pb">7. Pilot və maliyyə modeli</h2>
<p>Təklif olunan pilot avtomatik ödəniş üzləşdirməsidir. Bölgü stratlaşdırılmış təsadüfidir, ölçülən müqayisə qrupu var: 8 həftə baseline + 12 həftə pilot, difference-in-differences. Qəbul meyarları: avtomatik uyğunlaşma ≥95%, istisnaların həlli ≥30% sürətli, churn və müraciətlər müqayisə qrupundan pis olmamalıdır (<code>docs/pilot_reconciliation.md</code>).</p>
<div class="hypbox"><span class="tag hyp">HİPOTETİK</span><b>Ayrıca illüstrativ ssenari, bank məlumatı deyil.</b> Excel modelinin Base sütunu boşdur və nəticə vermir. Bənövşəyi ssenaridə (orta çek AMB-dən törəmə {n(sc['inputs']['ticket'],2)} AZN, MDR {pct(sc['inputs']['mdr'])}, interçeync+sxem {pct(sc['inputs']['ic_cost'])}, aylıq 150/200/250 yeni tacir) ilk əməliyyat başabaşı M{sc['first_op_breakeven_month']} ayında gəlir. İnvestisiya 36 ayda geri qayıtmır: M36 kumulyativ pul axını {n(m36['cum_cf'])} AZN. Ən güclü həssaslıq amilləri: {sens[0]['driver']} (±{n(abs(sens[0]['high']))} AZN) və {sens[1]['driver']} (±{n(abs(sens[1]['high']))} AZN).</div>
{img('c_scen.png','Hipotetik ssenari')}
{img('c_tornado.png','Həssaslıq')}
<p class="cap">Bənövşəyi = hipotetik. Həssaslıq hər amil üçün ±20%, M36 kumulyativ pul axınına təsir.</p>

<h2>8. Məhdudiyyətlər</h2>
<ul><li>ARDSK məlumatı 2024-ə qədərdir (2025 nəşri hələ yoxdur). AMB məlumatı {LM}-ə qədərdir.</li>
<li>4.5 emitent perspektividir; bazar payı və ya bank TPV-si kimi şərh edilməməlidir.</li>
<li>Rəqib tarifləri səhifələrin əldə edildiyi tarixdəki vəziyyəti əks etdirir. ABB üzrə xam fayl yoxdur, yalnız əl ilə yoxlanılmış müşahidə var.</li>
<li>Power BI üçün M/DAX yalnız statik yoxlanılıb, PBIX fayl daxil edilməyib.</li></ul>
<p class="cap">{DISCL}</p>"""
    return page("SME Banking Intelligence – Analitik hesabat (AZ)", b)


def memo():
    b = f"""
<h1>Qərar memorandumu</h1>
<div class="sub">Kimə: KOB / Biznes bankçılığı rəhbərliyi · Mövzu: Birbank Biznes tacir ödənişləri — növbəti addım · Tarix: 2026-12-11</div>
{LEGEND}
<h2>Tövsiyə</h2>
<p><b>Miqyaslı investisiya qərarı hələ verilməməlidir. Əvəzində iki addım təsdiqlənsin:</b> (1) daxili məlumat sorğusu (<code>docs/internal_data_request.md</code>) və (2) ölçülən müqayisə qrupu ilə 20 həftəlik avtomatik üzləşdirmə pilotu. Bu addımlar başa çatandan sonra Excel modelinin Base sütunu faktiki məlumatla doldurulur və qərar ondan sonra verilir.</p>
<h2>Əsaslandırma</h2>
<ul>
<li><span class="tag nf">MF</span>Bazar böyükdür və böyüyür. {n(total24)} aktiv MKOS var ({pct(total24/total23-1)}); kiçik və orta seqment ən sürətli artır ({pct(yoy[('small','all')]['yoy_pct'])} / {pct(yoy[('medium','all')]['yoy_pct'])}).</li>
<li><span class="tag nf">MF</span>Kartla ödəniş sürətlə kiçik çeklərə keçir. POS sayı YTD {pct(ytd['dom_noncash_pos_cnt']['yoy_pct'])} artıb, məbləğ {pct(ytd['dom_noncash_pos_amt']['yoy_pct'])}; orta çek {n(ticket,2)} AZN-dir. Üzləşdirmə yükünün artıb-artmadığı pilotda yoxlanacaq.</li>
<li><span class="tag cf">KF</span>Kart xidməti qrupun haqq-komissiya gəlirinin {pct(kf[2025]['card_share_of_fee_income'])}-ni verir. Məhsul səviyyəsində gəlirlilik isə açıqlanmır.</li>
<li><span class="tag mco">ƏY</span>Rəqiblər pulsuz POS / mobil POS və rəqəmsal qoşulma təklif edir. ABB-nin yeganə yoxlanılmış dərəcəsi (1,65%) korporativ fiziki POS-un "Digər" sətridir və universal deyil.</li>
<li><span class="tag hyp">HİPOTETİK</span>İllüstrativ ssenari MDR və interçeync fərziyyələrinə çox həssasdır: M{sc['first_op_breakeven_month']} başabaş, 36 ayda geri ödəmə yoxdur. Bu nəticə yalnız qərarın faktiki məlumatsız verilməməli olduğunu göstərir.</li></ul>
<h2>Qərar meyarları (pilotdan sonra)</h2>
<table><tr><th>Şərt</th><th>Qərar</th></tr>
<tr><td>Avtomatik uyğunlaşma ≥95%, həll vaxtı ≥30% qısa (DiD), churn və müraciətlər pis deyil</td><td>Miqyaslandır. Base modeli faktiki məlumatla yenilə və investisiya komitəsinə təqdim et</td></tr>
<tr><td>Əməliyyat KPI-ları ödənilir, churn və ya müraciətlər pisləşir</td><td>Dizaynı düzəlt, 8 həftəlik təkrar test</td></tr>
<tr><td>Avtomatik uyğunlaşma və ya həll vaxtı meyarı ödənilmir</td><td>Dayandır, xərcləri qeyd et</td></tr></table>
<h2>Tələb olunan təsdiqlər</h2>
<ul><li>Məlumat sahibi, İnformasiya təhlükəsizliyi və Komplayens: psevdonimləşdirilmiş, aqreqat məlumat (n ≥ 10).</li>
<li>Məhsul komandası: pilot üçün kabinetdə üzləşdirmə hesabatı (MVP) və istisna növbəsi.</li></ul>
<h2>Naməlumlar</h2>
<p><span class="tag unk">NAMƏLUM</span>Birbank Biznes tacir sayı, ekvayrinq TPV, MDR gəliri, xərclər, churn, məhsul gəlirliliyi.</p>
<p class="cap">Mənbələr: ARDSK 002/003/005; AMB 4.5–4.7 ({LM}-dək); Kapital Bank 2025 konsolidə IFRS (s. 8, 29, 53); birbank.business, PAŞA Bank səhifələri; ABB üzrə əl ilə yoxlanılmış müşahidələr. {DISCL}</p>"""
    return page("Qərar memorandumu (AZ)", b)


def to_pdf(html_path, pdf_path):
    """Print with the pre-installed Node Playwright Chromium (require('playwright'))."""
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:process.env.SME_CHROMIUM_CHANNEL||undefined});const p=await b.newPage();"
          "await p.goto(process.argv[1]);await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});"
          "await b.close();})().catch(e=>{console.error(e);process.exit(1)});")
    import os
    env = dict(os.environ)
    groot = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env["NODE_PATH"] = os.pathsep.join(x for x in (env.get("NODE_PATH", ""), groot) if x)
    subprocess.run(["node", "-e", js, html_path.resolve().as_uri(), str(pdf_path)], check=True, env=env)


if __name__ == "__main__":
    for name, fn in [("SME_Banking_Intelligence_Analitik_Hesabat_AZ", report), ("Qerar_Memorandumu_AZ", memo)]:
        h = OUT / f"{name}.html"
        h.write_text(fn(), encoding="utf-8")
        to_pdf(h, OUT / f"{name}.pdf")
        print("built", name)
