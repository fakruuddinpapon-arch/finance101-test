#!/usr/bin/env python3
"""Generate the Python data-analytics showcase for the portfolio.

This script is a real, reproducible academic demonstration:
- NumPy for numerical calculations and trend statistics
- Pandas for shaping/tabulating the dataset and writing CSV/JSON-friendly data
- Matplotlib.pyplot (plt) for the charts shown on the portfolio page

The dataset below is synthetic (created for this portfolio demo) and clearly
labelled as sample data. It does not represent a real company.

Usage:
    python tools/analytics_demo.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "analytics"

# Python & Russell's Viper palette (matched to assets/logo.svg and styles.css)
FOREST = "#306998"       # Python blue
FOREST_DARK = "#27567F"
GOLD = "#B8860B"         # dark Python/viper gold
GOLD_TEXT = "#8A5E06"
BLUE = "#8A6A45"         # Russell's viper brown
INK = "#1B140E"
SOFT = "#5B4B3C"
GRID = "#E6DAC6"
PAPER = "#FFFFFF"

# Synthetic five-year demonstration data (amounts in INR thousand).
YEARS = np.array([2021, 2022, 2023, 2024, 2025])
REVENUE = np.array([1200.0, 1380.0, 1560.0, 1750.0, 1980.0])
COGS = np.array([680.0, 780.0, 870.0, 960.0, 1070.0])
OPEX = np.array([300.0, 330.0, 365.0, 400.0, 445.0])
TAX_RATE = 0.25


def build_dataframe() -> pd.DataFrame:
    gross_profit = REVENUE - COGS
    operating_profit = gross_profit - OPEX
    tax = np.maximum(operating_profit, 0) * TAX_RATE
    net_profit = operating_profit - tax
    return pd.DataFrame({
        "year": YEARS,
        "revenue_inr_thousand": REVENUE,
        "cogs_inr_thousand": COGS,
        "operating_expenses_inr_thousand": OPEX,
        "gross_profit_inr_thousand": gross_profit,
        "operating_profit_inr_thousand": operating_profit,
        "tax_inr_thousand": np.round(tax, 2),
        "net_profit_inr_thousand": np.round(net_profit, 2),
        "gross_margin_pct": np.round(gross_profit / REVENUE * 100, 2),
        "net_margin_pct": np.round(net_profit / REVENUE * 100, 2),
    })


def compute_metrics(df: pd.DataFrame) -> dict:
    revenue = df["revenue_inr_thousand"].to_numpy(dtype=float)
    net_profit = df["net_profit_inr_thousand"].to_numpy(dtype=float)
    years = df["year"].to_numpy(dtype=float)

    # NumPy numerical computations
    revenue_cagr = ((revenue[-1] / revenue[0]) ** (1 / (len(revenue) - 1)) - 1) * 100
    revenue_mean = float(np.mean(revenue))
    revenue_std = float(np.std(revenue, ddof=1))
    profit_slope = float(np.polyfit(years, net_profit, 1)[0])  # linear trend slope
    total_revenue = float(np.sum(revenue))
    total_net_profit = float(np.sum(net_profit))

    return {
        "dataset_note": "Synthetic five-year academic demonstration dataset (INR thousand); not a real company.",
        "years": [int(y) for y in YEARS],
        "latest_year": int(YEARS[-1]),
        "latest_revenue_inr_thousand": float(revenue[-1]),
        "latest_gross_profit_inr_thousand": float(df["gross_profit_inr_thousand"].iloc[-1]),
        "latest_net_profit_inr_thousand": float(net_profit[-1]),
        "latest_gross_margin_pct": float(df["gross_margin_pct"].iloc[-1]),
        "latest_net_margin_pct": float(df["net_margin_pct"].iloc[-1]),
        "revenue_cagr_pct": round(float(revenue_cagr), 2),
        "revenue_mean_inr_thousand": round(revenue_mean, 2),
        "revenue_std_inr_thousand": round(revenue_std, 2),
        "net_profit_trend_slope_inr_thousand_per_year": round(profit_slope, 2),
        "five_year_total_revenue_inr_thousand": round(total_revenue, 2),
        "five_year_total_net_profit_inr_thousand": round(total_net_profit, 2),
    }


def style_axes(ax, ylabel: str) -> None:
    ax.set_facecolor(PAPER)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=SOFT, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.85)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel, color=SOFT, fontsize=9.5)


def save_line_chart(df: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 4.2), dpi=120)
    fig.patch.set_facecolor(PAPER)
    ax.plot(df["year"], df["revenue_inr_thousand"], color=FOREST, linewidth=2.6,
            marker="o", markersize=6, label="Revenue")
    ax.plot(df["year"], df["gross_profit_inr_thousand"], color=GOLD, linewidth=2.4,
            marker="o", markersize=6, label="Gross profit")
    ax.plot(df["year"], df["net_profit_inr_thousand"], color=BLUE, linewidth=2.4,
            marker="o", markersize=6, label="Net profit")
    ax.fill_between(df["year"], df["net_profit_inr_thousand"], color=BLUE, alpha=0.07)
    for x, y in zip(df["year"], df["revenue_inr_thousand"]):
        ax.annotate(f"{y:,.0f}", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8, color=FOREST_DARK, fontweight="bold")
    ax.set_title("Revenue, gross profit and net profit (sample data)", fontsize=12.5,
                 color=INK, fontweight="bold", pad=12, loc="left")
    ax.set_xticks(df["year"])
    ax.set_ylim(0, float(np.max(df["revenue_inr_thousand"])) * 1.18)
    style_axes(ax, "INR thousand")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=3)
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=PAPER)
    plt.close(fig)


def save_margin_chart(df: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 4.2), dpi=120)
    fig.patch.set_facecolor(PAPER)
    ax.plot(df["year"], df["gross_margin_pct"], color=FOREST, linewidth=2.6,
            marker="o", markersize=6, label="Gross margin %")
    ax.plot(df["year"], df["net_margin_pct"], color=GOLD, linewidth=2.6,
            marker="o", markersize=6, label="Net margin %")
    for x, y in zip(df["year"], df["gross_margin_pct"]):
        ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8, color=FOREST_DARK)
    for x, y in zip(df["year"], df["net_margin_pct"]):
        ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points", xytext=(0, -15),
                    ha="center", fontsize=8, color=GOLD_TEXT)
    ax.set_title("Gross and net margin trend (sample data)", fontsize=12.5,
                 color=INK, fontweight="bold", pad=12, loc="left")
    ax.set_xticks(df["year"])
    ax.set_ylim(0, 60)
    style_axes(ax, "% of revenue")
    ax.legend(frameon=False, fontsize=8.5, loc="lower right", ncol=2)
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=PAPER)
    plt.close(fig)


def save_cost_donut(df: pd.DataFrame, path: Path) -> None:
    latest = df.iloc[-1]
    values = np.array([
        latest["cogs_inr_thousand"],
        latest["operating_expenses_inr_thousand"],
        latest["tax_inr_thousand"],
        latest["net_profit_inr_thousand"],
    ], dtype=float)
    labels = ["Cost of goods sold", "Operating expenses", "Tax provision", "Net profit"]
    colors = [FOREST, GOLD, "#B43A2E", BLUE]  # Python blue, gold, viper rust, viper brown

    fig, ax = plt.subplots(figsize=(7.4, 4.2), dpi=120)
    fig.patch.set_facecolor(PAPER)
    wedges, _ = ax.pie(values, colors=colors, startangle=90, counterclock=False,
                       wedgeprops=dict(width=0.38, edgecolor=PAPER, linewidth=2))
    ax.text(0, 0.08, f"{latest['revenue_inr_thousand']:,.0f}", ha="center", va="center",
            fontsize=20, fontweight="bold", color=INK)
    ax.text(0, -0.18, f"2025 revenue\n(INR thousand)", ha="center", va="center",
            fontsize=8.5, color=SOFT)
    total = values.sum()
    legend_labels = [f"{label} — {value / total * 100:.1f}%" for label, value in zip(labels, values)]
    ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1.0, 0.5),
              frameon=False, fontsize=9, labelcolor=INK)
    ax.set_title("Where 2025 revenue goes (sample data)", fontsize=12.5,
                 color=INK, fontweight="bold", pad=12, loc="left")
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path, format="svg", facecolor=PAPER, bbox_inches="tight")
    plt.close(fig)


def build_outputs(out_dir: Path = OUT) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_dataframe()
    df.to_csv(out_dir / "sample_financials.csv", index=False)
    metrics = compute_metrics(df)
    (out_dir / "analytics_metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    save_line_chart(df, out_dir / "revenue_profit_trend.svg")
    save_margin_chart(df, out_dir / "margin_trend.svg")
    save_cost_donut(df, out_dir / "revenue_breakdown_2025.svg")
    return metrics


if __name__ == "__main__":
    result = build_outputs()
    print("Generated analytics showcase in", OUT)
    for key, value in result.items():
        if key not in {"dataset_note", "years"}:
            print(f"  {key}: {value}")
