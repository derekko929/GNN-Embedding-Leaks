"""Load saved checkpoints and result files for a live demonstration.

Example:
    python demo/present.py --results results/enzymes results/comparative results/extra
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import torch

from gnn_leaks import EMBEDDING_DIM, PROPERTIES
from gnn_leaks.metrics import digitize
from gnn_leaks.property_attack import MultiTaskMLP


def _load_summaries(roots: list[Path]) -> list[dict]:
    runs = []
    for root in roots:
        path = root / "summary.json"
        if not path.exists():
            print(f"略過 {root}：找不到 summary.json")
            continue
        summary = json.loads(path.read_text(encoding="utf-8"))
        for run in summary.get("runs", []):
            run["_root"] = str(root)
            runs.append(run)
    return runs


def _section(title: str, pause: float) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)
    if pause:
        time.sleep(pause)


def _show_checkpoint(run: dict, pause: float) -> None:
    root = Path(run["_root"]) / run["dataset"] / run["model"]
    checkpoint = root / "target.pt"
    embeddings = root / "embeddings.npz"
    if not checkpoint.exists() or not embeddings.exists():
        print(f"{run['dataset']} / {run['model']} 缺少 checkpoint 或 embedding。")
        return
    payload = torch.load(checkpoint, map_location="cpu", weights_only=False)
    stored = np.load(embeddings)
    print(f"資料集 {run['dataset']}，池化 {run['model']}")
    print(f"  checkpoint 嵌入維度：{payload['embedding_dim']}（預期 {EMBEDDING_DIM}）")
    print(f"  目標模型測試準確率：{payload['test_acc']:.3f}")
    print(f"  攻擊測試嵌入形狀：{tuple(stored['target_test_emb'].shape)}")
    attack_path = root / "property_attack.pt"
    if attack_path.exists() and "test_num_nodes" in stored:
        attack = torch.load(attack_path, map_location="cpu", weights_only=False)
        model = MultiTaskMLP(attack["in_dim"], attack["properties"], attack["num_classes"])
        model.load_state_dict(attack["state_dict"])
        model.eval()
        sample = torch.tensor(stored["target_test_emb"][:5], dtype=torch.float32)
        with torch.no_grad():
            outputs = model(sample)
        print("  現場屬性推論（前 5 張測試圖，bucket 預測 / 真實 bucket）：")
        for name in ("num_nodes", "density"):
            if name not in outputs:
                continue
            pred = outputs[name].argmax(dim=1).numpy()
            truth = digitize(stored[f"test_{name}"][:5], np.asarray(attack["bins"][name]))
            print(f"    {name}: pred={pred.tolist()} true={truth.tolist()}")
    if pause:
        time.sleep(pause)


def _print_table(runs: list[dict]) -> None:
    print(f"{'dataset':<12} {'model':<12} {'dim':>4} {'target acc':>10}")
    for run in runs:
        if "error" in run:
            print(f"{run.get('dataset', '?'):<12} ERROR {run['error']}")
            continue
        print(f"{run['dataset']:<12} {run['model']:<12} {run['embedding_dim']:>4} {run['target_test_acc']:>10.3f}")


def _print_property(runs: list[dict]) -> None:
    print(f"{'dataset':<10} {'model':<12} {'bins':>4} {'property':<12} {'acc':>6} {'majority':>8} {'repo':>6}")
    for run in runs:
        if "property" not in run:
            continue
        for bins, block in run["property"].items():
            for prop in PROPERTIES:
                base = block["baseline"][prop]
                print(
                    f"{run['dataset']:<10} {run['model']:<12} {bins:>4} {prop:<12} "
                    f"{block['accuracy'][prop]:>6.3f} {base['majority']:>8.3f} {base['repository_mean_bucket']:>6.3f}"
                )


def _print_subgraph(runs: list[dict]) -> None:
    print(f"{'dataset':<10} {'model':<12} {'sampler':<14} {'ROC AUC':>8}")
    for run in runs:
        for method, metrics in (run.get("subgraph") or {}).items():
            print(f"{run['dataset']:<10} {run['model']:<12} {method:<14} {metrics['roc_auc']:>8.3f}")


def _print_recon(runs: list[dict]) -> None:
    print(f"{'dataset':<10} {'model':<12} {'WL':>6} {'degree':>7} {'cluster':>8} {'between':>8} {'close':>7}")
    for run in runs:
        recon = run.get("reconstruction") or {}
        if not recon or recon.get("skipped"):
            continue
        print(
            f"{run['dataset']:<10} {run['model']:<12} {recon.get('wl_similarity', 0):>6.3f} "
            f"{recon.get('degree_cosine', 0):>7.3f} {recon.get('clustering_cosine', 0):>8.3f} "
            f"{recon.get('betweenness_cosine', 0):>8.3f} {recon.get('closeness_cosine', 0):>7.3f}"
        )


def _print_defense(runs: list[dict]) -> None:
    print("Laplace 絕對尺度（論文式擾動，unaware / aware 屬性準確率）：")
    print(f"{'dataset':<10} {'model':<12} {'scale':>6} {'utility':>8} {'unaware':>8} {'aware':>8}")
    for run in runs:
        defense = run.get("defense") or {}
        for row in defense.get("rows") or []:
            if row["defense"] != "laplace_absolute":
                continue
            print(
                f"{run['dataset']:<10} {run['model']:<12} {float(row['strength']):>6.1f} "
                f"{row['utility']:>8.3f} {row['property_unaware_mean']:>8.3f} {row['property_aware_mean']:>8.3f}"
            )
    print("\n效用預算下的防禦（aware 攻擊越低越好）：")
    for run in runs:
        budgets = (run.get("defense") or {}).get("utility_budgets") or {}
        if not budgets:
            continue
        print(f"  {run['dataset']} / {run['model']}")
        for budget, chosen in budgets.items():
            if chosen is None:
                print(f"    預算 {budget}：沒有同時保住效用的設定")
            else:
                print(
                    f"    預算 {budget}：{chosen['defense']}={chosen['strength']}，"
                    f"utility={chosen['utility']:.3f}，aware property={chosen['property_aware_mean']:.3f}"
                )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="現場展示已儲存的攻擊與防禦結果")
    parser.add_argument("--results", nargs="+", type=Path, default=[Path("results/enzymes")])
    parser.add_argument("--pause", type=float, default=0.0, help="每一段之後暫停的秒數，方便錄影")
    args = parser.parse_args(argv)
    runs = _load_summaries(args.results)
    if not runs:
        raise SystemExit("沒有可展示的 summary.json。請先跑 python -m gnn_leaks.cli run。")

    _section("1. 目標模型與 192 維圖嵌入", args.pause)
    print("每個 checkpoint 都是 GraphSAGE 骨幹加上 MeanPool、DiffPool 或 MinCutPool。")
    print("三層 DenseSAGE 串接後做圖級讀出，嵌入維度是 3 x 64 = 192。")
    _print_table(runs)
    for run in runs:
        if "error" not in run:
            _show_checkpoint(run, args.pause)

    _section("2. 屬性推論：節點數、邊數、密度、直徑、半徑", args.pause)
    print("多任務 MLP 預測等頻分桶。majority 是多數類基線，repo 是參考程式的平均桶基線。")
    _print_property(runs)

    _section("3. 子圖推論：Random Walk、Snowball、Forest Fire", args.pause)
    print("攻擊者只拿到目標圖嵌入，判斷候選子圖是否來自該圖。指標是 ROC AUC。")
    _print_subgraph(runs)

    _section("4. 圖重建：WL 相似度與結構分布", args.pause)
    _print_recon(runs)

    _section("5. Laplace 擾動與四種防禦的效用預算", args.pause)
    print("Laplace、Gaussian、PCA、量化都是嵌入後處理。這裡不宣稱差分隱私。")
    print("aware 攻擊者知道防禦參數，並在同樣處理過的 shadow 嵌入上訓練。")
    _print_defense(runs)

    _section("6. 圖檔", args.pause)
    for root in args.results:
        figure_dir = root / "figures"
        if figure_dir.exists():
            print(f"{figure_dir}:")
            for figure in sorted(figure_dir.glob("*.png")):
                print(f"  {figure}")
    print("\n展示結束。數字與圖都來自已儲存的結果檔，沒有在這支程式裡重新訓練。")


if __name__ == "__main__":
    main()
