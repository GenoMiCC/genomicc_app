from pathlib import Path
import json
import re
import yaml
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "GenoMiCC_Multiomics_Portal_Developer_Overview.docx"
BLUE = "1F4E78"
LIGHT_BLUE = "D9EAF7"
LIGHT_GREY = "E7E6E6"
PALE = "F4F7FA"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def margins(cell, top=50, start=70, bottom=50, end=70):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for tag, value in (
        ("top", top),
        ("start", start),
        ("bottom", bottom),
        ("end", end),
    ):
        node = tc_mar.find(qn(f"w:{tag}"))
        if node is None:
            node = OxmlElement(f"w:{tag}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tag = OxmlElement("w:tblHeader")
    tag.set(qn("w:val"), "true")
    tr_pr.append(tag)


def cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tag = OxmlElement("w:cantSplit")
    tr_pr.append(tag)


def set_repeat_table_header(tbl):
    repeat_header(tbl.rows[0])


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Page ")
    run.font.size = Pt(8)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)


def set_cell_text(cell, value, bold=False, color=None, size=7.6):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(str(value))
    r.bold = bold
    r.font.name = "Calibri"
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)


def table(doc, headers, rows, widths=None, font_size=7.4):
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tbl.autofit = False
    for i, h in enumerate(headers):
        set_cell_text(tbl.rows[0].cells[i], h, bold=True, color="FFFFFF", size=7.5)
        shade(tbl.rows[0].cells[i], BLUE)
        if widths:
            tbl.rows[0].cells[i].width = Inches(widths[i])
    set_repeat_table_header(tbl)
    for ridx, row in enumerate(rows):
        cells = tbl.add_row().cells
        cant_split(tbl.rows[-1])
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, size=font_size)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            margins(cells[i])
            if widths:
                cells[i].width = Inches(widths[i])
            if ridx % 2:
                shade(cells[i], PALE)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return tbl


def heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    return p


def para(doc, text="", style=None, bold_lead=None):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(4)
    if bold_lead and text.startswith(bold_lead):
        p.add_run(bold_lead).bold = True
        p.add_run(text[len(bold_lead) :])
    else:
        p.add_run(text)
    return p


def bullets(doc, items, checkbox=False):
    for item in items:
        p = doc.add_paragraph(style="List Bullet" if not checkbox else None)
        p.paragraph_format.space_after = Pt(1)
        p.add_run(("☐ " if checkbox else "") + item)


def callout(doc, title, text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = "Table Grid"
    shade(tbl.cell(0, 0), LIGHT_BLUE)
    p = tbl.cell(0, 0).paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.add_run(title + "  ").bold = True
    p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def page_break(doc):
    doc.add_page_break()


doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.68)
sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.72)
sec.right_margin = Inches(0.72)
sec.header_distance = Inches(0.25)
sec.footer_distance = Inches(0.25)

styles = doc.styles
styles["Normal"].font.name = "Calibri"
styles["Normal"].font.size = Pt(9)
styles["Normal"].paragraph_format.space_after = Pt(4)
styles["Title"].font.name = "Calibri Light"
styles["Title"].font.size = Pt(28)
styles["Title"].font.color.rgb = RGBColor.from_string(BLUE)
styles["Heading 1"].font.name = "Calibri Light"
styles["Heading 1"].font.size = Pt(17)
styles["Heading 1"].font.color.rgb = RGBColor.from_string(BLUE)
styles["Heading 1"].paragraph_format.space_before = Pt(6)
styles["Heading 1"].paragraph_format.space_after = Pt(5)
styles["Heading 2"].font.name = "Calibri"
styles["Heading 2"].font.size = Pt(12)
styles["Heading 2"].font.color.rgb = RGBColor.from_string(BLUE)
styles["Heading 2"].paragraph_format.space_before = Pt(5)
styles["Heading 2"].paragraph_format.space_after = Pt(3)
styles["Heading 3"].font.name = "Calibri"
styles["Heading 3"].font.size = Pt(10)
styles["Heading 3"].font.color.rgb = RGBColor.from_string(BLUE)
styles["List Bullet"].font.size = Pt(8.7)
for section in doc.sections:
    add_page_number(section.footer.paragraphs[0])

# Cover
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(100)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("GenoMiCC")
r.font.name = "Calibri Light"
r.font.size = Pt(34)
r.font.color.rgb = RGBColor.from_string(BLUE)
r.bold = True
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Multi-omics Portal\nDeveloper Overview")
r.font.name = "Calibri Light"
r.font.size = Pt(25)
r.font.color.rgb = RGBColor.from_string(BLUE)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(22)
r = p.add_run(
    "Implementation-based internal reference\nRepository state inspected 10 August 2026"
)
r.font.size = Pt(11)
r.font.color.rgb = RGBColor(80, 80, 80)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(110)
r = p.add_run(
    "Scope: current Streamlit pages, scientific functions, visualisations, storage, ingestion, examples, exports and tests"
)
r.font.size = Pt(9)
r.italic = True

page_break(doc)
heading(doc, "Quick orientation", 1)
callout(
    doc,
    "Purpose",
    "An internal, evidence-based map of what the current portal does, what its outputs mean, and what should be strengthened before real consortium data are used.",
)
heading(doc, "Document map", 2)
table(
    doc,
    ["Section", "Use"],
    [
        ("1–2", "Portal overview and every current page"),
        ("3–4", "Methods and concise interpretation examples"),
        ("5–7", "Scientific cautions, gaps and UX priorities"),
        ("8–10", "Code map, example files and storage structure"),
        ("11–12", "Upload and download behaviour"),
        ("13–15", "Architecture, performance and implementation caveats"),
        ("16–17", "Developer regression checklist and pre-real-data checklist"),
        ("18", "Glossary"),
    ],
    [1.0, 5.8],
)
heading(doc, "Status vocabulary", 2)
table(
    doc,
    ["Label", "Meaning"],
    [
        (
            "Implemented",
            "Available from the current UI and backed by current code/data.",
        ),
        (
            "Partial",
            "A useful subset exists, but important analysis, input or export behaviour is absent.",
        ),
        (
            "Demo only",
            "Runs on synthetic/example content and should not be treated as validated production analysis.",
        ),
        (
            "Placeholder",
            "UI/data slot exists but substantive analysis is not yet available.",
        ),
        (
            "Missing",
            "Requested or scientifically relevant capability is not implemented.",
        ),
    ],
    [1.1, 5.7],
)
heading(doc, "Top five actions", 2)
bullets(
    doc,
    [
        "Implement valid blocked/repeated-measures inference, including PERMANOVA and dispersion diagnostics where advertised.",
        "Replace seeded differential-abundance and synthetic chemical fingerprints with validated data-driven methods.",
        "Make dataset capabilities, provenance and example-data status dynamic rather than P1/hard-coded.",
        "Standardise exports: results, parameters, matrices, networks and publication-quality figures from one download area.",
        "Harden temporary-upload lifecycle, validation state, missing-data policy and cleanup before real-data use.",
    ],
)

