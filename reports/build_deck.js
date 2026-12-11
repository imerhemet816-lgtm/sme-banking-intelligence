// Management presentation (AZ). Run: node reports/build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL_DIR + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "dashboard/data.json"), "utf8"));
const OUT = path.join(ROOT, "reports/SME_Banking_Intelligence_Management_Presentation_AZ.pptx");

const THEME = { name: "SME Navy Teal", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "0B1F3A", lt1: "FFFFFF", dk2: "44546A", lt2: "F4F6FA", accent1: "2F6BC0", accent2: "0FA3A3",
    accent3: "8253D6", accent4: "A3ADBD", accent5: "B42318", accent6: "7A5A00", hlink: "2F6BC0", folHlink: "8253D6" } };
const HEX = { navy: "2F6BC0", teal: "0FA3A3", purple: "8253D6", grey: "A3ADBD", ink: "0B1F3A", muted: "6B7785", line: "E3E8EF", bg: "F4F6FA" };

const fmt = (v, d = 0) => { const neg = v < 0; let [a, b] = Math.abs(v).toFixed(d).split("."); a = a.replace(/\B(?=(\d{3})+(?!\d))/g, " "); return (neg ? "-" : "") + a + (b ? "," + b : ""); };
const pct = (v, d = 1) => (v > 0 ? "+" : "") + (v * 100).toFixed(d).replace(".", ",") + "%";
const yo = (s, l) => D.sme_yoy.find(r => r.size_class === s && r.legal_form === l);
const ytd = c => D.ytd.find(r => r.metric_code === c);

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "SME Banking Intelligence | Birbank Business";
pres.author = "Müstəqil analitik araşdırma";
const C = pres.SchemeColor;
const FOOT = "Müstəqil analitik araşdırma · Kapital Bank tərəfindən təsdiqlənməyib · Mənbələr: ARDSK, AMB, Kapital Bank 2025 konsolidə IFRS, ictimai tarif səhifələri";

pres.defineSlideMaster({ title: "TITLE_DARK", background: { color: THEME.colors.dk1 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.7, y: 2.2, w: 11.9, h: 1.6, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
            { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.0, w: 11.9, h: 1.6, fontSize: 18, color: "C9D3E3", valign: "top", align: "left" }, text: "" } }] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.95, fontSize: 26, bold: true, color: C.text1, valign: "middle", align: "left" }, text: "" } },
            { text: { text: FOOT, options: { x: 0.6, y: 7.05, w: 11.0, h: 0.3, fontSize: 9, color: HEX.muted } } }],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 9, color: HEX.muted } });

const T = (s, t) => s.addText(t, { placeholder: "title" });
const cap = (s, t, y = 6.55) => s.addText(t, { x: 0.6, y, w: 12.1, h: 0.45, fontSize: 10, color: HEX.muted, isTextBox: true, valign: "top" });
const tag = (s, t, x, y, fill, color) => s.addText(t, { x, y, w: 1.6, h: 0.3, fontSize: 10, bold: true, color, fill: { color: fill }, align: "center", isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08 });
const stat = (s, x, y, w, v, l, sub, color = HEX.ink) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.55, fill: { color: HEX.bg }, line: { color: HEX.line }, rectRadius: 0.08 });
  s.addText(v, { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.7, fontSize: 30, bold: true, color, isTextBox: true, margin: 0 });
  s.addText(l, { x: x + 0.2, y: y + 0.82, w: w - 0.4, h: 0.32, fontSize: 13, bold: true, color: HEX.ink, isTextBox: true, margin: 0 });
  s.addText(sub, { x: x + 0.2, y: y + 1.13, w: w - 0.4, h: 0.32, fontSize: 10.5, color: HEX.muted, isTextBox: true, margin: 0 });
};
const axis = { catAxisLabelColor: HEX.muted, valAxisLabelColor: HEX.muted, catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: "44546A",
  valGridLine: { color: HEX.line, size: 0.75 }, catGridLine: { style: "none" }, titleFontFace: "+mn-lt" };
