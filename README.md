# 針對圖神經網路嵌入的推論攻擊

這個專案移植 Zhang 等人在 USENIX Security 2022 的論文 [Inference Attacks Against Graph Neural Networks](https://www.usenix.org/conference/usenixsecurity22/presentation/zhang-zhikun)，並加上一組防禦比較。

官方程式的原樣快照在 [`reference/`](reference/)。可執行的移植與新增的防禦在 `gnn_leaks/`。差異寫在 [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md)。

防禦是嵌入上的後處理。Laplace 噪聲沒有做敏感度校準，**不是差分隱私保證**。

## 環境

已在 CPython 3.11.18 上跑過。直接依賴與版本在 `requirements.txt`，完整凍結清單在 `requirements.lock`。

```bash
uv python install 3.11
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r requirements.txt \
  --index-url https://download.pytorch.org/whl/cpu \
  --extra-index-url https://pypi.org/simple
```

沒有 GPU 時會使用 CPU。TU 資料集會在第一次執行時下載到 `data/raw/`。

## 目錄

| 路徑 | 內容 |
| --- | --- |
| `reference/` | 未修改的官方程式 |
| `gnn_leaks/` | 目標模型、三種攻擊、防禦與出圖 |
| `configs/` | 種子、分割比例、epoch、防禦網格 |
| `results/` | checkpoint、分割編號、嵌入、原始指標、圖 |
| `demo/present.py` | 讀取已存結果的現場展示 |
| `tests/test_core.py` | 不需要下載資料的行為測試 |

## 跑實驗

設定都是 JSON。種子預設 42。每個資料集的分割編號存在 `results/<run>/<dataset>/split.json`，目標模型存在 `target.pt`。

ENZYMES、三種池化、屬性推論、子圖推論、重建與防禦：

```bash
bash scripts/run_enzymes.sh
```

AIDS 與 NCI1 的同一組比較（ENZYMES 用上一支指令的結果）：

```bash
bash scripts/run_comparative.sh
```

DD 與 OVCAR-8H 的較小設定。DD 會丟掉超過 `max_nodes` 的圖：

```bash
bash scripts/run_extra.sh
```

等同：

```bash
python -m gnn_leaks.cli run --config configs/enzymes.json --output results/enzymes
```

論文腳本裡的 100 個 epoch 可以把 config 的 `target_epochs` 改成 100 再重跑。這次儲存的結果使用較少 epoch，因為訓練在 CPU 上進行。

測試：

```bash
python -m pytest
```

## 三種攻擊

屬性推論從 192 維圖嵌入預測節點數、邊數、密度、直徑、半徑。標籤用訓練集的等頻分桶。結果裡有攻擊準確率、多數類基線，以及官方程式的平均桶基線。

子圖推論判斷候選子圖是否來自目標圖。取樣是 Random Walk、Snowball、Forest Fire。指標是 ROC AUC。

圖重建用解碼器把嵌入還原成鄰接矩陣，再用 WL subtree kernel 與四種結構分布的餘弦相似度評估。

## 防禦

`laplace_absolute` 重現官方程式的 Laplace 擾動。比較組還有以嵌入標準差為單位的 Laplace、Gaussian、PCA 與均勻量化。

- unaware：攻擊模型在乾淨嵌入上訓練，在防禦後的測試嵌入上評估。
- aware：攻擊者知道公開的防禦參數，先處理自己的 shadow 嵌入再訓練。

效用是用釋放嵌入做圖分類的準確率。預算 0.95、0.90、0.80 表示準確率至少要保持未防禦時的該比例。每個預算會留下仍達標、而且 aware 屬性準確率最低的設定。

## 展示

不重新訓練，只讀 checkpoint 與結果檔：

```bash
bash scripts/run_demo.sh
```

錄影時可以在每一段後面停兩秒：

```bash
python demo/present.py --results results/enzymes results/comparative results/extra --pause 2
```

圖在 `results/<run>/figures/`。每個 run 也有 `REPORT.md` 與 `summary.json`。這次 CPU 執行的摘要在 [`docs/REPLICATION.md`](docs/REPLICATION.md)。

## 引用

```
@inproceedings{zhang22usenix,
  author = {Zhikun Zhang and Min Chen and Michael Backes and Yun Shen and Yang Zhang},
  title = {{Inference Attacks Against Graph Neural Networks}},
  booktitle = {USENIX Security Symposium (USENIX Security)},
  year = {2022}
}
```