# 1 overview
page_break(doc)
heading(doc, "1. Application overview", 1)
table(
    doc,
    ["Topic", "Current implementation"],
    [
        (
            "Purpose",
            "Interactive exploration of processed microbiome, metabolomics and drug-response datasets, with selected cross-omics and candidate-validation workflows.",
        ),
        (
            "Main use case",
            "Hypothesis generation around how drugs perturb microbial communities and metabolites, and prioritisation of candidate organisms, genes and evidence.",
        ),
        (
            "Processed inputs",
            "Sample metadata; microbial abundance/taxonomy; metabolite abundance/annotations; drug metadata and response tables; candidate genes/evidence; selected assay tables. P2–P8 also expose preview-only processed modalities.",
        ),
        (
            "Intended users",
            "Consortium scientists and developers working with processed, analysis-ready matrices and metadata.",
        ),
        (
            "Prototype limits",
            "P1-centric analyses; synthetic demonstrations; small sample sizes; limited repeated-measures/compositional modelling; uneven exports; placeholder validation datasets. Raw FASTQ, mzML, mzXML and vendor RAW processing is not supported.",
        ),
    ],
    [1.35, 5.45],
)
heading(doc, "Current sidebar navigation", 2)
table(
    doc,
    ["Order", "Page title", "File"],
    [
        ("1", "App", "pages/0_App.py"),
        ("2", "Overview", "pages/1_Overview.py"),
        ("3", "Microbiome", "pages/2_Microbiome.py"),
        ("4", "Metabolomics", "pages/3_Metabolomics.py"),
        ("5", "Treatment Effects", "pages/4_Treatment_Effects.py"),
        ("6", "Drug Response Integration", "pages/5_Drug_Response_Integration.py"),
        ("7", "Multi-Omics Integration", "pages/6_Multi_Omics_Integration.py"),
        ("8", "Data Explorer", "pages/7_Data_Explorer.py"),
        ("9", "Upload & Explore", "pages/8_Upload_And_Explore.py"),
    ],
    [0.5, 2.1, 4.2],
)
para(
    doc,
    "Navigation is declared centrally in app.py. Major scientific pages use internal analysis selectors so individual tests are not separate sidebar pages.",
)

# 2 pages
page_break(doc)
heading(doc, "2. Page-by-page summary", 1)
page_rows = [
    (
        "App",
        "Landing page and portal orientation.",
        "Hero/content cards, workflow guidance.",
        "No statistical analysis. Implemented.",
        "None; uses discovered portal context.",
        "Links/orientation; no data export.",
        "High: show live capability/provenance summary. Useful later: recent datasets.",
    ),
    (
        "Overview",
        "Portfolio view of consortium projects/datasets.",
        "Metric cards, project cards/status and modality summaries.",
        "Descriptive inventory only. Partial: several statuses are hard-coded/P1-focused.",
        "Discovered dataset metadata plus page constants.",
        "On-screen overview; no complete inventory export.",
        "High: compute statuses from metadata. Useful later: comparison and quality indicators.",
    ),
    (
        "Microbiome",
        "Community diversity, ordination, composition and abundance exploration.",
        "Alpha-diversity paired plot; PCA/PCoA; stacked taxonomy; differential plot/table.",
        "Shannon, Simpson, observed taxa; paired t/Wilcoxon; BH FDR; PCA; Bray–Curtis/Jaccard PCoA. Differential abundance is seeded demo. PERMANOVA/PERMDISP are explanatory text only.",
        "Microbiome abundance + sample metadata; taxonomy for composition. Temporary compatible uploads accepted.",
        "Plotly figures, diversity/statistics tables, ordination scores/distances and selected CSV/figure downloads.",
        "High: real DA and blocked PERMANOVA/PERMDISP. High: compositional methods. Useful later: rarefaction/prevalence filters.",
    ),
    (
        "Metabolomics",
        "Ordination, differential metabolites, clustering and annotation enrichment.",
        "PCA/PCoA, volcano, clustered heatmaps, enrichment plots/tables.",
        "PCA/Bray PCoA; paired differential testing; BH FDR; hierarchical clustering; hypergeometric HMDB-category enrichment. Implemented/partial; annotation-dependent.",
        "Metabolomics abundance + sample metadata; annotations for enrichment. Compatible uploads accepted.",
        "Scores/results/enrichment tables and figures; secondary heatmaps have uneven download coverage.",
        "High: explicit missing-value/normalisation policy. High: repeated-measures model. Useful later: annotation confidence filters.",
    ),
    (
        "Treatment Effects",
        "Drug-versus-control microbial effects and donor variability.",
        "Delta-diversity, distance distributions, ranks, donor/strain comparisons.",
        "Matched drug–DMSO comparisons; Mann–Whitney exploratory test; Spearman associations; Bray–Curtis; donor variability. Implemented for packaged P1 structure; uploads not enabled.",
        "P1 sample metadata, microbial matrix, drug/strain tables; exact donor/experiment/time/concentration matching.",
        "Interactive plots and selected result CSV/figure exports.",
        "High: expose matching diagnostics and repeated-measures model. High: configurable control. Useful later: uncertainty intervals.",
    ),
    (
        "Drug Response Integration",
        "Relate chemical similarity, community response, metabolites and candidate mechanism evidence.",
        "Similarity matrices, clustering, Sankey/network, candidate tables, time-course/evidence views.",
        "Synthetic fingerprint Tanimoto; response similarity; Mantel-style label permutation; clustering; parent/metabolite and species/metabolite correlations; gene/evidence ranking. Mixed Implemented, Demo only and Placeholder.",
        "P1 drug, strain, metabolomics, microbiome, annotations, genes, evidence and assay tables.",
        "Figures, CSV matrices/tables, GraphML for networks, parameters in selected exports.",
        "High: real chemical structures/fingerprints and multiplicity-aware permutations. High: distinguish evidence tiers. Useful later: one-click drug report.",
    ),
    (
        "Multi-Omics Integration",
        "Cross-omics association analysis on matched samples.",
        "Correlation heatmap and thresholded network.",
        "Top-variable feature selection; Spearman correlation; BH FDR. Implemented but exploratory and zero-fill/complete-case choices need clearer control.",
        "Matched microbiome + metabolomics matrices and sample IDs. Compatible combined uploads accepted.",
        "Correlation/FDR tables, heatmap/network and selected CSV/GraphML downloads.",
        "High: matching/QC panel and covariate-aware models. High: feature filtering. Useful later: linked selections.",
    ),
    (
        "Data Explorer",
        "Discover datasets and inspect metadata/files without running analyses.",
        "Filter controls, metadata summary, tabular preview (first 100 rows).",
        "No inferential tests. Implemented discovery/preview; broad formats depend on loaders.",
        "file_storage project/dataset folders with metadata YAML and supported data files.",
        "Metadata/file previews and source file download where offered.",
        "High: capability indicators and schema diagnostics. Useful later: cross-project comparison and search.",
    ),
    (
        "Upload & Explore",
        "Validate a temporary processed dataset and route it to compatible existing pages.",
        "Upload forms, validation/error panels, template downloads and capability guidance.",
        "Schema/file validation only; no scientific test here. Implemented for microbiome, metabolomics or combined processed data; temporary and session-scoped.",
        "CSV/TSV/Parquet plus minimal metadata; required abundance and sample metadata files; optional taxonomy/annotations.",
        "Validation status; temporary dataset reference; compatible-page routing. No persistent catalogue registration or validation-report download.",
        "High: cleanup/lifetime controls and downloadable report. High: show sample intersection. Useful later: resumable upload.",
    ),
]
table(
    doc,
    [
        "Page",
        "Purpose",
        "Visuals",
        "Analyses/status",
        "Required input",
        "Outputs",
        "Possible improvements",
    ],
    page_rows,
    [0.65, 0.85, 1.0, 1.35, 1.15, 0.9, 1.1],
    font_size=6.8,
)
callout(
    doc,
    "Accuracy note",
    "The Microbiome page discusses PERMANOVA and PERMDISP, but the current code does not calculate either test. They are therefore not listed as available inferential outputs.",
)

