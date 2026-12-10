"""Metadata-only catalog of the datasets in `_data/`, for ChartBook.

ChartBook shows the first rows of every registered file and, for a licensed
dataset, that would publish licensed values. So the raw, cleaned and own-build
datasets are registered through small tables that describe them and contain no
values: one row per column (name and type), plus an inventory with one row per
dataset (rows, columns, date range, size, producing task, upstream datasets).

Only parquet footers, CSV headers and one date column are read; nothing is
estimated and nothing in `_data/` is written.

    uv run python src/build_data_catalog.py               # write _output/catalog_*.parquet
    uv run python src/build_data_catalog.py --write-docs  # refresh chartbook.toml block and the lineage page

The registrations in `chartbook.toml` (between the BEGIN/END GENERATED markers)
and `docs_src/site/data_lineage.md` are generated from `src/data_lineage.py`;
`src/test_data_lineage.py` fails if they are out of date.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import polars as pl
import pyarrow.parquet as pq

import data_lineage as L
from settings import config

BEGIN = "# BEGIN GENERATED DATA REGISTRATIONS (src/build_data_catalog.py --write-docs)"
END = "# END GENERATED DATA REGISTRATIONS"
INVENTORY_KEY = "s0_data_inventory"


def _files(base: Path, rel: str) -> list[Path]:
    p = base / rel
    if p.is_dir():
        return sorted(f for f in p.rglob("*") if f.suffix in {".parquet", ".csv"})
    return [p] if p.exists() else []


def describe(ds: L.Dataset, base: Path) -> dict | None:
    """Schema, size and date range of one dataset, or None if it is not built."""
    files = _files(base, ds.path)
    if not files:
        return None
    first = files[0]
    if first.suffix == ".parquet":
        schema = [(f.name, str(f.type)) for f in pq.read_schema(first)]
        rows = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
        lazy = lambda: pl.scan_parquet(files)  # noqa: E731
    else:
        schema = [(k, str(v)) for k, v in pl.scan_csv(first).collect_schema().items()]
        rows = sum(pl.scan_csv(f).select(pl.len()).collect().item() for f in files)
        lazy = lambda: pl.scan_csv(files)  # noqa: E731
    names = [c for c, _ in schema]
    col = ds.date_col if ds.date_col in names else next((c for c in ("date", "public_date") if c in names), "")
    lo = hi = ""
    if col:
        try:
            r = lazy().select(pl.col(col).cast(pl.Utf8).min().alias("lo"), pl.col(col).cast(pl.Utf8).max().alias("hi")).collect()
            lo, hi = str(r["lo"][0])[:10], str(r["hi"][0])[:10]
        except Exception:  # noqa: BLE001 - the date range is a courtesy
            pass
    return {
        "schema": schema,
        "rows": rows,
        "files": len(files),
        "size_mb": round(sum(f.stat().st_size for f in files) / 1e6, 1),
        "date_min": lo,
        "date_max": hi,
    }


def write_catalog(base: Path, output: Path) -> list[str]:
    """Write the metadata tables. Returns the keys of datasets that are not built."""
    output.mkdir(parents=True, exist_ok=True)
    inventory, missing = [], []
    for ds in L.DATASETS:
        info = describe(ds, base) if ds.registered else None
        if ds.registered and info is None:
            missing.append(ds.key)
        if info is not None:
            pd.DataFrame(
                {"position": range(1, len(info["schema"]) + 1),
                 "column": [c for c, _ in info["schema"]],
                 "type": [t for _, t in info["schema"]]}
            ).to_parquet(output / ds.catalog_name, index=False)
        inventory.append({
            "key": ds.key, "role": ds.role, "name": ds.name, "access": ds.access,
            "producing_task": ds.task, "script": ds.script,
            "upstream": ", ".join(L.upstream_ids(ds)) or "(pulled from the source)",
            "source_tables": ds.wrds_tables or "(public file)",
            "n_files": info["files"] if info else None,
            "n_rows": info["rows"] if info else None,
            "n_columns": len(info["schema"]) if info else None,
            "date_min": info["date_min"] if info else "",
            "date_max": info["date_max"] if info else "",
            "size_mb": info["size_mb"] if info else None,
        })
    inv = pd.DataFrame(inventory)
    inv.to_parquet(output / "data_inventory.parquet", index=False)
    inv.to_csv(output / "data_inventory.csv", index=False)
    return missing


# ---- generated text -------------------------------------------------------------


def _q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _arr(items) -> str:
    return "[" + ", ".join(_q(i) for i in items) + "]"


def _task_cmd(task: str) -> str:
    return f"uv run doit {task}"


def dataset_docs(ds: L.Dataset) -> str:
    up = ", ".join(f"`p13:{k}`" for k in L.upstream_ids(ds)) or "none (pulled directly from the source)"
    where = f" WRDS table(s): `{ds.wrds_tables}`." if ds.wrds_tables else ""
    tail = (
        "The registered file is a data dictionary (column names and types) with no values, "
        "so that no licensed record is published. Row counts and the date range are in `p13:%s`." % INVENTORY_KEY
        if ds.restricted
        else "The registered file lists the columns of the authors' public file; the data are at the provider link."
    )
    return (
        f"{ds.description} Upstream datasets: {up}. Written by doit task `{ds.task}` "
        f"(`{_task_cmd(ds.task)}`, script `{ds.script}`), file `{ds.path}`.{where} {tail}"
    )


def toml_block() -> str:
    out = [BEGIN, ""]
    inv_up = "all datasets below"
    out += [
        f"[dataframes.{INVENTORY_KEY}]",
        'name = "Data: inventory of all datasets"',
        'description = "One row per raw, clean and own-build dataset: role, source, producing task, upstream datasets, rows, columns, date range and size. Contains no data values."',
        'sources = ["CRSP", "Compustat", "WRDS Financial Ratios", "Fama-French factors", "Authors\' posted portfolios"]',
        'providers = ["WRDS", "Serhiy Kozak (GitHub)"]',
        f"provider_links = {_arr([L.WRDS_LINK, L.SCS_LINK])}",
        'access_types = ["Subscription", "Public"]',
        'license = "Metadata only; no licensed values."',
        'restrictions = "Describes licensed WRDS datasets without publishing their contents."',
        'pull_method = "uv run python src/build_data_catalog.py (reads parquet footers, CSV headers and one date column)"',
        'tags = ["Data", "Lineage"]',
        'path = "./_output/data_inventory.parquet"',
        f'docs = "The lineage of the whole pipeline in one table (columns: key, role, name, access, producing_task, script, upstream, source_tables, n_files, n_rows, n_columns, date_min, date_max, size_mb). Covers {inv_up}; the full map is on the Data Lineage page."',
        "",
    ]
    for ds in L.DATASETS:
        if not ds.registered:
            continue
        label = L.ROLE_LABEL[ds.role]
        out += [
            f"[dataframes.{ds.key}]",
            f"name = {_q(f'{label}: {ds.name}')}",
            f"description = {_q(ds.description)}",
            f"sources = {_arr([ds.source])}",
            f"providers = {_arr(['WRDS' if ds.restricted else 'Serhiy Kozak (GitHub)'])}",
            f"provider_links = {_arr([L.WRDS_LINK if ds.restricted else L.SCS_LINK])}",
            f"access_types = {_arr([ds.access])}",
            f"license = {_q('WRDS subscription (licensed)' if ds.restricted else 'Public')}",
            f"restrictions = {_q(L.RESTRICTED if ds.role == 'raw' and ds.restricted else L.OWN_BUILD_RESTRICTION if ds.restricted else L.PUBLIC)}",
            f"pull_method = {_q(_task_cmd(ds.task) + ' (' + ds.script + ')')}",
            f"tags = {_arr(['Data', label, ds.source])}",
            f'path = "./_output/{ds.catalog_name}"',
            f"docs = {_q(dataset_docs(ds))}",
            "",
        ]
    out.append(END)
    return "\n".join(out) + "\n"


def exhibit_sentence(key: str) -> str:
    task, _ = L.EXHIBIT_TASK[key]
    up = ", ".join(f"`p13:s0_{u}`" for u in L.EXHIBIT_UPSTREAM[key])
    return f"Lineage: written by doit task `{task}` from {up} (see the Data Lineage page)."


def lineage_markdown() -> str:
    lines = [
        "# Data Lineage",
        "",
        "Which input produces which dataset, from the raw pulls to the exhibits. "
        "The lists below are generated from `src/data_lineage.py`, which "
        "`src/test_data_lineage.py` checks against the task graph in `dodo.py`.",
        "",
        "**Licensing.** Datasets from WRDS (CRSP, Compustat, Wharton Financial Ratios and the WRDS copy of the "
        "Fama-French library) are licensed and are not published, in this repository or on this site. "
        "ChartBook shows the first rows of any registered file, so each licensed dataset is registered through a "
        "*data dictionary*: a small table of its column names and types, with no values. "
        "Row counts, date ranges and sizes are in the dataframe **Data: inventory of all datasets**. "
        "Own-build portfolios are built from licensed data and are handled the same way. "
        "The authors' posted portfolios are public and are described the same way for uniformity.",
        "",
        "Reading the keys: `s0_raw_*` are pulled from a source and not changed; `s0_clean_*` are cleaned "
        "characteristics built from them; `s0_portfolio_*` are the own-build portfolio returns. "
        "Exhibit keys start with `s1_` (validation) to `s5_` (robustness).",
        "",
        "## Datasets",
        ""
    ]
    for role, label in (("raw", "Raw pulls"), ("clean", "Cleaned characteristics"), ("portfolio", "Own-build portfolios")):
        lines += [f"### {label}", ""]
        for ds in L.DATASETS:
            if ds.role != role:
                continue
            up = ", ".join(f"`{k}`" for k in L.upstream_ids(ds)) or "pulled from the source"
            lines.append(
                f"- `{ds.key}`: {ds.name} ({ds.source}, {ds.access.lower()}). "
                f"Doit task `{ds.task}`. Built from: {up}."
            )
        lines.append("")
    lines += [
        "",
        "## Exhibits and the datasets they come from",
        "",
        "| Exhibit key | Doit task | Built from |",
        "|---|---|---|",
    ]
    for key, (task, _) in L.EXHIBIT_TASK.items():
        up = ", ".join(f"`s0_{u}`" for u in L.EXHIBIT_UPSTREAM[key])
        lines.append(f"| `{key}` | `{task}` | {up} |")
    lines += [
        "",
        "Exhibits contain aggregate results (coefficients, correlations, out-of-sample statistics), "
        "not CRSP or Compustat records.",
        "",
        "## Rebuilding the data dictionaries",
        "",
        "```bash",
        "uv run python src/build_data_catalog.py   # reads schemas only; writes _output/catalog_*.parquet",
        "```",
        "",
    ]
    return "\n".join(lines)


def apply_toml(text: str) -> str:
    """Replace the generated block, add exhibit lineage and licensing lines to the exhibits."""
    block = toml_block()
    if BEGIN in text:
        pre, rest = text.split(BEGIN, 1)
        post = rest.split(END, 1)[1].lstrip("\n")
        text = pre.rstrip("\n") + "\n\n" + block + "\n" + post
    else:
        marker = "[dataframes.s2_replication_table_1a]"
        text = text.replace(marker, block + "\n" + marker, 1)
    return text


def main(argv: list[str]) -> int:
    base, output = config("BASE_DIR"), config("OUTPUT_DIR")
    missing = write_catalog(Path(base), Path(output))
    if missing:
        print("not built (no data dictionary written):", ", ".join(missing))
    if "--write-docs" in argv:
        root = Path(base)
        t = root / "chartbook.toml"
        t.write_text(apply_toml(t.read_text()))
        (root / "docs_src/site/data_lineage.md").write_text(lineage_markdown())
    print(f"wrote metadata tables to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
