This folder contains the input files:
* microbe_metabolite_long_example.xlsx
* microbe_metabolite_wide_example.xlsx
* strain_metadata_example.xlsx


These files can be used as inputs for the genomiCC app ‘Microbe-Metabolite Explorer’ page. The above files are only example files generated with the idea that it represents a simple controlled experiment to test the Microbe-Metabolite Explorer workflow.

* 20 microbial strains/species
* 10 metabolites
* 2 replicates per strain
* Measurements represent metabolite intensities measured for each strain
* The same measurement data are provided in both long and wide formats to test that both upload routes produce the same canonical dataset.
* A separate strain metadata table is included to test metadata connection and visualization.
* The values contain variation between strains and small replicate-level differences, allowing the heatmap, strain/metabolite profiles, clustering, and Replicate QC (CV/SD) features to be tested.

It is a synthetic demonstration dataset, so the values should not be interpreted as real biological measurements or known strain-metabolite relationships.

This folder also contains the results of the heatmap (in the Microbe-Metabolite Explorer’ page)  generated with 3 different input formats of the metabolites. For all 3 methods, clustering was performed on both species and metabolite level.