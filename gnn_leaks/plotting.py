"""Figures for attack results and privacy-utility curves."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

from gnn_leaks import PROPERTIES


def plot_summary(summary: dict, figure_dir: Path) -> None:
    figure_dir.mkdir(parents=True, exist_ok=True)
    runs = [run for run in summary.get("runs", []) if "error" not in run and "property" in run]
    if not runs:
        return
    sns.set_theme(style="whitegrid", context="talk")
    _plot_property(runs, figure_dir / "property_accuracy.png")
    _plot_subgraph(runs, figure_dir / "subgraph_auc.png")
    _plot_reconstruction(runs, figure_dir / "reconstruction_wl.png")
    _plot_privacy_utility(runs, figure_dir / "privacy_utility.png")
    _plot_budgets(runs, figure_dir / "utility_budgets.png")
    plt.close("all")


def _label(run: dict) -> str:
    return f"{run['dataset']}\n{run['model']}"


def _plot_property(runs, path: Path) -> None:
    rows = []
    for run in runs:
        block = run["property"].get("4") or next(iter(run["property"].values()), None)
        if not block:
            continue
        for prop in PROPERTIES:
            rows.append((_label(run), prop, block["accuracy"][prop], block["baseline"][prop]["majority"]))
    if not rows:
        return
    datasets = list(dict.fromkeys(row[0] for row in rows))
    props = list(PROPERTIES)
    x = np.arange(len(datasets))
    width = 0.15
    fig, ax = plt.subplots(figsize=(max(8, len(datasets) * 1.4), 5))
    for i, prop in enumerate(props):
        vals = []
        for ds in datasets:
            match = [row[2] for row in rows if row[0] == ds and row[1] == prop]
            vals.append(match[0] if match else 0)
        ax.bar(x + (i - 2) * width, vals, width, label=prop)
    ax.set_xticks(x)
    ax.set_xticklabels(datasets, fontsize=9)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Accuracy")
    ax.set_title("Property inference vs. held-out graphs")
    ax.legend(fontsize=8, ncol=3)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _plot_subgraph(runs, path: Path) -> None:
    methods = []
    for run in runs:
        for method in run.get("subgraph", {}):
            if method not in methods:
                methods.append(method)
    if not methods:
        return
    labels = [_label(run) for run in runs if run.get("subgraph")]
    usable = [run for run in runs if run.get("subgraph")]
    x = np.arange(len(usable))
    width = 0.25
    fig, ax = plt.subplots(figsize=(max(8, len(usable) * 1.3), 5))
    for i, method in enumerate(methods):
        vals = [run["subgraph"].get(method, {}).get("roc_auc", 0) for run in usable]
        ax.bar(x + (i - len(methods) / 2) * width, vals, width, label=method)
    ax.axhline(0.5, color="black", lw=1, ls="--")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 1)
    ax.set_ylabel("ROC AUC")
    ax.set_title("Subgraph inference")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _plot_reconstruction(runs, path: Path) -> None:
    usable = [run for run in runs if run.get("reconstruction") and not run["reconstruction"].get("skipped")]
    if not usable:
        return
    labels = [_label(run) for run in usable]
    vals = [run["reconstruction"]["wl_similarity"] for run in usable]
    fig, ax = plt.subplots(figsize=(max(8, len(usable) * 1.2), 4.5))
    sns.barplot(x=labels, y=vals, ax=ax, color="#4C72B0")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Normalized WL similarity")
    ax.set_title("Graph reconstruction")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _plot_privacy_utility(runs, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5.5))
    drew = False
    for run in runs:
        defense = run.get("defense") or {}
        rows = defense.get("rows") or []
        if not rows:
            continue
        for name, color in (
            ("laplace_absolute", "#8172B3"),
            ("laplace", "#4C72B0"),
            ("gaussian", "#DD8452"),
            ("pca", "#55A868"),
            ("quantize", "#C44E52"),
        ):
            subset = [row for row in rows if row["defense"] == name]
            if not subset:
                continue
            subset = sorted(subset, key=lambda row: row["utility"])
            drew = True
            ax.plot(
                [row["utility"] for row in subset],
                [row["property_aware_mean"] for row in subset],
                marker="o",
                color=color,
                alpha=0.75,
                label=f"{run['dataset'][:3]}-{run['model'][:4]}-{name}",
            )
    if not drew:
        plt.close(fig)
        return
    ax.set_xlabel("Downstream utility (embedding classifier)")
    ax.set_ylabel("Defense-aware property accuracy")
    ax.set_title("Privacy–utility trade-off")
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _plot_budgets(runs, path: Path) -> None:
    labels = []
    values = []
    for run in runs:
        budgets = (run.get("defense") or {}).get("utility_budgets") or {}
        for budget, chosen in budgets.items():
            labels.append(f"{run['dataset'][:3]} {run['model'][:4]}\n{budget}")
            values.append(0 if chosen is None else chosen["property_aware_mean"])
    if not labels:
        return
    fig, ax = plt.subplots(figsize=(max(8, len(labels) * 0.7), 4.8))
    ax.bar(np.arange(len(labels)), values, color="#8172B3")
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Aware property accuracy")
    ax.set_title("Best privacy under each utility budget")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
