Metabolite-Microbe Explorer examples

These synthetic workbooks contain 10 metabolites measured across 20 strains,
with two replicates per strain.

* microbe_metabolite_long_example.xlsx has one measurement per row.
* microbe_metabolite_wide_example.xlsx has the same measurements in columns.
* strain_metadata_example.xlsx adds optional strain metadata.

In Upload & Explore, open + Add data type and select Microbe-metabolite
experiment. Upload either measurement workbook. Map Index to strain,
index_column to connection ID, and Rep to replicate.

For the long workbook, map name_clean to metabolite and
Concentration_calculated_uM to the measurement value. For the wide workbook,
select the last 10 columns as metabolite measurements. If you upload the
strain metadata workbook, select index_column as its identifier as well.

Once validation succeeds, open Metabolite-Microbe Explorer. The three CSVs
in this folder are example exports from the Raw, Log-transformed, and
Metabolite-wise scaled heatmap views.