# 3 methods
heading(doc, "3. Statistical and analytical methods", 1)
methods = [
    (
        "Shannon diversity",
        "Alpha diversity combining richness and evenness. Higher values indicate a community spread more evenly across more taxa; lower values indicate fewer or more dominant taxa. Change versus control is a within-pair difference, not an absolute quality score. Sensitive to depth, filtering and zero handling.",
    ),
    (
        "Simpson diversity",
        "Alpha diversity weighted toward dominant taxa. Higher diversity here means less dominance under the implemented index convention. It can be less sensitive to rare taxa than Shannon. Compare only data processed consistently.",
    ),
    (
        "Observed taxa",
        "A simple count of taxa with non-zero abundance. Higher counts mean more detected taxa, not necessarily a healthier community. Strongly affected by sequencing depth, thresholds and contamination.",
    ),
    (
        "Paired t-test",
        "Tests whether the mean within-pair change is zero. A small p-value indicates evidence against no mean change; the sign/magnitude of the paired difference gives direction/effect. Requires correctly matched pairs and approximately normal differences; small n makes this hard to assess.",
    ),
    (
        "Wilcoxon signed-rank",
        "Non-parametric paired test of whether paired differences are centred around zero. It is useful when normality is doubtful, although it assumes a reasonably symmetric difference distribution. It tests ranks and should be reported with n and an effect summary.",
    ),
    (
        "Mann–Whitney U",
        "Compares rank distributions between two independent groups. It is used exploratorily in the drug/community comparison. It does not account for repeated donors or matched experiments, so independence must not be assumed when the design is clustered.",
    ),
    (
        "Benjamini–Hochberg FDR",
        "Adjusts a family of p-values to control the expected proportion of false discoveries among rejected hypotheses. An FDR/q-value threshold is not the probability that a specific result is false. The family definition and threshold must be reported.",
    ),
    (
        "Bray–Curtis dissimilarity",
        "Abundance-based community dissimilarity: 0 means identical composition; values approaching 1 mean increasingly different composition. It summarises multivariate response, not which taxa caused it. Results depend on normalisation and zeros.",
    ),
    (
        "Jaccard distance",
        "Presence/absence dissimilarity that focuses on shared versus unshared detected features. It ignores abundance magnitude and is sensitive to detection thresholds. Use when presence/absence is scientifically meaningful.",
    ),
    (
        "PCA",
        "Projects features onto orthogonal directions of maximum variance. The implementation uses log1p values without standard scaling, so high-variance features can dominate. Separation is descriptive and is not itself a significance test.",
    ),
    (
        "PCoA",
        "Projects a distance matrix into a small number of axes for visualisation. Points close together have more similar profiles under the chosen distance. PCoA is not a significance test; the manual implementation does not report explained variance and negative eigenvalues need care.",
    ),
    (
        "Spearman correlation",
        "Measures monotonic association using ranks. Positive rho means variables tend to rise together; negative rho means one tends to fall as the other rises. Correlation does not establish causation or production, and confounding/repeated measures can inflate evidence.",
    ),
    (
        "Pearson correlation",
        "Measures linear association and is used as a response-similarity option. Values near +1/−1 indicate strong positive/negative linear relationship. Outliers, non-linearity and limited observations can be misleading.",
    ),
    (
        "Cosine similarity/distance",
        "Compares the angle between response vectors, emphasising pattern rather than absolute magnitude. Similar direction gives high similarity. Zero vectors and scaling choices require care.",
    ),
    (
        "Tanimoto similarity",
        "Compares overlap between binary chemical fingerprints. Values near 1 indicate more shared fingerprint bits, not identical biology. Current fingerprints are synthetic demo features, so current Tanimoto results are not chemical evidence.",
    ),
    (
        "Mantel-style permutation",
        "Assesses association between two pairwise similarity/distance matrices by permuting labels and recomputing a matrix correlation. The current implementation is a simple label-permutation procedure (199 permutations), not a full design-aware test. Non-independent pairs and blocking require careful permutation schemes.",
    ),
    (
        "Differential features",
        "Computes paired log2(x+1) differences, paired t-test p-values and BH FDR for metabolite features. Positive/negative effect indicates direction under the selected contrast. Pseudocount, scale, pairing and multiple testing determine interpretation; microbiome differential abundance is demo-only seeded output.",
    ),
    (
        "Hypergeometric enrichment",
        "Tests whether selected metabolites contain more members of an annotation category than expected from the annotated background. Significance depends strongly on annotation coverage and the defined universe. The displayed enrichment score is selected/category coverage, not a conventional fold-enrichment ratio.",
    ),
    (
        "Hierarchical clustering",
        "Builds a tree by successively joining similar profiles; clusters describe pattern similarity, not biological mechanism. Correlation, cosine or Euclidean distances are selectable; Ward linkage is constrained to Euclidean. The current cluster cut is fixed at four groups.",
    ),
    (
        "Species–metabolite association",
        "Ranks species/metabolite pairs with Spearman rho, p-values and BH FDR. A significant association supports a candidate relationship but does not prove production or consumption. Shared treatment, donor and compositional effects are plausible confounders.",
    ),
    (
        "Candidate-gene homology/ranking",
        "Combines supplied candidate gene annotations/homology and evidence fields into a ranked table. Sequence similarity supports a functional hypothesis but does not demonstrate expression, substrate specificity or enzyme activity. Wet-lab validation is required.",
    ),
]
table(
    doc,
    ["Method", "Meaning, interpretation and cautions"],
    methods,
    [1.35, 5.45],
    font_size=7.25,
)
heading(doc, "Methods mentioned but not computed", 2)
table(
    doc,
    ["Method", "Current status", "Why it matters"],
    [
        (
            "PERMANOVA",
            "Missing (explanatory UI text only)",
            "Would test whether multivariate centroids differ; donor/blocking-aware permutations are important.",
        ),
        (
            "PERMDISP",
            "Missing (explanatory UI text only)",
            "Would test dispersion differences that can confound PERMANOVA interpretation.",
        ),
        (
            "UniFrac",
            "Placeholder",
            "Requires a valid phylogeny and compatible taxon representation; no current computation.",
        ),
    ],
    [1.2, 2.0, 3.6],
)

