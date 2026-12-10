"""Copy the generated figures that the website's Results Guide shows into the site sources.

ChartBook registers only parquet dataframes and HTML charts, and it refuses to
include files outside ``docs_src/site``. The Results Guide
(``docs_src/site/results_guide.md``) shows several static PNG figures that the
pipeline writes to ``_output/``, so this module copies them to
``docs_src/site/figures/`` just before the site is built. The copies are
ignored by Git; ``_output/`` stays the single source.

Run from the project root::

    uv run python src/sync_site_figures.py

``doit build_chartbook_site`` does this automatically (task ``site_figures``).
Nothing is computed here: the files are only copied.
"""

import shutil
import sys
from pathlib import Path

from settings import config

# File names in OUTPUT_DIR that docs_src/site/results_guide.md embeds.
SITE_FIGURES = (
    "validation_eligible_stocks.png",
    "fig3_dual_penalty_oos_r2.png",
    "fig4a_l2_model_selection.png",
    "fig4b_sparsity.png",
    "fig_oos_sharpe_l2.png",
    "update_fig3_dual_penalty_oos_r2.png",
    "update_fig4a_l2_model_selection.png",
    "update_fig4b_sparsity.png",
    "update_fig_oos_sharpe_l2.png",
)

SITE_FIGURES_DIR = Path(config("BASE_DIR")) / "docs_src" / "site" / "figures"


def sync_site_figures(output_dir=None, dest_dir=SITE_FIGURES_DIR, names=SITE_FIGURES):
    """Copy each named figure from ``output_dir`` to ``dest_dir``; return the names that are missing."""
    output_dir = Path(config("OUTPUT_DIR") if output_dir is None else output_dir)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in names:
        source = output_dir / name
        if source.is_file():
            shutil.copy2(source, dest_dir / name)
        else:
            missing.append(name)
    return missing


if __name__ == "__main__":
    missing_files = sync_site_figures()
    if missing_files:
        print(
            "Not found in the output directory (the site will show a broken image for each): "
            + ", ".join(missing_files),
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"Copied {len(SITE_FIGURES)} figures to {SITE_FIGURES_DIR}")
