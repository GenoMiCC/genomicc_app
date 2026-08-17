"""Curated descriptions for repository-local example datasets.

These descriptions are intentionally based on the example files present in
``file_storage``. The project context is biological, but claims about what can
be explored are limited to the available demonstration files.
"""

from __future__ import annotations

EXAMPLE_DATASET_ABOUT: dict[str, dict[str, str | list[str]]] = {
    "example_P1_001": {
        "available_data": [
            "Sample metadata",
            "Clinical metadata",
            "Microbiome abundance",
            "Taxonomy",
            "Metabolomics abundance",
            "Metabolite annotations",
            "Drug metadata",
            "Single-strain response",
            "Candidate genes",
            "Validation evidence",
            "Single-species assay",
            "Empty enzyme-assay and animal-study templates",
        ],
        "common_identifier": (
            "`sample_id` links clinical metadata and sample metadata with microbiome "
            "and metabolomics abundance tables; `pat_id` links longitudinal clinical "
            "records from the same dummy patient across sampling stages; `drug_id` "
            "links drug metadata with response, "
            "candidate, validation, and assay tables; microbial feature IDs "
            "link taxonomy/strain-level tables; metabolite feature IDs link "
            "metabolomics features with metabolite annotations."
        ),
        "about": (
            "This example dataset represents P1's investigation of links between gut "
            "microbiome drug metabolism and colorectal-cancer therapy response, including "
            "candidate drug, microbial, metabolite, and gene relationships. The available "
            "files contain longitudinal dummy clinical metadata, paired drug/control "
            "sample metadata, microbial abundance, metabolomics abundance, feature "
            "annotations, drug metadata, strain-response measurements, candidate-gene "
            "records, validation-evidence status, and a small single-species assay. "
            "Users can follow the same dummy patients across baseline and post-therapy "
            "stool samples, relate clinical therapy/toxicity variables to microbial and "
            "metabolite features measured on matching samples, and inspect candidate "
            "drug-microbe-metabolite evidence. For example, users can investigate "
            "whether post-therapy toxicity grades or 5-FU exposure co-occur with "
            "drug-associated metabolite shifts and changes in specific microbial "
            "features. This is a minimal example dataset intended to demonstrate the "
            "portal workflow rather than represent the complete P1 data collection."
        ),
    },
    "example_P2_001": {
        "available_data": [
            "Sample metadata",
            "Spatial features",
            "Transcriptomics abundance",
        ],
        "common_identifier": "`sample_id` links sample metadata, spatial features, and transcriptomics abundance.",
        "about": (
            "This example dataset represents P2's goal of connecting in situ spatial "
            "community analysis with transcriptome profiling in primary colorectal "
            "cancer and liver-metastasis contexts. The available files contain "
            "tissue-level sample metadata, spatial feature measurements, and "
            "transcriptomics abundance values for the same example samples. Users can "
            "compare spatial and transcriptomic features across the recorded "
            "experimental groups. For example, users can ask whether example "
            "spatial-feature patterns differ between control and treated tissue samples "
            "and whether the same samples show transcriptomic differences. This is a "
            "minimal example dataset intended to demonstrate the portal workflow rather "
            "than represent the complete P2 data collection."
        ),
    },
    "example_P3_001": {
        "available_data": [
            "Sample metadata",
            "Bacterial abundance",
            "Drug-screen measurements",
            "Metabolic-assay measurements",
        ],
        "common_identifier": "`sample_id` links sample metadata, bacterial abundance, drug-screen, and metabolic-assay tables.",
        "about": (
            "This example dataset represents P3's investigation of how bacteria, "
            "microbiota-derived factors, and metabolic changes may shape colorectal "
            "cancer metastasis phenotypes, organoid behaviour, and therapy response. "
            "The available files contain organoid sample metadata, bacterial-abundance "
            "features, drug-screen measurements, and metabolic-assay measurements for "
            "the same example samples. Users can compare microbial features with "
            "treatment-response and metabolic readouts across experimental groups. For "
            "example, users can investigate whether samples with different bacterial "
            "feature profiles also show different drug-screen or metabolic-assay "
            "measurements. This is a minimal example dataset intended to demonstrate "
            "the portal workflow rather than represent the complete P3 data collection."
        ),
    },
    "example_P4_001": {
        "available_data": [
            "Sample metadata",
            "Clinical metadata",
            "Metabolomics abundance",
            "Metabolite annotations",
            "Immune-phenotype measurements",
        ],
        "common_identifier": (
            "`sample_id` links clinical metadata, sample metadata, metabolomics "
            "abundance, and immune-phenotype tables; `pat_id` links longitudinal "
            "clinical records from the same dummy patient across sampling stages. "
            "Metabolite annotations use `feature_id`; those IDs correspond to "
            "metabolomics feature columns rather than a row-level sample join."
        ),
        "about": (
            "This example dataset represents P4's study of gut microbiota-derived "
            "metabolites that may alter tumour-intrinsic pathways of immune recognition "
            "and immunotherapy response. The available files contain blood/tissue sample "
            "metadata, minimal longitudinal dummy clinical metadata, metabolomics "
            "abundance values, metabolite annotations, and immune-phenotype "
            "measurements. Users can compare metabolite features, immune readouts, and "
            "clinical context variables across baseline and post-therapy samples where "
            "measurements share the same sample identifiers. For example, users can "
            "investigate whether metabolomics features vary with immune-phenotype "
            "measurements and immune-recognition status across the example samples. "
            "This is a minimal example dataset intended to demonstrate the portal "
            "workflow rather than represent the complete P4 data collection."
        ),
    },
    "example_P5_001": {
        "available_data": [
            "Sample metadata",
            "Transcriptomics abundance",
            "Phenotype measurements",
            "Treatment-response measurements",
        ],
        "common_identifier": "`sample_id` links sample metadata, transcriptomics, phenotype, and treatment-response tables.",
        "about": (
            "This example dataset represents P5's investigation of how microbial-derived "
            "metabolites may affect tumour progression, Wnt/MAPK signalling, and therapy "
            "resistance in patient-derived organoid contexts. The available files contain "
            "organoid sample metadata, transcriptomics abundance values, phenotype "
            "measurements, and treatment-response measurements for the same example "
            "samples. Users can compare gene-expression-like features, phenotype "
            "readouts, and treatment-response values across experimental groups. For "
            "example, users can ask whether transcriptomics features differ in samples "
            "that also show different treatment-response measurements. This is a minimal "
            "example dataset intended to demonstrate the portal workflow rather than "
            "represent the complete P5 data collection."
        ),
    },
    "example_P6_001": {
        "available_data": [
            "Sample metadata",
            "Single-cell transcriptomics features",
            "Epigenomics features",
            "Microbiome abundance",
        ],
        "common_identifier": "`sample_id` links sample metadata, single-cell transcriptomics, epigenomics, and microbiome tables.",
        "about": (
            "This example dataset represents P6's investigation of interconnected "
            "microbial, transcriptional, and epigenetic changes that may promote "
            "cell-state plasticity during colorectal cancer progression and therapy "
            "resistance. The available files contain stool/tissue sample metadata, "
            "single-cell transcriptomics-style features, epigenomics features, and "
            "microbiome abundance values for the same example samples. Users can compare "
            "host cell-state-like features, epigenomic measurements, and microbial "
            "features across experimental groups. For example, users can investigate "
            "whether example microbiome features vary with single-cell transcriptomics "
            "or epigenomics feature patterns. This is a minimal example dataset intended "
            "to demonstrate the portal workflow rather than represent the complete P6 "
            "data collection."
        ),
    },
    "example_P7_001": {
        "available_data": [
            "Sample metadata",
            "Clinical metadata",
            "RNA-seq abundance",
            "Ribo-seq abundance",
            "Proteomics abundance",
        ],
        "common_identifier": (
            "`sample_id` links clinical metadata, sample metadata, RNA-seq, Ribo-seq, "
            "and proteomics abundance tables; `pat_id` links longitudinal clinical "
            "records from the same dummy patient across sampling stages."
        ),
        "about": (
            "This example dataset represents P7's investigation of whether microbial "
            "metabolites affect translation control, plasticity, and drug resistance "
            "through mTOR-dependent and mTOR-independent mechanisms. The available files "
            "contain organoid/tumour sample metadata, minimal longitudinal dummy "
            "clinical metadata, RNA-seq abundance, Ribo-seq abundance, and proteomics "
            "abundance values for the same example samples. Users can compare "
            "transcript-level, translation-level, and protein-level feature patterns "
            "across baseline and post-therapy samples with therapy and drug-tolerance "
            "context. For example, users can ask whether RNA-seq and Ribo-seq feature "
            "patterns move together across sampling stages and whether proteomics "
            "features show similar differences. This is a minimal example dataset "
            "intended to demonstrate the portal workflow rather than represent the "
            "complete P7 data collection."
        ),
    },
    "example_P8_001": {
        "available_data": [
            "Sample metadata",
            "Imaging features",
            "Bacterial abundance",
            "Drug-response measurements",
        ],
        "common_identifier": "`sample_id` links sample metadata, imaging features, bacterial abundance, and drug-response tables.",
        "about": (
            "This example dataset represents P8's investigation of tumour-microbe-drug "
            "interactions in organ-on-chip colorectal cancer models, including imaging "
            "readouts of tumour response and bacterial colonisation dynamics. The "
            "available files contain organ-on-chip sample metadata, imaging features, "
            "bacterial-abundance measurements, and drug-response measurements for the "
            "same example samples. Users can compare image-derived features, microbial "
            "features, and drug-response readouts across experimental groups. For "
            "example, users can investigate whether samples with different bacterial "
            "abundance patterns also show different imaging or drug-response "
            "measurements. This is a minimal example dataset intended to demonstrate "
            "the portal workflow rather than represent the complete P8 data collection."
        ),
    },
}


def get_example_dataset_about(dataset_id: str) -> dict[str, str | list[str]] | None:
    """Return curated example-dataset description metadata, if available."""
    return EXAMPLE_DATASET_ABOUT.get(dataset_id)