# 4-7
page_break(doc)
heading(doc, "4. Interpretation examples", 1)
table(
    doc,
    ["Example result", "Appropriate short interpretation"],
    [
        (
            "Shannon Δ = −0.35; paired p = 0.03",
            "The treatment is associated with lower within-sample diversity than matched control in this dataset. Report pair count and FDR where multiple contrasts are tested; do not call the reduction beneficial or harmful without context.",
        ),
        (
            "Bray–Curtis = 0.78",
            "The two profiles are compositionally dissimilar under the current preprocessing. The value does not identify responsible taxa or establish significance.",
        ),
        (
            "PCoA groups appear separated",
            "Profiles differ visually along displayed distance axes. A design-aware multivariate test and dispersion assessment would be needed before claiming group separation.",
        ),
        (
            "Metabolite effect = +1.1; FDR = 0.02",
            "The feature is higher under the selected treatment contrast on the implemented log2(x+1) scale and remains supported after multiplicity correction. Identity and annotation confidence still require verification.",
        ),
        (
            "Spearman ρ = 0.72; FDR = 0.01",
            "Higher abundance of Species A is associated with higher abundance of Metabolite X. This prioritises an associated organism but does not establish that it produces the metabolite.",
        ),
        (
            "Tanimoto = 0.80",
            "The two compounds have high fingerprint overlap only if fingerprints are chemically valid. In the current demo, synthetic fingerprints prevent a chemical conclusion.",
        ),
        (
            "Enrichment FDR = 0.04",
            "The selected metabolite list contains more members of the annotated category than expected from the chosen background. The result depends on annotation coverage and universe definition.",
        ),
        (
            "Candidate gene ranked first",
            "This gene has the strongest combined supplied evidence under the implemented ranking. It remains a hypothesis until expression, biochemical activity and substrate specificity are validated.",
        ),
    ],
    [2.0, 4.8],
)
callout(
    doc,
    "Demo-data rule",
    "Never phrase synthetic/example outputs as biological discoveries. Examples demonstrate application behaviour only.",
)

heading(doc, "5. Scientific limitations and current gaps", 1)
table(
    doc,
    ["Issue", "Why it matters", "Status", "Recommended improvement"],
    [
        (
            "Compositional microbiome data",
            "Relative abundances induce dependencies and zeros.",
            "Current diversity/distances; DA demo only.",
            "Add prevalence filtering and validated compositional DA/sensitivity analysis.",
        ),
        (
            "Repeated measures/blocking",
            "Donor and experiment clustering violate independence.",
            "Matching exists; most inference is simple paired/rank testing.",
            "Mixed models or design-aware permutation tests with explicit block diagnostics.",
        ),
        (
            "PERMANOVA/PERMDISP",
            "Visual ordination alone cannot establish group effects.",
            "Missing; text only.",
            "Implement together with restricted permutations and report n/effect/test settings.",
        ),
        (
            "Drug-pair non-independence",
            "Pairwise matrix entries share drugs.",
            "Simple Mantel-style permutation.",
            "Use valid label permutations and sensitivity checks.",
        ),
        (
            "Chemical similarity",
            "Structure evidence affects mechanistic inference.",
            "Synthetic fingerprints; Demo only.",
            "Use curated structures and a documented fingerprint algorithm.",
        ),
        (
            "Small samples",
            "P-values/effects can be unstable and underpowered.",
            "Example data are small.",
            "Always display n, intervals and stability/sensitivity results.",
        ),
        (
            "Annotation/pathway confidence",
            "Enrichment inherits ambiguous IDs and incomplete coverage.",
            "Annotation-dependent; simplified categories.",
            "Track ID provenance, confidence and explicit background universe.",
        ),
        (
            "Candidate biotransformation",
            "Association/homology do not prove metabolism.",
            "Hypothesis-ranking workflow.",
            "Separate evidence tiers and require orthogonal assay confirmation.",
        ),
        (
            "Cross-project integration",
            "Batch and identifier mismatches can dominate signal.",
            "P1-centric; previews elsewhere.",
            "Harmonisation contract, batch diagnostics and matched identifier map.",
        ),
        (
            "Missing data",
            "Zero filling can create artificial similarity/correlation.",
            "Policy is inconsistent/implicit.",
            "Expose missingness, distinguish zero from missing and support sensitivity analysis.",
        ),
    ],
    [1.25, 1.75, 1.3, 2.5],
    font_size=7.1,
)

heading(doc, "6. Important things users should know", 1)
bullets(
    doc,
    [
        "Processed data only: no FASTQ, mzML, mzXML or vendor RAW processing.",
        "Associations are hypothesis-generating; species–metabolite and drug–metabolite correlations are not causal evidence.",
        "Matching matters: drug/control comparisons rely on exact donor, experiment, time and concentration fields.",
        "Annotation quality and the chosen background govern HMDB/category enrichment.",
        "Small sample counts make estimates unstable; inspect n and effect magnitude, not p-values alone.",
        "BH FDR controls an expected discovery proportion across a defined test family; it does not validate feature identity.",
        "Cross-project integration is only defensible when sample/subject identifiers, processing and batches can be harmonised.",
        "Every distributed file whose basename starts with example_ is synthetic/demo content.",
    ],
)

heading(doc, "7. Potential UX improvements", 1)
table(
    doc,
    ["Rank", "Improvement", "Practical value"],
    [
        (
            "High-value / easy",
            "Consistent ‘How to read this plot’ expanders, tooltips, empty states and sample-N cards.",
            "Reduces interpretation errors for non-specialists.",
        ),
        (
            "High-value / easy",
            "Dynamic dataset capability badges and visible example/provenance labels.",
            "Prevents selecting analyses unsupported by the loaded files.",
        ),
        (
            "High-value / easy",
            "Consistent download panel with meaningful filenames and parameters.",
            "Makes analyses reproducible and easier to share.",
        ),
        (
            "High-value / more work",
            "Guided biological-question workflow plus pre-analysis data-quality summary.",
            "Moves users from question → compatible analysis → cautions.",
        ),
        (
            "High-value / more work",
            "One-click selected-drug report with evidence-strength visualisation.",
            "Consolidates fragmented candidate evidence.",
        ),
        (
            "High-value / more work",
            "Linked selections between heatmaps, networks and tables; dataset comparison.",
            "Supports interactive hypothesis tracing.",
        ),
        (
            "Nice to have",
            "Analysis search, breadcrumbs, favourite/recent datasets and a dedicated help/glossary page.",
            "Improves navigation as capabilities grow.",
        ),
        (
            "Nice to have",
            "Publication-ready figure export and generated methods/results report.",
            "Reduces manual reformatting; depends on robust parameter capture.",
        ),
    ],
    [1.2, 3.0, 2.6],
)

