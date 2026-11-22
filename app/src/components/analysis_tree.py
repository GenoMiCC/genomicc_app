"""Shared capability detection and compact analysis-tree rendering."""

from __future__ import annotations

import html
import streamlit.components.v1 as components

ANALYSIS_ORDER = [
    "Microbiome",
    "Metabolomics",
    "Multi-omics",
    "Treatment effects",
    "Mechanistic investigation",
    "Metadata / cohort",
]

ANALYSIS_THEMES = {
    "Microbiome": {
        "base": "#059669",
        "soft": "#ecfdf5",
        "leaf": "#f0fdf4",
        "border": "#a7f3d0",
        "text": "#065f46",
    },
    "Metabolomics": {
        "base": "#7c3aed",
        "soft": "#f5f3ff",
        "leaf": "#faf5ff",
        "border": "#ddd6fe",
        "text": "#5b21b6",
    },
    "Multi-omics": {
        "base": "#0891b2",
        "soft": "#ecfeff",
        "leaf": "#f0f9ff",
        "border": "#a5f3fc",
        "text": "#155e75",
    },
    "Treatment effects": {
        "base": "#ea580c",
        "soft": "#fff7ed",
        "leaf": "#fffbeb",
        "border": "#fed7aa",
        "text": "#9a3412",
    },
    "Mechanistic investigation": {
        "base": "#db2777",
        "soft": "#fdf2f8",
        "leaf": "#fff1f2",
        "border": "#fbcfe8",
        "text": "#9d174d",
    },
    "Metadata / cohort": {
        "base": "#3b82f6",
        "soft": "#eff6ff",
        "leaf": "#f8fafc",
        "border": "#bfdbfe",
        "text": "#1e3a8a",
    },
}

ANALYSIS_SCROLL_GROUP_THRESHOLD = 8
ANALYSIS_SCROLL_LEAF_THRESHOLD = 20


def analysis_items_from_roles(
    roles: set[str], sample_linked_roles: set[str] | None = None
) -> list[dict[str, str]]:
    """Return dynamic analysis leaves supported by the dataset roles.

    ``sample_linked_roles`` can be narrower than ``roles`` when an uploaded file
    is structurally valid but intentionally excluded from sample mapping.
    """
    linked = set(sample_linked_roles or roles)
    analyses: list[dict[str, str]] = []

    has_microbiome = bool({"microbiome", "amplicon", "wgs"} & linked)
    has_metabolomics = "metabolomics" in linked
    has_microbe_metabolite = "microbe_metabolite" in linked
    has_paired_metadata = bool({"sample_metadata", "clinical_metadata"} & roles)

    if has_microbiome:
        analyses.extend(
            [
                {
                    "Category": "Microbiome",
                    "Analysis": "Alpha diversity",
                    "Methods": "Shannon · Simpson",
                    "Visual": "box",
                },
                {
                    "Category": "Microbiome",
                    "Analysis": "Beta diversity",
                    "Methods": "Bray-Curtis · PCoA",
                    "Visual": "ordination",
                },
                {
                    "Category": "Microbiome",
                    "Analysis": "Composition",
                    "Methods": "Top taxa · groups",
                    "Visual": "bars",
                },
            ]
        )

    if has_metabolomics:
        analyses.extend(
            [
                {
                    "Category": "Metabolomics",
                    "Analysis": "Global structure",
                    "Methods": "PCA · PCoA",
                    "Visual": "ordination",
                },
                {
                    "Category": "Metabolomics",
                    "Analysis": "Differential metabolites",
                    "Methods": "Tests · FDR",
                    "Visual": "volcano",
                },
            ]
        )

    if has_metabolomics and "metabolite_annotations" in roles:
        analyses.append(
            {
                "Category": "Metabolomics",
                "Analysis": "Class enrichment",
                "Methods": "Category enrichment",
                "Visual": "dotplot",
            }
        )

    if has_microbiome and has_metabolomics:
        analyses.append(
            {
                "Category": "Multi-omics",
                "Analysis": "Microbe–metabolite",
                "Methods": "Pearson · Spearman · FDR",
                "Visual": "heatmap",
            }
        )

    if has_microbe_metabolite:
        analyses.append(
            {
                "Category": "Multi-omics",
                "Analysis": "Metabolite–Microbe Explorer",
                "Methods": "Planned · strain-metabolite",
                "Visual": "heatmap",
            }
        )

    if {"single_strain_response", "microbiome"} <= roles:
        analyses.append(
            {
                "Category": "Treatment effects",
                "Analysis": "Strain–community response",
                "Methods": "Correlation",
                "Visual": "scatter",
            }
        )

    if {"drug_metadata", "microbiome", "metabolomics"} <= roles:
        analyses.append(
            {
                "Category": "Treatment effects",
                "Analysis": "Drug similarity",
                "Methods": "Tanimoto · response",
                "Visual": "network",
            }
        )

    if {"drug_response", "drug_screen", "treatment_response"} & roles:
        analyses.append(
            {
                "Category": "Treatment effects",
                "Analysis": "Treatment response",
                "Methods": "Group comparison",
                "Visual": "scatter",
            }
        )

    if {"candidate_genes", "validation_evidence"} & roles:
        analyses.append(
            {
                "Category": "Mechanistic investigation",
                "Analysis": "Candidate mechanisms",
                "Methods": "Evidence matrix",
                "Visual": "network",
            }
        )

    if has_paired_metadata and not analyses:
        analyses.append(
            {
                "Category": "Metadata / cohort",
                "Analysis": "Cohort summaries",
                "Methods": "Counts · levels",
                "Visual": "bars",
            }
        )

    return analyses