const bullets = (s, items, x, y, w, h, fs = 15) => s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
  { x, y, w, h, fontSize: fs, color: HEX.ink, paraSpaceAfter: 8, valign: "top", isTextBox: true });

const tot = yo("total", "all"), ie = yo("total", "individual_entrepreneur"), sm = yo("small", "all");
const posA = ytd("dom_noncash_pos_amt"), posC = ytd("dom_noncash_pos_cnt"), ecS = ytd("ecom_services_amt"), ecG = ytd("ecom_goods_amt");
const last = D.monthly[D.monthly.length - 1];
const sc = D.scenario;

// 1 Title
pres.addSection({ title: "Giriş" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Giriş" });
s.addText("SME Banking Intelligence | Birbank Business", { placeholder: "title" });
s.addText("KOS məhsul performansı və maliyyə əsaslandırması – rəhbərlik təqdimatı\nMüstəqil analitik araşdırma · Dekabr 2026 · Milli məlumat AMB " + D.latest_month + "-dək", { placeholder: "body" });
s.addNotes("Müstəqil analitik araşdırma. Bank daxili məlumatı istifadə olunmayıb; adoption, TPV, gəlir və mənfəətlilik naməlumdur.");

// 2 Executive summary
pres.addSection({ title: "Xülasə" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Xülasə" });
T(s, "Bazar böyüyür, lakin məhsul iqtisadiyyatı daxili məlumatsız sübut olunmur");
stat(s, 0.6, 1.45, 3.9, fmt(tot.count_2024), "aktiv MKOS, 2024", pct(tot.yoy_pct) + " illik · ARDSK", HEX.ink);
stat(s, 4.72, 1.45, 3.9, pct(posA.yoy_pct), "POS nağdsız həcm, Yan–Okt 2026", "rezident kartlar, emitent tərəfi · AMB 4.5", HEX.navy);
stat(s, 8.84, 1.45, 3.9, fmt(last.issuing_pos_avg_ticket_azn, 2) + " AZN", "orta POS çeki, " + last.period, "say +49% vs həcm +12% · törəmə", HEX.teal);
bullets(s, [
  "Milli faktlar KOS sayının (+5,8%) və kart ödənişlərinin artdığını göstərir; mikro və fərdi sahibkarlar bazarın 96,8%-ni təşkil edir.",
  "Kiçik çekli, yüksək tezlikli ödəniş artımı merçant məhsulunda qiymətin (MDR) və emal xərcinin əhəmiyyətini artırır.",
  "Birbank Business adoption, TPV, gəlir və mənfəətliliyi ictimai məlumatda yoxdur – Kapital Bank KOS seqmentini açıqlamır.",
  "Tövsiyə: səlahiyyətli daxili məlumat sorğusu + müqayisə qrupu ilə 12 həftəlik merçant ödəniş uzlaşdırması pilotu; 36 aylıq modeli real girişlərlə doldurmaq.",
], 0.6, 3.25, 12.1, 3.2, 15);
cap(s, "Xanalar: milli fakt (ARDSK 002.xls E5), milli fakt (AMB 4.5 sütun Q, aylıq cəm), törəmə (Q×1000/P). Hipotetik ssenari ayrıca, bənövşəyi rəngdə göstərilir.");

// 3 Market structure
pres.addSection({ title: "Bazar" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Bazar" });
T(s, "Kiçik və orta seqment ən sürətli böyüyür, mikro seqment isə həcmi müəyyən edir");
const segRows = [["Cəmi MKOS", "total", "all"], ["Mikro", "micro", "all"], ["Kiçik", "small", "all"], ["Orta", "medium", "all"], ["Mikro – fərdi sahibkar", "micro", "individual_entrepreneur"], ["Mikro – hüquqi şəxs", "micro", "legal_person"]];
s.addChart(pres.charts.BAR, [{ name: "İllik artım 2024/2023", labels: segRows.map(r => r[0]), values: segRows.map(r => +(yo(r[1], r[2]).yoy_pct * 100).toFixed(1)) }],
  { x: 0.6, y: 1.4, w: 7.4, h: 5.0, barDir: "bar", chartColors: [HEX.navy], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '+0.0"%";-0.0"%"',
    showLegend: false, showTitle: true, title: "Aktiv subyektlər, % dəyişmə 2024 vs 2023", titleFontSize: 13, titleColor: HEX.ink, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisLabelFormatCode: '0"%"', ...axis });
tag(s, "Milli fakt", 8.4, 1.5, "E0F4F4", "0B6B6B");
bullets(s, [
  "Fərdi sahibkarlar: " + fmt(ie.count_2024) + " (" + pct(ie.yoy_pct) + "); bütün MKOS-un 88,6%-i.",
  "Kiçik subyektlər " + pct(sm.yoy_pct) + ", orta subyektlər +11,2% – daha yüksək dövriyyəli merçant hovuzu.",
  "Mikro hüquqi şəxslərin sayı azalıb (-2,6%): qoşulma axını əsasən fərdi sahibkarlardan gəlir.",
  "Kiçik/orta subyektlər yalnız hüquqi şəxslərdir; \"-\" dəyərləri 0 kimi yox, tətbiq olunmur kimi saxlanılıb.",
], 8.4, 2.0, 4.3, 4.4, 14);
cap(s, "Mənbə: ARDSK, Fəaliyyətdə olan MKOS sayı (002.xls, Sheet1!B5:G8). SQL: v_sme_yoy; testlər: ssc002_size_sum_equals_total, ssc002_legal_forms_sum_to_all.");

// 4 Regions & activities
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Bazar" });
T(s, "Bakı subyektlərin yarısını verir; regionlarda böyümə daha sürətlidir");
const R = D.regions.map(r => ({ ...r, label: r.name_az.replace("-cəmi", "").replace(" iqtisadi rayonu", "").replace(" şəhəri", "").replace(" Muxtar Respublikası", "") }));
s.addChart(pres.charts.BAR, [{ name: "Aktiv MKOS 2024", labels: R.map(r => r.label), values: R.map(r => r.entity_count) }],
  { x: 0.6, y: 1.4, w: 6.2, h: 5.1, barDir: "bar", chartColors: [HEX.navy], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", showLegend: false,
    showTitle: true, title: "İqtisadi rayonlar üzrə aktiv MKOS, 2024", titleFontSize: 13, titleColor: HEX.ink, catAxisOrientation: "maxMin", valAxisHidden: true, ...axis });
const A = D.activities.slice(0, 6);
const SHORT = { "Ticarət": "Ticarət; təmir", "Digər": "Digər sahələr", "Nəqliyyat": "Nəqliyyat və anbar", "Turist": "Turizm və iaşə", "Sənaye": "Sənaye (cəmi)", "Tikinti": "Tikinti" };
const shortA = n => { for (const k in SHORT) if (n.startsWith(k)) return SHORT[k]; return n; };
s.addChart(pres.charts.BAR, [{ name: "Pay", labels: A.map(r => shortA(r.name_az)), values: A.map(r => +(r.share_of_total * 100).toFixed(1)) }],
  { x: 7.1, y: 1.4, w: 5.6, h: 3.1, barDir: "bar", chartColors: [HEX.teal], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"', showLegend: false,
    showTitle: true, title: "Fəaliyyət sahəsinin payı, 2024 (ilk 6)", titleFontSize: 13, titleColor: HEX.ink, catAxisOrientation: "maxMin", valAxisHidden: true, ...axis });
bullets(s, ["Bakı: 48,6% pay, +4,7%; mütləq artım ən böyük (+9 182).", "Gəncə-Daşkəsən +9,9%, Şirvan-Salyan +9,8%, Mil-Muğan +13,2%.", "Ticarət + nəqliyyat sayca 52%-dir – POS və mobil POS üçün əsas hədəf."], 7.1, 4.65, 5.6, 1.8, 13);
cap(s, "Mənbə: ARDSK 003.xls (iqtisadi rayon səviyyəsi; rayonlar təkrar toplanmır) və 005.xls (bölmə səviyyəsi, mülkiyyət = cəmi). Paylar törəmədir; SQL testləri cəmlərin 100% olduğunu yoxlayır.");

// 5 POS trend
pres.addSection({ title: "Ödəniş trendləri" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ödəniş trendləri" });
T(s, "POS ödənişləri tezlik hesabına böyüyür, orta çek isə iki ildə yarıya enib");
const M = D.monthly.filter(r => r.period >= "2023-01");
s.addChart(pres.charts.LINE, [{ name: "POS nağdsız həcm, mln AZN", labels: M.map(r => r.period), values: M.map(r => +r.pos_noncash_amt_mln.toFixed(1)) }],
  { x: 0.6, y: 1.4, w: 6.2, h: 4.4, chartColors: [HEX.navy], lineSize: 2, lineDataSymbol: "none", showLegend: false, showTitle: true, title: "Ölkədaxili POS nağdsız həcm, mln AZN (aylıq)",
    titleFontSize: 13, titleColor: HEX.ink, catAxisLabelFrequency: 6, valAxisLabelFormatCode: "#,##0", ...axis });
s.addChart(pres.charts.LINE, [{ name: "Orta çek, AZN", labels: M.map(r => r.period), values: M.map(r => +r.issuing_pos_avg_ticket_azn.toFixed(2)) }],
  { x: 7.0, y: 1.4, w: 5.7, h: 4.4, chartColors: [HEX.teal], lineSize: 2, lineDataSymbol: "none", showLegend: false, showTitle: true, title: "Orta POS çeki, AZN (emitent tərəfi, törəmə)",
    titleFontSize: 13, titleColor: HEX.ink, catAxisLabelFrequency: 6, valAxisMinVal: 0, ...axis });
s.addText([{ text: "Yan–Okt 2026: ", options: { bold: true } }, { text: `həcm ${fmt(posA.current_value / 1000, 2)} mlrd AZN (${pct(posA.yoy_pct)}), say ${fmt(posC.current_value / 1000, 0)} mln (${pct(posC.yoy_pct)}). Emitent perspektivi – ekvayrinq deyil; 4.6 terminal nisbəti (${fmt(last.terminal_avg_ticket_azn, 2)} AZN) fərqli bazadır.` }],
  { x: 0.6, y: 5.9, w: 12.1, h: 0.6, fontSize: 13, color: HEX.ink, isTextBox: true });
cap(s, "Mənbə: AMB Cədvəl 4.5 (rezidentlərin buraxdığı kartlar), sütunlar P/Q; orta çek = Q×1000/P. SQL: v_pos_ecom_trend, v_payment_ytd_yoy.", 6.6);

// 6 E-commerce & e-banking
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ödəniş trendləri" });
T(s, "Onlayn xidmət ödənişləri və sahibkarların rəqəmsal bankçılığı sürətlənir");
s.addChart(pres.charts.LINE, [
  { name: "Xidmətlər", labels: M.map(r => r.period), values: M.map(r => +r.ecom_services_amt_mln.toFixed(1)) },
  { name: "Mallar", labels: M.map(r => r.period), values: M.map(r => +r.ecom_goods_amt_mln.toFixed(1)) }],
  { x: 0.6, y: 1.4, w: 7.0, h: 4.9, chartColors: [HEX.navy, HEX.teal], lineSize: 2, lineDataSymbol: "none", showLegend: true, legendPos: "t", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: "44546A",
    showTitle: true, title: "E-ticarət ödənişləri, mln AZN (aylıq, eyni ox)", titleFontSize: 13, titleColor: HEX.ink, catAxisLabelFrequency: 6, valAxisLabelFormatCode: "#,##0", ...axis });
const ieC = ytd("customers_ie"), lgC = ytd("customers_legal"), mob = ytd("mobile_banking_amt");
stat(s, 8.0, 1.4, 4.7, pct(ecS.yoy_pct), "e-ticarət: xidmətlər, YTD", `${fmt(ecS.current_value / 1000, 2)} mlrd AZN · mallar ${pct(ecG.yoy_pct)}`, HEX.navy);
stat(s, 8.0, 3.1, 4.7, pct(ieC.yoy_pct), "sahibkar bank müştəriləri (qalıq)", `${fmt(ieC.current_value / 1e6, 2)} mln · hüquqi şəxslər ${pct(lgC.yoy_pct)}`, HEX.teal);
stat(s, 8.0, 4.8, 4.7, pct(mob.yoy_pct), "mobil bankçılıq həcmi, YTD", `${fmt(mob.current_value / 1000, 1)} mlrd AZN · bütün banklar`, HEX.teal);
cap(s, "Mənbə: AMB 4.5 (W, Y; kartdan karta köçürmələr daxil deyil) və 4.7 (D, E, P). 2025-09-dan mal əməliyyatlarının sayında struktur qırılma (təsnifat) – say trendi şərh edilmir. Bank müştəri sayı ≠ unikal sahibkar.", 6.45);

// 7 Competitor matrix
pres.addSection({ title: "Rəqabət" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Rəqabət" });
T(s, "Rəqiblər aylıq abunə və mobil POS ilə giriş həddini aşağı salır");
const lab = { pricing_model: "Qiymət modeli", entry_package_price: "Giriş paketi", top_package_price: "Ən yüksək standart paket", domestic_azn_transfers: "Ölkədaxili AZN köçürmələri", pos_terminal_fee: "POS terminal haqqı", mobile_pos: "Mobil POS", custom_package: "Fərdi paket", online_onboarding: "Onlayn hesab açılışı", mdr_published_example: "Dərc olunmuş MDR nümunəsi" };
const order = ["pricing_model", "entry_package_price", "domestic_azn_transfers", "pos_terminal_fee", "mobile_pos", "custom_package", "online_onboarding", "mdr_published_example"];
const head = ["Atribut", "Birbank Biznes", "PAŞA Bank", "ABB (əl ilə yoxlanılıb)"].map(t => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: THEME.colors.dk1 } } }));
const unk = { text: "naməlum", options: { color: "9A1B12", italic: true } };
const rowsT = order.map(k => { const r = D.matrix.find(x => x.attribute_code === k); return [lab[k], r.birbank_biznes || unk, r.pasha_bank || unk, r.abb || unk].map(v => typeof v === "string" ? { text: v } : v); });
s.addTable([head, ...rowsT], { x: 0.6, y: 1.35, w: 12.1, colW: [2.3, 3.0, 3.2, 3.6], fontSize: 10.5, color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.line }, valign: "middle", rowH: 0.5 });
cap(s, "Mənbələr (2026-12-11): birbank.business/hesab-xidmetleri/tarif-paketleri; kampaniya.pashabank.az; alb-sme.pashabank.az – səhifə mətni ETL-də yoxlanılıb. ABB səhifələri konteynerə HTTP 403 qaytardı; ABB göstəriciləri 11.12.2026 tarixində rəsmi səhifələrin mətni üzrə yoxlanılıb, 1,65% korporativ fiziki POS (\"Digər\") şərtidir, mobil POS/universal dərəcə deyil.", 6.3);

// 8 Kapital consolidated + unknowns
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Rəqabət" });
T(s, "Qrup səviyyəsində kart komissiyaları böyükdür, KOS məhsulunun töhfəsi isə görünmür");
const F = D.kapital_fee;
s.addChart(pres.charts.BAR, [
  { name: "2024", labels: ["Kart xidmətləri gəliri", "Hesablaşma gəliri", "Xalis komissiya gəliri"], values: [F[0].card_fee_income, F[0].settlement_fee_income, F[0].net_fee_income].map(v => v / 1000) },
  { name: "2025", labels: ["Kart xidmətləri gəliri", "Hesablaşma gəliri", "Xalis komissiya gəliri"], values: [F[1].card_fee_income, F[1].settlement_fee_income, F[1].net_fee_income].map(v => v / 1000) }],
  { x: 0.6, y: 1.4, w: 6.4, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [HEX.grey, HEX.navy], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0.0",
    showLegend: true, legendPos: "t", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: "44546A", showTitle: true, title: "Kapital Bank Qrupu, mln AZN (konsolidə IFRS)", titleFontSize: 13, titleColor: HEX.ink, valAxisHidden: true, ...axis });
tag(s, "Konsolidə fakt", 7.4, 1.45, "E4ECF8", "1F4E8C");
tag(s, "Naməlum", 9.15, 1.45, "FDECEA", "9A1B12");
bullets(s, ["Plastik kart gəliri komissiya gəlirinin 59,7%-i (2025).", "IFRS 8 seqmentləri: Korporativ, Pərakəndə, Xəzinə, Ekosistem – KOS / Birbank Business açıqlanmır.",
  "Naməlum: aktiv merçant sayı, TPV, MDR gəliri, interçeync/sxem xərci, xidmət xərci, churn, məhsul mənfəətliliyi.",
  "Həll: SQL-hazır daxili model (int_*) və səlahiyyətli məlumat sorğusu."], 7.4, 1.95, 5.3, 4.2, 14);
cap(s, "Mənbə: OJSC Kapital Bank, 2025 konsolidə maliyyə hesabatları (auditor hesabatı 26.02.2026): mənfəət/zərər hesabatı s. 8, Qeyd 22 s. 53, Qeyd 5 s. 24. Qrup səviyyəsidir; məhsul gəliri kimi şərh edilməməlidir.");

// 9 Pilot
pres.addSection({ title: "Pilot" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Pilot" });
T(s, "Pilot: 12 həftəlik merçant ödəniş uzlaşdırması və ölçülən müqayisə qrupu");
const cols = [["Dizayn", ["Uyğun KOS merçantları seqment × region üzrə stratlaşdırılır", "Stratlar daxilində təsadüfi bölgü: müalicə vs müqayisə", "Müqayisə qrupu mövcud prosesdə qalır; eyni dövr, eyni KPI", "Ölçü: əvvəlki 8 həftə baza + 12 həftə pilot (fərq-fərq)"]],
  ["Qəbul meyarları", ["Avtomatik uyğunlaşma ≥ 95% (hədəf daxili bazaya görə təsdiqlənir)", "İstisnaların həlli müddəti müqayisəyə görə ≥ 30% qısa", "Hesablaşma fərqi (AZN) azalır, mənfi təsir yoxdur", "Churn və şikayət sayı müqayisədən pis deyil"]],
  ["İdarəetmə", ["Yalnız psevdonimləşdirilmiş açarlar; fərdi məlumat yoxdur", "Əvvəlcədən qeydə alınmış KPI-lar və güc hesablaması", "Həftəlik dashboard (int_v_recon_kpis)", "Dayandırma: əməliyyat riski və ya müştəri zərəri"]]];
cols.forEach(([h, items], i) => { const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.45, w: 3.9, h: 3.9, fill: { color: HEX.bg }, line: { color: HEX.line }, rectRadius: 0.08 });
  s.addText(h, { x: x + 0.2, y: 1.6, w: 3.5, h: 0.45, fontSize: 18, bold: true, color: i === 1 ? HEX.teal : HEX.ink, isTextBox: true, margin: 0 });
  bullets(s, items, x + 0.15, 2.15, 3.6, 4.1, 13); });
s.addText("Qərar qaydası: bütün qəbul meyarları müqayisə qrupuna nisbətən ödənilərsə miqyaslandırma; əks halda dizayn düzəlişi və ya dayandırma.", { x: 0.6, y: 5.55, w: 12.1, h: 0.5, fontSize: 14, bold: true, color: HEX.teal, isTextBox: true });
cap(s, "Hədəf rəqəmləri ilkin fərziyyədir və daxili baza ölçüldükdən sonra təsdiqlənməlidir. Tam spesifikasiya: docs/pilot_reconciliation.md; SQL: sql/04_internal_model.sql.", 6.45);

// 10 Hypothetical model
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Pilot" });
T(s, "HİPOTETİK model: iqtisadiyyat əsasən xalis MDR spredindən asılıdır");
s.addChart(pres.charts.LINE, [{ name: "Kumulyativ xalis pul axını, min AZN", labels: sc.months.map(r => "M" + r.m), values: sc.months.map(r => +(r.cum_cf / 1000).toFixed(1)) }],
  { x: 0.6, y: 1.4, w: 6.0, h: 4.6, chartColors: [HEX.purple], lineSize: 2, lineDataSymbol: "none", showLegend: false, showTitle: true, title: "HİPOTETİK: kumulyativ pul axını, min AZN",
    titleFontSize: 13, titleColor: HEX.purple, catAxisLabelFrequency: 6, valAxisLabelFormatCode: "#,##0", ...axis });
const TS = [...sc.sensitivity].sort((a, b) => Math.max(Math.abs(b.low), Math.abs(b.high)) - Math.max(Math.abs(a.low), Math.abs(a.high)));
s.addChart(pres.charts.BAR, [{ name: "×1,2", labels: TS.map(r => r.driver), values: TS.map(r => +(r.high / 1000).toFixed(0)) }, { name: "×0,8", labels: TS.map(r => r.driver), values: TS.map(r => +(r.low / 1000).toFixed(0)) }],
  { x: 6.9, y: 1.4, w: 5.8, h: 4.6, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.purple, "B9A2E8"], showLegend: true, legendPos: "t", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: "44546A",
    showTitle: true, title: "HİPOTETİK: M36 pul axınına təsir, min AZN (±20%)", titleFontSize: 13, titleColor: HEX.purple, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisLabelFormatCode: "#,##0", ...axis });
s.addText(`İllüstrativ fərziyyələr (bank məlumatı deyil): ilk müsbət əməliyyat ayı M${sc.first_op_breakeven_month}; 36 ay ərzində geri ödəmə ${sc.payback_month ? "M" + sc.payback_month : "baş vermir"}; M36 kumulyativ ${fmt(sc.months[35].cum_cf / 1000, 0)} min AZN. Base ssenari girişləri boşdur.`,
  { x: 0.6, y: 6.05, w: 12.1, h: 0.5, fontSize: 13, color: HEX.purple, bold: true, isTextBox: true });
cap(s, "Mənbə: model/SME_Merchant_Feasibility_36M_AZN.xlsx (Calc_Scenario, Sensitivity; Formula_QA: ALL PASS). Orta çek AMB 4.5 Okt-2026 törəmə dəyərinə bağlanıb; digər girişlər hipotetikdir.", 6.6);

// 11 Decision
pres.addSection({ title: "Qərar" });
s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Qərar" });
s.addText("Tələb olunan qərar", { placeholder: "title" });
s.addText([
  { text: "1. Səlahiyyətli daxili məlumat sorğusunu təsdiqləmək (merçant, terminal, gündəlik əməliyyat, hesablaşma, xərc bölgüsü – psevdonimləşdirilmiş).", options: { breakLine: true } },
  { text: "2. Stratlaşdırılmış müqayisə qrupu ilə 12 həftəlik uzlaşdırma pilotunu başlatmaq; qəbul meyarlarını baza ölçüləndən sonra kilidləmək.", options: { breakLine: true } },
  { text: "3. 36 aylıq modeli real girişlərlə doldurub MDR/interçeync spredinə görə qiymət qərarı vermək (gate: davamlı əməliyyat break-even ≤ 24 ay).", options: {} }],
  { placeholder: "body" });

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log("wrote", OUT); });