# 8 files
page_break(doc)
heading(doc, "8. Files and directories to know", 1)
file_rows = [
    (
        "app.py",
        "App configuration and page/navigation registration.",
        "Change navigation/page labels or global shell.",
        "st.Page/st.navigation setup, PROJECT_NAME.",
    ),
    (
        "pages/0_App.py",
        "Landing page.",
        "Change introduction/workflow links.",
        "Page rendering.",
    ),
    (
        "pages/1_Overview.py",
        "Project/dataset overview.",
        "Change portfolio summaries/status UI.",
        "Discovery, summary cards.",
    ),
    (
        "pages/2_Microbiome.py",
        "Microbiome analysis orchestration.",
        "Add/select microbiome workflows and downloads.",
        "Diversity, ordination, composition, demo DA calls.",
    ),
    (
        "pages/3_Metabolomics.py",
        "Metabolomics analysis orchestration.",
        "Change ordination, differential, clustering, enrichment UI.",
        "Analysis selectors and exports.",
    ),
    (
        "pages/4_Treatment_Effects.py",
        "Treatment/community response workflows.",
        "Change drug-control matching and donor/strain views.",
        "Drug microbiome and variability calls.",
    ),
    (
        "pages/5_Drug_Response_Integration.py",
        "Drug similarity and mechanistic evidence workflows.",
        "Add drug/candidate analysis or evidence views.",
        "Similarity, clustering, Sankey/network, validation.",
    ),
    (
        "pages/6_Multi_Omics_Integration.py",
        "Matched cross-omics workflow.",
        "Change feature selection, filtering or cross-omics downloads.",
        "Correlation/FDR/network orchestration.",
    ),
    (
        "pages/7_Data_Explorer.py",
        "Dataset discovery/preview.",
        "Change filters, previews and source downloads.",
        "Discovery/loaders, 100-row preview.",
    ),
    (
        "pages/8_Upload_And_Explore.py",
        "Temporary upload UI and routing.",
        "Change required/optional inputs or validation feedback.",
        "Validation, session state, temp dataset reference.",
    ),
    (
        "src/analysis/*.py",
        "Streamlit-independent scientific functions.",
        "Add or validate statistical methods.",
        "diversity, ordination, differential, enrichment, drug similarity/microbiome/clustering, multiomics, candidates and validation.",
    ),
    (
        "src/visualization/*.py",
        "Plotly/network figure builders.",
        "Add a plot or standardise visual encodings.",
        "Microbiome, metabolomics, drug response, mechanism, network and validation plots.",
    ),
    (
        "src/data/discovery.py",
        "Scans project/dataset folders and YAML.",
        "Change dataset discovery or metadata model.",
        "Dataset inventory/discovery.",
    ),
    (
        "src/data/loaders.py; queries.py",
        "Loads processed tables and query views.",
        "Support formats, loading rules or DuckDB access.",
        "Cached loads, normalisation/query helpers.",
    ),
    (
        "src/data/ingestion.py; schemas.py",
        "Upload validation, schemas and temp storage.",
        "Change upload requirements, columns or new omics types.",
        "ValidationResult, dataset-type contracts, raw-file rejection.",
    ),
    (
        "src/components/*.py",
        "Reusable cards, selectors, filters, placeholders and downloads.",
        "Change shared UI/download behaviour.",
        "Dataset selector and export controls.",
    ),
    (
        "src/services/exports.py",
        "CSV/figure/network/parameter export helpers.",
        "Add or standardise download formats.",
        "CSV, Plotly HTML/static image, GraphML, YAML/JSON.",
    ),
    (
        "src/config.py",
        "Paths, labels and app-wide configuration.",
        "Change storage paths or shared constants.",
        "Repository/storage configuration.",
    ),
    (
        "file_storage/P*/...",
        "Packaged project datasets and dataset metadata.",
        "Replace examples, add project datasets or change metadata.",
        "Metadata YAML and processed data files.",
    ),
    (
        "metadata/example_projects.csv",
        "Synthetic project catalogue.",
        "Replace/update project-level metadata.",
        "Project labels/descriptions.",
    ),
    (
        "templates/example_*.csv",
        "Downloadable upload templates.",
        "Change input schema/user templates.",
        "Required column examples.",
    ),
    (
        "src/data/demo_data.py",
        "Synthetic/demo generation helpers.",
        "Change generated demo data only.",
        "Demo data construction.",
    ),
    (
        "tests/*.py",
        "37 automated checks across analysis, exports, storage and uploads.",
        "Extend whenever implementation/schema changes.",
        "Analysis, response extension, exports, storage ingestion, upload workflow.",
    ),
    (
        "requirements.txt",
        "Runtime/test dependencies.",
        "Pin/add packages; static export needs Kaleido but it is not listed.",
        "Streamlit, pandas, NumPy, SciPy, sklearn, statsmodels, scikit-bio, Plotly, DuckDB, PyArrow, NetworkX, pytest, YAML.",
    ),
    (
        "README.md",
        "Repository usage overview.",
        "Keep user/setup instructions aligned with code.",
        "Setup/run/storage guidance.",
    ),
]
table(
    doc,
    ["File / directory", "Purpose", "When to modify", "Important contents"],
    file_rows,
    [1.45, 1.65, 1.75, 1.95],
    font_size=6.9,
)
heading(doc, "Common change map", 2)
table(
    doc,
    ["Change", "Primary locations"],
    [
        (
            "New analysis",
            "src/analysis/<topic>.py → relevant page selector → tests → exports/cautions.",
        ),
        (
            "New plot",
            "src/visualization/<topic>_plots.py → relevant page → export helper/test.",
        ),
        (
            "New omics type",
            "schemas.py + ingestion.py + loaders/queries + discovery metadata + explorer/upload UI + tests.",
        ),
        (
            "Upload requirements/input schema",
            "src/data/schemas.py and ingestion.py; templates; Upload & Explore; tests.",
        ),
        (
            "Replace example with real data",
            "Matching file_storage dataset folder + dataset metadata YAML; preserve/explicitly update declared filenames and schema.",
        ),
        (
            "Project metadata",
            "Dataset YAML and metadata/example_projects.csv or its real replacement.",
        ),
        (
            "New Streamlit page/navigation",
            "New pages/<N_Name>.py plus app.py; keep capitalised page title.",
        ),
        (
            "Downloads",
            "src/services/exports.py, src/components/downloads.py and the relevant page.",
        ),
    ],
    [2.0, 4.8],
)

# 9 examples dynamic
heading(doc, "9. Example files to replace later", 1)
para(
    doc,
    "All paths below are distributed files whose basename begins with example_. They are synthetic/demo content, including templates; retain copies before replacement.",
)


def infer_purpose(name):
    s = name.replace("example_", "").replace("_", " ")
    s = re.sub(r"\.(csv|parquet|ya?ml)$", "", s)
    return s.capitalize()


