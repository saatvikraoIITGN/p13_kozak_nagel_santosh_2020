"""Generate LaTeX and chartbook outputs for own-build results."""

from settings import config
import pandas as pd


def run():
    """Convert computed replication results into report tables."""
    output = config("OUTPUT_DIR")

    tables = [
        (
            "table_4_wfr80",
            "table_4_wfr",
            "Table 4: 80 WFR portfolios. Our available WFR history "
            "begins in 1970, later than the paper's September 1968 start."
        ),
        (
            "table_4_anom50inter",
            "table_4_interactions",
            "Table 4: 1,375 anomaly interaction portfolios."
        ),
    ]

    for source, target, caption in tables:
        path = output / f"{source}.csv"

        if not path.exists():
            print(f"Pending: {source}")
            continue

        df = pd.read_csv(path)
        df.to_parquet(output / f"{source}.parquet", index=False)

        n_pass = int(df["passed"].sum())

        caption += (
            f" {n_pass} of {len(df)} benchmark cells satisfy "
            "the predetermined own-build tolerances. "
            "Estimation uses data through 2004; "
            "evaluation uses 2005--2017."
        )

        display = df[[
            "benchmark", "alpha_paper", "alpha_ours",
            "se_paper", "se_ours", "passed"
        ]].copy()

        display.columns = [
            "Benchmark", "Paper alpha", "Our alpha",
            "Paper SE", "Our SE", "Within tolerance"
        ]

        display["Within tolerance"] = display[
            "Within tolerance"
        ].map({True: "Yes", False: "No"})

        display.to_latex(
            output / f"{target}.tex",
            index=False,
            float_format="%.2f",
            caption=caption,
            label=f"tab:{target}",
            escape=True,
        )

    validation = pd.read_csv(
        output / "anomaly50_validation.csv"
    )

    validation.to_parquet(
        output / "anomaly50_validation.parquet",
        index=False
    )

    mean_corr = validation["correlation"].mean()
    n_high = (validation["correlation"] > 0.9).sum()

    summary = pd.DataFrame({
        "Validation metric": [
            "Anomalies compared",
            "Average daily return correlation",
            "Correlations above 0.90",
            "Common trading days",
        ],
        "Value": [
            str(len(validation)),
            f"{mean_corr:.3f}",
            str(n_high),
            str(validation["days"].min()),
        ],
    })

    summary.to_latex(
        output / "anomaly50_validation.tex",
        index=False,
        caption=(
            "Validation of independently constructed anomaly "
            "portfolios against the authors' posted returns. "
            "The correlation threshold is descriptive, not "
            "a formal replication tolerance."
        ),
        label="tab:anomaly50_validation",
        escape=True,
    )

    for panel in ["a", "b"]:
        name = f"table_3{panel}_comparison"
        pd.read_csv(output / f"{name}.csv").to_parquet(
            output / f"{name}.parquet",
            index=False
        )

    print("Report outputs generated.")


if __name__ == "__main__":
    run()