def _mini_visual(kind: str, color: str) -> str:
    if kind == "ordination":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="ordination">
            <circle cx="18" cy="22" r="3" fill="{color}" opacity=".85"/>
            <circle cx="28" cy="14" r="3" fill="{color}" opacity=".65"/>
            <circle cx="40" cy="21" r="3" fill="{color}" opacity=".75"/>
            <circle cx="58" cy="12" r="3" fill="{color}" opacity=".55"/>
            <circle cx="63" cy="25" r="3" fill="{color}" opacity=".7"/>
        </svg>"""
    if kind == "volcano":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="volcano">
            <line x1="40" y1="5" x2="40" y2="30" stroke="#cbd5e1"/>
            <circle cx="18" cy="25" r="2.5" fill="{color}" opacity=".55"/>
            <circle cx="25" cy="18" r="2.5" fill="{color}" opacity=".65"/>
            <circle cx="40" cy="28" r="2.5" fill="{color}" opacity=".45"/>
            <circle cx="58" cy="17" r="2.5" fill="{color}" opacity=".75"/>
            <circle cx="66" cy="9" r="2.5" fill="{color}" opacity=".9"/>
        </svg>"""
    if kind == "heatmap":
        cells = []
        for row in range(3):
            for col in range(6):
                opacity = 0.25 + ((row + col) % 4) * 0.16
                cells.append(
                    f'<rect x="{10 + col * 10}" y="{5 + row * 8}" width="8" '
                    f'height="6" rx="1" fill="{color}" opacity="{opacity:.2f}"/>'
                )
        return f'<svg viewBox="0 0 80 34" role="img" aria-label="heatmap">{"".join(cells)}</svg>'
    if kind == "network":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="network">
            <line x1="20" y1="17" x2="40" y2="8" stroke="{color}" opacity=".5"/>
            <line x1="20" y1="17" x2="42" y2="25" stroke="{color}" opacity=".5"/>
            <line x1="40" y1="8" x2="62" y2="17" stroke="{color}" opacity=".5"/>
            <line x1="42" y1="25" x2="62" y2="17" stroke="{color}" opacity=".5"/>
            <circle cx="20" cy="17" r="4" fill="{color}" opacity=".85"/>
            <circle cx="40" cy="8" r="3.5" fill="{color}" opacity=".65"/>
            <circle cx="42" cy="25" r="3.5" fill="{color}" opacity=".75"/>
            <circle cx="62" cy="17" r="4" fill="{color}" opacity=".9"/>
        </svg>"""
    if kind == "scatter":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="scatter">
            <line x1="10" y1="27" x2="70" y2="8" stroke="{color}" opacity=".35"/>
            <circle cx="16" cy="24" r="2.5" fill="{color}" opacity=".55"/>
            <circle cx="27" cy="21" r="2.5" fill="{color}" opacity=".65"/>
            <circle cx="42" cy="16" r="2.5" fill="{color}" opacity=".75"/>
            <circle cx="57" cy="12" r="2.5" fill="{color}" opacity=".85"/>
        </svg>"""
    if kind == "dotplot":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="dot plot">
            <circle cx="20" cy="10" r="3" fill="{color}" opacity=".55"/>
            <circle cx="34" cy="17" r="4" fill="{color}" opacity=".7"/>
            <circle cx="50" cy="24" r="5" fill="{color}" opacity=".85"/>
            <line x1="12" y1="10" x2="68" y2="10" stroke="#e2e8f0"/>
            <line x1="12" y1="17" x2="68" y2="17" stroke="#e2e8f0"/>
            <line x1="12" y1="24" x2="68" y2="24" stroke="#e2e8f0"/>
        </svg>"""
    if kind == "bars":
        return f"""
        <svg viewBox="0 0 80 34" role="img" aria-label="bars">
            <rect x="13" y="8" width="12" height="18" rx="2" fill="{color}" opacity=".45"/>
            <rect x="27" y="13" width="12" height="13" rx="2" fill="{color}" opacity=".65"/>
            <rect x="41" y="5" width="12" height="21" rx="2" fill="{color}" opacity=".8"/>
            <rect x="55" y="16" width="12" height="10" rx="2" fill="{color}" opacity=".55"/>
        </svg>"""
    return f"""
    <svg viewBox="0 0 80 34" role="img" aria-label="box plot">
        <line x1="18" y1="18" x2="62" y2="18" stroke="{color}" opacity=".45"/>
        <rect x="22" y="10" width="14" height="16" rx="2" fill="{color}" opacity=".55"/>
        <rect x="44" y="7" width="14" height="19" rx="2" fill="{color}" opacity=".75"/>
    </svg>"""


def _branch_count(analyses: list[dict[str, str]]) -> int:
    return len(
        [
            category
            for category in ANALYSIS_ORDER
            if any(item["Category"] == category for item in analyses)
        ]
    )


def _canvas_width(analyses: list[dict[str, str]], display_mode: str) -> int:
    branches = max(1, _branch_count(analyses))
    if branches <= ANALYSIS_SCROLL_GROUP_THRESHOLD and len(analyses) <= ANALYSIS_SCROLL_LEAF_THRESHOLD:
        return 0
    return 220 + branches * 185


def _analysis_tree_html(
    analyses: list[dict[str, str]], display_mode: str = "embedded"
) -> str:
    branches = []
    for category in ANALYSIS_ORDER:
        leaves = [item for item in analyses if item["Category"] == category]
        if not leaves:
            continue
        theme = ANALYSIS_THEMES[category]
        leaf_html = "\n".join(f"""
            <article class="analysis-leaf">
                <div class="leaf-title">{html.escape(item["Analysis"])}</div>
                <div class="leaf-methods">{html.escape(item["Methods"])}</div>
                <div class="leaf-visual">{_mini_visual(item.get("Visual", "box"), theme["base"])}</div>
            </article>
            """ for item in leaves)
        branches.append(f"""
            <section class="analysis-branch"
                style="--base:{theme['base']}; --soft:{theme['soft']}; --leaf:{theme['leaf']}; --border:{theme['border']}; --theme-text:{theme['text']};">
                <div class="branch-stem"></div>
                <div class="branch-parent">{html.escape(category)}</div>
                <div class="leaf-row">{leaf_html}</div>
            </section>
            """)

    branch_count = max(1, _branch_count(analyses))
    canvas_width = _canvas_width(analyses, display_mode)
    scrollable = canvas_width > 0
    branch_columns = (
        f"repeat({branch_count}, 185px)"
        if scrollable
        else f"repeat({branch_count}, minmax(0, 1fr))"
    )

    return f"""
    <!doctype html>
    <html>
    <head>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            background: transparent;
            color: #0f172a;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .tree-wrapper {{
            width: 100%;
            overflow-x: auto;
            overflow-y: visible;
            padding-bottom: 4px;
        }}
        .tree-canvas {{
            width: 100%;
            {'min-width: ' + str(canvas_width) + 'px;' if scrollable else ''}
        }}
        .analysis-tree {{
            padding: 5px 6px 6px;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        }}
        .root {{
            width: min(300px, 100%);
            margin: 0 auto 12px;
            padding: 7px 10px;
            border-radius: 11px;
            border: 1px solid #bfdbfe;
            border-left: 5px solid #2563eb;
            background: #eff6ff;
            color: #1e3a8a;
            text-align: center;
            font-weight: 850;
            font-size: 12px;
            position: relative;
        }}
        .root::after {{
            content: "";
            position: absolute;
            left: 50%;
            bottom: -12px;
            width: 2px;
            height: 12px;
            background: #cbd5e1;
        }}
        .branches {{
            display: grid;
            grid-template-columns: {branch_columns};
            justify-content: center;
            gap: 5px;
            position: relative;
            padding-top: 9px;
            align-items: start;
        }}
        .branches::before {{
            content: "";
            position: absolute;
            top: 0;
            left: 7%;
            right: 7%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #cbd5e1, transparent);
        }}
        .analysis-branch {{
            position: relative;
            border: 1px solid var(--border);
            border-top: 4px solid var(--base);
            border-radius: 16px;
            background: var(--soft);
            padding: 9px;
            box-shadow: 0 5px 16px rgba(15, 23, 42, 0.05);
        }}
        .analysis-branch::before {{
            content: "";
            position: absolute;
            left: 50%;
            top: -11px;
            width: 2px;
            height: 11px;
            background: #cbd5e1;
        }}
        .branch-parent {{
            display: inline-block;
            padding: 3px 6px;
            border-radius: 999px;
            background: var(--base);
            color: white;
            font-size: 10.5px;
            font-weight: 850;
            margin-bottom: 4px;
        }}
        .leaf-row {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 4px;
        }}
        .analysis-leaf {{
            min-height: 0;
            border: 1px solid rgba(148, 163, 184, .30);
            border-radius: 9px;
            background: var(--leaf);
            padding: 5px;
        }}
        .leaf-title {{
            color: #0f172a;
            font-weight: 850;
            font-size: 10px;
            line-height: 1.15;
            margin-bottom: 2px;
        }}
        .leaf-methods {{
            color: var(--theme-text);
            font-size: 9px;
            font-weight: 750;
            line-height: 1.15;
            min-height: 0;
        }}
        .leaf-visual {{
            margin-top: 2px;
            width: 100%;
            height: 16px;
        }}
        .leaf-visual svg {{
            width: 100%;
            height: 16px;
        }}
    </style>
    </head>
    <body>
        <div class="tree-wrapper {html.escape(display_mode)}">
            <div class="tree-canvas">
                <div class="analysis-tree" aria-label="Available analyses hierarchy">
                    <div class="root">Available analyses</div>
                    <main class="branches">{''.join(branches)}</main>
                </div>
            </div>
        </div>
    </body>
    </html>
    """


def analysis_tree_height(
    analyses: list[dict[str, str]], display_mode: str = "embedded"
) -> int:
    max_leaves = max(
        (
            len([item for item in analyses if item["Category"] == category])
            for category in ANALYSIS_ORDER
        ),
        default=1,
    )
    return min(900, max(220, 150 + max_leaves * 45))


def render_available_analyses(
    analyses: list[dict[str, str]], display_mode: str = "embedded"
) -> None:
    """Render a compact shared hierarchical analysis tree."""
    if not analyses:
        return
    components.html(
        _analysis_tree_html(analyses, display_mode),
        height=analysis_tree_height(analyses, display_mode),
        scrolling=False,
    )
