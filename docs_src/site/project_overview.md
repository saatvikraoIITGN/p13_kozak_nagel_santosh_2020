# Project Overview

## P13 Shrinking the Cross-Section

Replication, update through 2025, and extension of Kozak, Nagel, and Santosh
(2020), "Shrinking the cross-section," *Journal of Financial Economics* 135(2).

Start with the **[Results Guide](results_guide.md)**, which lists every result
by section (data validation, replication, updated results, extension,
robustness) and shows where to find it. The full write-up is the report,
`reports/report.pdf`.

| Page | Description |
|------|-------------|
| Results Guide | Where each result lives, in the report's order |
| Goals | Project objectives and success criteria |
| Data Sources | Description of datasets and how they are obtained |
| Returns-Table Format | Schema and naming for portfolio return tables |
| Methodology | Approach, methods, and implementation details |

```{toctree}
:maxdepth: 1
:caption: Project Details

project_overview/goals
project_overview/data_sources
project_overview/returns_table_format
project_overview/methodology
```

## Status

All parts of the project have been implemented and their results are on this
site and in the report: data validation, the replication of Tables 1, 3 and 4
and the shrinkage path, the update through 2025, and the fixed-versus-rolling
extension with its robustness checks. Results that miss their pre-set
tolerances are reported as misses (see the README, "Known gaps"). A full run of
the pipeline from a clean clone has not been completed yet.