examples = sorted(
    [
        p
        for p in ROOT.rglob("example_*")
        if p.is_file()
        and not any(
            x in p.parts for x in (".git", ".venv", "__pycache__", ".pytest_cache")
        )
    ]
)
example_rows = []
for p in examples:
    rel = p.relative_to(ROOT).as_posix()
    project = next(
        (part for part in p.parts if re.fullmatch(r"P[1-8]", part)),
        "Portal template/catalogue",
    )
    purpose = infer_purpose(p.name)
    if p.suffix.lower() in (".yaml", ".yml"):
        replacement = (
            "Real dataset metadata YAML matching the implemented metadata contract"
        )
    elif "templates/" in rel:
        replacement = (
            "Keep as a user template; update to mirror the final real-data schema"
        )
    elif p.name == "example_projects.csv":
        replacement = "Curated consortium project catalogue"
    elif "sample_metadata" in p.name:
        replacement = "Real sample metadata with stable IDs, design and matching fields"
    elif "abundance" in p.name or "expression" in p.name:
        replacement = "Processed real feature-by-sample/sample-by-feature matrix matching the declared schema"
    elif any(k in p.name for k in ("annotation", "taxonomy", "metadata")):
        replacement = "Curated real annotation/metadata table with provenance"
    elif "animal" in p.name or "enzyme" in p.name:
        replacement = "Real assay/experimental measurements (current distributed file may be empty)"
    else:
        replacement = "Validated real project-specific processed table"
    example_rows.append((rel, purpose, replacement, project))
table(
    doc,
    ["Example file", "Purpose", "Real replacement", "Project"],
    example_rows,
    [2.55, 1.15, 2.45, 0.65],
    font_size=6.45,
)

# 10 storage + 11 upload
heading(doc, "10. Current file-storage structure", 1)
tree = """file_storage/
├── P1/example_drug_microbiome_dataset/
│   ├── example_dataset_metadata.yaml
│   ├── example_sample_metadata.csv
│   ├── example_microbiome_abundance.parquet
│   ├── example_taxonomy.csv
│   ├── example_metabolomics_abundance.parquet
│   ├── example_metabolite_annotations.csv
│   ├── example_drug_metadata.csv; example_single_strain_response.csv
│   ├── example_candidate_genes.csv; example_validation_evidence.csv
│   └── example_single_species_assay.csv; example_single_enzyme_assay.csv;
│       example_animals.csv; example_animal_measurements.csv
├── P2/example_spatial_crc_dataset/          [metadata, samples, spatial, transcriptomics]
├── P3/example_bacteria_organoid_dataset/    [metadata, samples, bacteria, drug screen, assay]
├── P4/example_metabolite_immune_dataset/    [metadata, samples, metabolomics, annotations, immune]
├── P5/example_pdo_signalling_dataset/       [metadata, samples, transcriptomics, phenotype, response]
├── P6/example_cell_plasticity_dataset/      [metadata, samples, microbiome, single-cell, epigenomics]
├── P7/example_translation_dataset/          [metadata, samples, RNA-seq, Ribo-seq, proteomics]
└── P8/example_organ_chip_dataset/            [metadata, samples, bacteria, response, imaging]"""
p = doc.add_paragraph()
r = p.add_run(tree)
r.font.name = "Consolas"
r.font.size = Pt(7.6)
para(
    doc,
    "P1 contains the richest analysis-ready demonstration. P2–P8 contain small synthetic examples primarily discoverable in Data Explorer; they are not equivalent to full page-level analytical support.",
)

heading(doc, "11. Upload workflow", 1)
table(
    doc,
    ["Step", "Current behaviour"],
    [
        (
            "1. Select dataset type",
            "Choose microbiome, metabolomics or combined processed data.",
        ),
        (
            "2. Upload files",
            "Use CSV, TSV or Parquet. Required: sample metadata plus the selected abundance matrix/matrices. Optional: taxonomy for microbiome; metabolite annotations for metabolomics. Raw FASTQ, mzML, mzXML and vendor RAW inputs are rejected.",
        ),
        (
            "3. Provide minimal metadata",
            "Enter the requested dataset identity/context fields in the form; the upload is not registered as a durable consortium dataset.",
        ),
        (
            "4. Validate",
            "The ingestion layer checks extensions, parseability, required files/columns, sample identifiers, matrix numeric content/orientation expectations, duplicate/missing identifiers and cross-file sample overlap. Exact messages depend on dataset type.",
        ),
        (
            "5. Review errors/warnings",
            "Errors block exploration; warnings expose recoverable quality/schema concerns. Template CSV files can be downloaded. A standalone validation-report download is missing.",
        ),
        (
            "6. Explore",
            "Validated files are written below a system temporary directory and a dataset reference is stored in Streamlit session state. Microbiome, Metabolomics and Multi-Omics pages can load compatible temporary data through the existing loaders; Treatment Effects and Drug Response Integration remain packaged-P1 workflows.",
        ),
    ],
    [1.2, 5.6],
    font_size=7.7,
)
callout(
    doc,
    "Temporary means temporary",
    "Uploads are session-oriented, are not added to file_storage, and have no explicit user-facing retention/cleanup guarantee. Validation results and dataset references in session state must be invalidated carefully when files change.",
)
heading(doc, "Core upload contracts", 2)
table(
    doc,
    ["Dataset type", "Required", "Optional", "Key matching rule"],
    [
        (
            "Microbiome",
            "Sample metadata; microbiome abundance",
            "Taxonomy",
            "Sample IDs must be present/unique and overlap the abundance matrix.",
        ),
        (
            "Metabolomics",
            "Sample metadata; metabolomics abundance",
            "Metabolite annotations",
            "Sample IDs must be present/unique and overlap the abundance matrix.",
        ),
        (
            "Combined",
            "Sample metadata; both abundance matrices",
            "Taxonomy; metabolite annotations",
            "A usable shared sample set is required for cross-omics analysis.",
        ),
    ],
    [1.2, 2.0, 1.7, 1.9],
)

# 12 downloads
heading(doc, "12. Download functionality", 1)
download_rows = [
    ("App / Overview", "No", "No", "No", "Not applicable", "Not applicable"),
    (
        "Microbiome — alpha diversity",
        "Yes (HTML; PNG/SVG if static export available)",
        "Yes (CSV)",
        "Partial",
        "No",
        "Not applicable",
    ),
    (
        "Microbiome — ordination",
        "Yes",
        "Yes (scores CSV)",
        "Partial",
        "Yes (distance CSV where exposed)",
        "Not applicable",
    ),
    ("Microbiome — composition", "Yes", "Partial", "No", "No", "Not applicable"),
    (
        "Microbiome — differential abundance",
        "Yes",
        "Yes (CSV)",
        "Partial",
        "No",
        "Not applicable",
    ),
    (
        "Metabolomics — ordination/differential",
        "Yes",
        "Yes (CSV)",
        "Partial",
        "Partial",
        "Not applicable",
    ),
    (
        "Metabolomics — heatmap/enrichment",
        "Partial (secondary heatmaps uneven)",
        "Yes/Partial",
        "Partial",
        "No",
        "Not applicable",
    ),
    ("Treatment Effects", "Yes", "Yes/Partial", "Partial", "Partial", "Not applicable"),
    (
        "Drug Response — similarity/clustering",
        "Yes",
        "Yes",
        "Partial (YAML/JSON in selected flows)",
        "Yes (CSV)",
        "Not applicable",
    ),
    (
        "Drug Response — networks/mechanism",
        "Yes/Partial",
        "Yes",
        "Partial",
        "Partial",
        "Yes (GraphML where network is exposed)",
    ),
    (
        "Multi-Omics Integration",
        "Yes",
        "Yes (CSV)",
        "Partial",
        "Yes/Partial",
        "Yes (GraphML)",
    ),
    (
        "Data Explorer",
        "Not applicable",
        "Partial/source file",
        "No",
        "Partial",
        "Not applicable",
    ),
    ("Upload & Explore", "No", "Templates only", "No", "No", "Not applicable"),
]
table(
    doc,
    ["Page / analysis", "Figure", "Result table", "Parameters", "Matrix", "Network"],
    download_rows,
    [1.55, 1.35, 1.2, 1.0, 0.9, 1.0],
    font_size=6.9,
)
para(
    doc,
    "Figure export: Plotly HTML is the dependable application-level export. PNG/SVG generation depends on Kaleido, which is not listed in requirements.txt; the Plotly toolbar may still offer client-side PNG. Major gaps are a validation report, consistent parameter manifests, PCoA variance metadata, secondary heatmap downloads and a consolidated selected-drug report.",
)

