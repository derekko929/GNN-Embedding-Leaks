"""Write a short Markdown report from a pipeline summary."""

from __future__ import annotations

from pathlib import Path

from gnn_leaks import PROPERTIES


def write_report(summary: dict, path: Path) -> None:
    lines = [
        "# 實驗報告",
        "",
        "這些數字來自這次執行的設定，不是論文表格的逐格複製品。",
        "防禦是嵌入後處理，不是差分隱私保證。",
        "",
    ]
    for run in summary.get("runs", []):
        if "error" in run:
            lines.append(f"## {run.get('dataset')} 失敗")
            lines.append("")
            lines.append(f"`{run['error']}`")
            lines.append("")
            continue
        lines.append(f"## {run['dataset']} / {run['model']}")
        lines.append("")
        lines.append(
            f"- 嵌入維度：{run['embedding_dim']}"
        )
        lines.append(f"- 目標模型測試準確率：{run['target_test_acc']:.3f}")
        lines.append(f"- 使用 shadow 模型：{run['use_shadow']}")
        lines.append("")
        lines.append("### 屬性推論")
        lines.append("")
        lines.append("| bins | property | accuracy | majority baseline | repository baseline |")
        lines.append("| --- | --- | --- | --- | --- |")
        for bins, block in run.get("property", {}).items():
            for prop in PROPERTIES:
                acc = block["accuracy"][prop]
                base = block["baseline"][prop]
                lines.append(
                    f"| {bins} | {prop} | {acc:.3f} | {base['majority']:.3f} | {base['repository_mean_bucket']:.3f} |"
                )
        lines.append("")
        if run.get("subgraph"):
            lines.append("### 子圖推論")
            lines.append("")
            lines.append("| sampler | ROC AUC | accuracy |")
            lines.append("| --- | --- | --- |")
            for method, metrics in run["subgraph"].items():
                lines.append(f"| {method} | {metrics['roc_auc']:.3f} | {metrics['accuracy']:.3f} |")
            lines.append("")
        recon = run.get("reconstruction") or {}
        if recon and not recon.get("skipped"):
            lines.append("### 圖重建")
            lines.append("")
            lines.append(f"- WL similarity：{recon.get('wl_similarity', 0):.3f}")
            lines.append(f"- degree cosine：{recon.get('degree_cosine', 0):.3f}")
            lines.append(f"- clustering cosine：{recon.get('clustering_cosine', 0):.3f}")
            lines.append(f"- betweenness cosine：{recon.get('betweenness_cosine', 0):.3f}")
            lines.append(f"- closeness cosine：{recon.get('closeness_cosine', 0):.3f}")
            lines.append(f"- isomorphism rate：{recon.get('isomorphism_rate', 0):.3f}")
            lines.append("")
        defense = run.get("defense") or {}
        if defense and not defense.get("skipped"):
            lines.append("### 防禦")
            lines.append("")
            lines.append(f"- 未防禦的下游準確率：{defense['clean_utility']:.3f}")
            lines.append(f"- 未防禦的屬性推論平均準確率：{defense['clean_property_mean']:.3f}")
            lines.append("")
            lines.append("| defense | strength | utility | aware property | unaware property |")
            lines.append("| --- | --- | --- | --- | --- |")
            for row in defense.get("rows", []):
                lines.append(
                    f"| {row['defense']} | {row['strength']} | {row['utility']:.3f} | "
                    f"{row['property_aware_mean']:.3f} | {row['property_unaware_mean']:.3f} |"
                )
            lines.append("")
            lines.append("效用預算下隱私最好的設定（aware property accuracy 越低越好）：")
            lines.append("")
            for budget, chosen in (defense.get("utility_budgets") or {}).items():
                if chosen is None:
                    lines.append(f"- 預算 {budget}：沒有設定同時保住效用")
                else:
                    lines.append(
                        f"- 預算 {budget}：{chosen['defense']} strength={chosen['strength']}，"
                        f"utility={chosen['utility']:.3f}，aware={chosen['property_aware_mean']:.3f}"
                    )
            lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
