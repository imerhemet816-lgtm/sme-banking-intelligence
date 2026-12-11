// Power Query (M) – SME Banking Intelligence
// Set parameter DataFolder to the absolute path of data/normalized (e.g. C:\sme\data\normalized\)
// Every query types columns explicitly; '-'/blank = null, never 0.

shared DataFolder = "C:\sme_banking_intelligence\data\normalized\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

shared LoadCsv = (name as text) as table =>
    let
        Src = Csv.Document(File.Contents(DataFolder & name & ".csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
        Promoted = Table.PromoteHeaders(Src, [PromoteAllScalars = true])
    in
        Promoted;

shared dim_source = Table.TransformColumnTypes(LoadCsv("dim_source"),
    {{"source_id", type text}, {"publisher", type text}, {"title", type text}, {"url", type text}, {"unit", type text},
     {"fact_class", type text}, {"bytes", Int64.Type}, {"sha256", type text}, {"status", type text}});

shared dim_metric = Table.TransformColumnTypes(LoadCsv("dim_metric"),
    {{"metric_code", type text}, {"source_id", type text}, {"name_en", type text}, {"name_az", type text}, {"unit", type text},
     {"measure_type", type text}, {"parent_metric_code", type text}, {"source_column", type text}, {"perspective", type text},
     {"additive_over_time", Int64.Type}});

shared dim_date = let
        T = Table.TransformColumnTypes(LoadCsv("dim_date"), {{"period", type text}, {"year", Int64.Type}, {"month", Int64.Type}, {"quarter", Int64.Type}, {"month_start", type date}}),
        AddLabel = Table.AddColumn(T, "month_label_az", each Text.From([year]) & "-" & Text.PadStart(Text.From([month]), 2, "0"), type text)
    in AddLabel;

shared dim_size_class = Table.TransformColumnTypes(LoadCsv("dim_size_class"), {{"size_class", type text}, {"label_az", type text}, {"label_en", type text}, {"sort", Int64.Type}});
shared dim_geo = Table.TransformColumnTypes(LoadCsv("dim_geo"), {{"geo_code", type text}, {"name_az", type text}, {"name_en", type text}, {"geo_level", type text}, {"parent_geo_code", type text}, {"source_row", Int64.Type}});
shared dim_activity = Table.TransformColumnTypes(LoadCsv("dim_activity"), {{"activity_code", type text}, {"name_az", type text}, {"name_en", type text}, {"activity_level", type text}, {"parent_activity_code", type text}, {"source_row", Int64.Type}});
shared dim_ownership = Table.TransformColumnTypes(LoadCsv("dim_ownership"), {{"ownership_code", type text}, {"name_en", type text}, {"parent_ownership_code", type text}});

shared fact_sme_size_legal = Table.TransformColumnTypes(LoadCsv("fact_sme_size_legal"),
    {{"source_id", type text}, {"year", Int64.Type}, {"size_class", type text}, {"legal_form", type text}, {"entity_count", type number},
     {"is_subtotal", Int64.Type}, {"na_flag", Int64.Type}, {"source_cell", type text}});
shared fact_sme_region = Table.TransformColumnTypes(LoadCsv("fact_sme_region"),
    {{"source_id", type text}, {"year", Int64.Type}, {"geo_code", type text}, {"size_class", type text}, {"entity_count", type number},
     {"na_flag", Int64.Type}, {"is_subtotal", Int64.Type}, {"source_cell", type text}});
shared fact_sme_activity = Table.TransformColumnTypes(LoadCsv("fact_sme_activity"),
    {{"source_id", type text}, {"year", Int64.Type}, {"activity_code", type text}, {"ownership_code", type text}, {"size_class", type text},
     {"entity_count", type number}, {"na_flag", Int64.Type}, {"source_cell", type text}});

// Monthly grain only (annual rows are kept in CSV for reconciliation, not loaded to the model to prevent double counting)
shared fact_payment_indicator = let
        T = Table.TransformColumnTypes(LoadCsv("fact_payment_indicator"),
            {{"source_id", type text}, {"grain", type text}, {"period", type text}, {"year", Int64.Type}, {"month", Int64.Type},
             {"metric_code", type text}, {"value", type number}, {"source_cell", type text}}),
        Monthly = Table.SelectRows(T, each [grain] = "month")
    in Monthly;

shared fact_kapital_ifrs = Table.TransformColumnTypes(LoadCsv("fact_kapital_ifrs"),
    {{"source_id", type text}, {"scope", type text}, {"fiscal_year", Int64.Type}, {"line_code", type text}, {"segment", type text},
     {"value_thousand_azn", type number}, {"statement", type text}, {"source_location", type text}, {"note", type text}});

shared fact_competitor_offer = Table.TransformColumnTypes(LoadCsv("fact_competitor_offer"),
    {{"provider", type text}, {"product", type text}, {"attribute_code", type text}, {"attribute_label", type text}, {"value", type text},
     {"value_az", type text}, {"unit", type text}, {"source_id", type text}, {"source_url", type text}, {"observation_type", type text}, {"observed_date", type date}});

// Hypothetical scenario – export from the Excel model sheet Calc_Scenario (rows transposed to months)
shared scenario_hypothetical = let
        Src = Excel.Workbook(File.Contents(Text.Replace(DataFolder, "data\normalized\", "model\SME_Merchant_Feasibility_36M_AZN.xlsx")), true),
        Calc = Src{[Item = "Calc_Scenario", Kind = "Sheet"]}[Data],
        Note = "Values computed by the workbook; label every visual HYPOTHETICAL"
    in Calc;