# 13 architecture / 14 perf / 15 know
heading(doc, "13. Architecture summary", 1)
table(
    doc,
    ["Layer", "Current responsibility", "Assessment"],
    [
        (
            "Streamlit UI",
            "app.py, pages, reusable components and session state.",
            "Major-page navigation is clean; page files still orchestrate filters, joins and some calculations.",
        ),
        (
            "Analysis/service",
            "src/analysis pure pandas/NumPy/SciPy/sklearn functions; src/services exports.",
            "Scientific analysis modules do not import Streamlit and are testable independently.",
        ),
        (
            "Data/query",
            "Discovery, loaders, ingestion, schemas and DuckDB/query helpers.",
            "Reasonably separated, but data-layer caching decorators couple some loader behaviour to Streamlit.",
        ),
        (
            "Processed datasets",
            "file_storage/P1–P8 metadata and processed tables; temporary uploads.",
            "P1 is functionally privileged; temporary session references are not durable storage.",
        ),
    ],
    [1.25, 2.8, 2.75],
)
para(
    doc,
    "Flow: Streamlit page → analysis/service function → data loading/query layer → processed dataset. Coupling hotspots include page-level joining/statistics, Streamlit caching in loaders, and session state used for filters, validation DataFrames and temporary dataset references. Repeated page patterns and export wiring remain partly duplicated.",
)

heading(doc, "14. Performance checklist and obvious risks", 1)
table(
    doc,
    ["Area", "Finding / risk"],
    [
        (
            "st.cache_data",
            "Used selectively for loading/computation; cache keys and uploaded/temp lifetimes need care to avoid stale results.",
        ),
        (
            "st.cache_resource",
            "Not a major architectural dependency; reserve for reusable connections/resources rather than data results.",
        ),
        (
            "DuckDB",
            "Available for query-layer work; useful for columnar scans, but not every page delegates joins/aggregations to it.",
        ),
        (
            "Parquet",
            "Used for main example abundance matrices and efficient loading; preserve column types and avoid unnecessary CSV conversion.",
        ),
        (
            "Plotly tables/figures",
            "Large heatmaps and tables can stress browser rendering; Data Explorer limits previews to 100 rows, but analysis figures still need feature limits.",
        ),
        (
            "Networks",
            "Thresholding exists, but there is no universal maximum node/edge safeguard; dense correlations can freeze interaction/export.",
        ),
        (
            "Repeated computation",
            "Changing display controls can rerun page scripts; ensure expensive statistics are cached independently from visual settings.",
        ),
        (
            "Dataset loading",
            "Avoid repeatedly loading all P1 tables and scanning every dataset; load only capabilities required by the selected analysis.",
        ),
    ],
    [1.4, 5.4],
)

heading(doc, "15. Things I should know", 1)
table(
    doc,
    ["Implementation detail", "Consequence"],
    [
        (
            "Control label is assumed to be DMSO in drug workflows.",
            "Real control naming must be mapped or made configurable.",
        ),
        (
            "Drug/control matching uses donor, experiment, time and concentration fields.",
            "Missing/inconsistent values silently reduce usable pairs unless diagnostics are shown.",
        ),
        (
            "P1 demo constants refer to 29 drugs and 4 donors.",
            "Do not present these as dynamic facts for another dataset.",
        ),
        (
            "Common thresholds include FDR 0.05/0.10, network |rho| 0.6 and candidate flow 0.3.",
            "Expose, record and validate thresholds rather than relying on defaults.",
        ),
        (
            "Multi-omics selects 20 high-variance features per omics in the page workflow.",
            "Results can change materially with feature-selection strategy.",
        ),
        (
            "Mantel-style analysis uses 199 permutations.",
            "Resolution is limited and the scheme is not block-aware.",
        ),
        (
            "Hierarchical clustering cuts four clusters; Ward requires Euclidean.",
            "Cluster count is not inferred and other distance/linkage combinations differ.",
        ),
        (
            "PCA uses log1p without feature standardisation.",
            "High-variance features dominate; document input scale.",
        ),
        (
            "Missing feature values may be filled with zero in alignment paths.",
            "Zero and unknown can be conflated.",
        ),
        (
            "PCoA is manually eigendecomposed and lacks explained-variance output.",
            "Negative eigenvalues/axis interpretation are not surfaced.",
        ),
        (
            "Differential abundance is seeded synthetic output.",
            "It must be replaced before scientific use.",
        ),
        (
            "Chemical fingerprints are synthetic.",
            "Tanimoto output is demonstrative, not chemistry.",
        ),
        (
            "Enrichment score is category coverage k/category size, not fold enrichment.",
            "Label it precisely to prevent overinterpretation.",
        ),
        (
            "Single-enzyme, animal and animal-measurement examples are empty; single-species has 12 demo rows.",
            "Those validation stages are Placeholder/Demo only.",
        ),
        (
            "Static PNG/SVG export requires Kaleido, absent from requirements.txt.",
            "HTML export is safer unless dependency/setup is added and tested.",
        ),
        (
            "Metadata YAML declares filenames and roles.",
            "Renaming data files requires synchronized YAML/reference changes.",
        ),
        (
            "Temporary upload directories have no explicit cleanup manager.",
            "Define expiry, deletion and stale-session behaviour before sensitive data.",
        ),
    ],
    [2.7, 4.1],
    font_size=7.0,
)

