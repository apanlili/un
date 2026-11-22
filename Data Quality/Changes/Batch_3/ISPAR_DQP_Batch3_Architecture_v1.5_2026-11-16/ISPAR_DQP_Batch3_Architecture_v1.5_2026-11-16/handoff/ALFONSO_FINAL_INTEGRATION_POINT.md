# Alfonso — final Batch-3 integration point

The input-boundary adapter previously shared remains correct.

The final integration point is now:

`shared manifest + compiled decisions + cleaning gate`
→ `ValidatedInputBundle`
→ Alfonso's existing DQP calculation pipeline.

Your existing matching/classification/profile logic should not duplicate the cleaning gate.

Minimum notebook change:
1. bypass `data_files_dict` / direct production `pd.read_excel` selection;
2. receive the validated input bundle from `prepare_checked` (it runs the pre-check on the manifest-selected files);
3. run only when bundle.gate_status is runnable;
4. multiply the historical value by `bundle.comparison_factors[KPI]` in the comparison only (source values unchanged);
5. use the bundle's KPI list / metadata instead of deriving the production universe from an independently selected Excel file;
6. optionally run the same DQP function against latest ISPAR DB data for a diagnostic comparison;
7. save provenance and the comparison without replacing the authoritative frozen-vintage output.


## Closed-rule propagation
The governed input layer consumes the approved WPF 2026 geography controls (LIE/CYP/XNC) and the IDI 2024 ANT/missing-token controls. These must not be reintroduced downstream as new REVIEW findings.