# 16 checklist
page_break(doc)
heading(doc, "16. Developer checklist: check every page", 1)
checks = {
    "General app": [
        "App starts without error",
        "Sidebar/navigation loads with capitalised page titles",
        "All nine pages open",
        "Example-data badge appears only for example datasets",
        "No broken links, missing plots or unexpected stack traces",
    ],
    "Data Explorer": [
        "Project and omics filters work",
        "Dataset selection and metadata display are correct",
        "File preview respects the selected file and row limit",
        "Source downloads have meaningful filenames",
    ],
    "Upload & Explore": [
        "Microbiome, metabolomics and combined uploads validate",
        "Unmatched samples and duplicate IDs are reported",
        "Optional taxonomy/annotation files work",
        "Raw-file formats are rejected clearly",
        "Only compatible analyses are enabled",
        "Temporary dataset changes invalidate stale validation/session state",
    ],
    "Microbiome": [
        "Shannon, Simpson and observed taxa compute",
        "Paired comparison uses true matched samples",
        "PCA and Bray/Jaccard PCoA render",
        "PERMANOVA/PERMDISP remain marked unavailable until computed",
        "Stacked taxonomy uses the intended rank",
        "Differential abundance remains clearly Demo only",
        "Tables, matrices and figures download correctly",
    ],
    "Metabolomics": [
        "PCA/PCoA runs on the selected data",
        "Differential metabolites use the intended contrast/pairs",
        "Volcano and heatmap agree with the result table",
        "HMDB/category enrichment uses the intended background",
        "All offered downloads open correctly",
    ],
    "Treatment / drug response": [
        "Drug versus DMSO matching is correct",
        "Single-strain/community comparison aligns drugs",
        "Tanimoto is labelled synthetic until real fingerprints exist",
        "Drug-pair Bray–Curtis and donor variability run",
        "Drug ranking matches displayed metrics",
    ],
    "Multi-omics": [
        "Shared samples are shown and correct",
        "Spearman/FDR values agree across table, heatmap and network",
        "FDR/edge filtering is recorded",
        "CSV, matrix and GraphML downloads open",
    ],
    "Candidate biotransformation": [
        "Parent drug versus metabolite workflow runs",
        "Metabolite versus microbiome response aligns units/samples",
        "Candidate ranking does not imply causality",
    ],
    "Candidate species / genes": [
        "Species–metabolite correlations and FDR run",
        "Ranked species/table/network agree",
        "Candidate genes and evidence status retain provenance",
    ],
    "Validation modules": [
        "Single-species view is visibly Demo only",
        "Enzyme assay is visibly Placeholder when empty",
        "Mouse/in-vivo views are visibly Placeholder when inputs are empty",
    ],
    "Downloads": [
        "Figures open in advertised formats",
        "CSV tables preserve identifiers",
        "Matrices are labelled/symmetric where expected",
        "GraphML imports successfully",
        "Parameter YAML/JSON records method and thresholds",
        "Filenames identify dataset, analysis and contrast",
    ],
    "Performance": [
        "Page does not repeatedly reload all datasets",
        "Filters respond reasonably",
        "Plots do not freeze the browser",
        "Networks remain manageable",
        "Display-only changes do not recompute expensive statistics",
    ],
    "Scientific sanity": [
        "Sample N is displayed",
        "FDR is displayed where appropriate",
        "Paired analyses use matched samples",
        "Correlation text is non-causal",
        "Missing inputs disable unsupported tests",
        "Example results are clearly synthetic",
    ],
}
for title, items in checks.items():
    heading(doc, title, 2)
    bullets(doc, items, checkbox=True)

# 17 pre-real
page_break(doc)
heading(doc, "17. Before replacing example data with real GenoMiCC data", 1)
pre = [
    "Confirm real sample IDs are stable, unique and consistent across files",
    "Confirm sample metadata structure and required columns",
    "Confirm project/group assignment and dataset metadata YAML",
    "Confirm control definitions and map the exact control label (currently DMSO)",
    "Confirm treatment names, drug identifiers and chemical-structure source",
    "Confirm donor/subject identifiers, experiment IDs, time and concentration units",
    "Confirm technical/biological replicate structure and intended aggregation",
    "Confirm abundance normalisation and whether values are counts, proportions or transformed",
    "Confirm taxonomy level, naming version and taxonomy table join key",
    "Confirm metabolite feature identifiers, annotation confidence and provenance",
    "Confirm HMDB mapping and define the enrichment background universe",
    "Confirm paired samples and inspect unmatched/excluded samples",
    "Confirm missing-value handling; distinguish zero, below detection and unknown",
    "Confirm accepted file formats, feature orientation and numeric columns",
    "Confirm batch variables and cross-project harmonisation strategy",
    "Confirm consent/governance permits temporary local processing",
    "Confirm export files contain no unintended identifiers",
    "Replace demo-only differential abundance and synthetic fingerprints before interpretation",
    "Set and record FDR, network, feature-selection and permutation parameters",
    "Back up example datasets before replacement",
    "Test one small real dataset first and run the complete developer checklist",
]
bullets(doc, pre, checkbox=True)
callout(
    doc,
    "Go/no-go",
    "Do not treat the portal as analysis-ready for real inference until matching diagnostics, missing-data policy, real chemical fingerprints, real differential abundance and appropriate repeated-measures testing have been resolved for the intended study design.",
)

# 18 glossary
heading(doc, "18. Compact glossary", 1)
glossary = [
    (
        "Alpha diversity",
        "Diversity within one sample; implemented as Shannon, Simpson and observed taxa.",
    ),
    (
        "Beta diversity",
        "Difference in community composition between samples, e.g., Bray–Curtis.",
    ),
    (
        "Bray–Curtis",
        "Abundance-based dissimilarity from 0 (same) toward 1 (different).",
    ),
    ("Jaccard", "Presence/absence distance based on shared detected features."),
    (
        "PCA",
        "Linear projection that shows directions of greatest variance in a feature matrix.",
    ),
    ("PCoA", "Projection of a chosen pairwise distance matrix."),
    (
        "PERMANOVA",
        "Permutation test for multivariate group centroids; discussed but not computed.",
    ),
    (
        "PERMDISP",
        "Permutation-based dispersion comparison; discussed but not computed.",
    ),
    (
        "FDR",
        "Expected false-discovery proportion among selected results after multiple testing.",
    ),
    (
        "Effect / fold change",
        "Magnitude and direction of a contrast; current differential effects use paired log2(x+1) differences.",
    ),
    ("Spearman rho", "Rank-based monotonic association from −1 to +1."),
    (
        "Tanimoto similarity",
        "Fingerprint overlap measure for compounds; current implementation uses synthetic fingerprints.",
    ),
    (
        "Differential abundance",
        "Testing features for systematic abundance differences between conditions; current microbiome output is demo-only.",
    ),
    (
        "Enrichment",
        "Over-representation of an annotation category in a selected feature list.",
    ),
    (
        "HMDB",
        "Human Metabolome Database identifier/annotation context used for metabolite categorisation.",
    ),
    ("GraphML", "Portable graph file format used for network export."),
    (
        "Matched/paired sample",
        "Measurements linked within the same donor/experimental unit across conditions.",
    ),
    (
        "Candidate biotransformation",
        "Hypothesised drug/metabolite conversion supported by associations/evidence, not proof of enzymatic activity.",
    ),
]
table(doc, ["Term", "Meaning in this portal"], glossary, [1.6, 5.2], font_size=7.4)

# Remove the spacer paragraph emitted after the final table so it cannot create
# an otherwise blank trailing page in Word/LibreOffice pagination.
last_p = doc.paragraphs[-1]._element
last_p.getparent().remove(last_p)

# Core properties and field updating.
doc.core_properties.title = "GenoMiCC Multi-omics Portal Developer Overview"
doc.core_properties.subject = "Implementation-based developer and scientific reference"
doc.core_properties.author = "GenoMiCC portal team"
settings = doc.settings._element
update = OxmlElement("w:updateFields")
update.set(qn("w:val"), "true")
settings.append(update)

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(OUT)
