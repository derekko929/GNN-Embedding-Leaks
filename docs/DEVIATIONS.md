# 與論文及官方程式的差異

官方程式原樣放在 `reference/`，對應上游提交 `be097c4`。可執行的移植與比較防禦在 `gnn_leaks/`。下面每一項都是有意保留的行為，或是為了在 Python 3.11 與目前的 PyTorch Geometric 上跑起來而做的修改。

這次儲存的數字是 CPU 上的有限次訓練，不是 USENIX Security 2022 論文表格的逐格複製品。

## 環境

- 測試用的直譯器是 CPython 3.11.18。
- PyTorch 2.15.0 CPU、PyTorch Geometric 2.8.1。版本寫在 `requirements.txt` 與 `requirements.lock`。
- 官方程式使用已移除的 `DenseDataLoader`，以及 `dataset.data` 這類舊資料介面。移植改為自行把圖零填充成稠密張量，再用自訂 batch。
- `reference/main.py` 會匯入不存在的 `dispatcher_shell` 與 `exp.exp_defense_adv_train`。這兩個入口沒有移植。使用者要求的 Laplace 防禦有做；對抗訓練防禦不在這次範圍。

## 目標模型

- 骨幹仍是三層 `DenseSAGEConv`。`lin=False` 時三層輸出串接，隱藏寬度 64，圖嵌入是 192 維。
- PyG 2.8 的 `DenseSAGEConv` 不再有 `add_loop` 參數。它對鄰居取平均，再加一個根節點線性變換。官方 `GNN.forward` 其實也沒有使用它存下來的 `add_loop`。
- 圖嵌入使用官方的未遮罩平均。零填充會讓嵌入的尺度帶有節點數資訊，這是屬性推論能預測節點數的原因之一，所以沒有改成遮罩平均。
- 官方訓練迴圈有算出 DiffPool 的 link / entropy loss，以及 MinCut 的 cut / orthogonality loss，但沒有加進總損失。儲存的實驗把 `use_aux_loss` 設為 true，因為這兩種池化在論文裡包含這些項。設成 false 就可以回到官方迴圈。
- 訓練時梯度範數裁到 5，避免池化損失讓 CPU 訓練溢出。
- 官方 MeanPool、DiffPool、MinCut 的學習率與 weight decay 保留：DiffPool 是 Adam `1e-3`；另外兩個是 Adam `5e-4`、weight decay `1e-4`。

## 資料與分割

- 圖若超過 `max_nodes`、少於 2 個節點，或沒有邊，會被丟掉。DD 的中位節點數約 241，`max_nodes=80` 只留下小圖，不能當成論文裡的完整 DD。
- 若保留的圖多於 `max_graphs`，會依標籤分層抽樣。OVCAR-8H 約有 38437 張多數類與 2079 張少數類，均匀抽 50 張幾乎一定只剩一個類別。
- `OVCAR-8H` 的節點特徵裁到前 65 維，和 `reference/lib_dataset/data_store.py` 一樣。
- 直徑與半徑在不連通圖上需要先補邊。官方程式隨機補邊。這裡把每個連通分量裡編號最小的節點依序連起來，結果不依賴亂數。補邊只用於這兩個屬性，不進入模型輸入。
- 官方預設 `shadow_ratio=0`，攻擊訓練與測試都用同一個目標模型的嵌入。儲存的實驗使用 target 0.4、shadow 0.2、attack-train 0.2，其餘為 attack-test，種子 42。攻擊模型在 shadow 嵌入上訓練，在目標模型的測試嵌入上評估。分割編號存在各資料集的 `split.json`。

## 屬性推論

- 五個屬性與等頻分桶公式跟 `reference/lib_property_infer/attack.py` 的 `_generate_bin` 相同。分桶數沿用官方腳本的 2、4、6、8；比較實驗使用其中的子集，寫在對應的 config。
- 官方多任務網路是兩層線性層、沒有激活，而且先 softmax 再丟進 `cross_entropy`。移植加上 ReLU，並直接用 logits 訓練。這才是論文所說的多任務 MLP。
- 官方基線把「訓練標籤的平均值」再次用屬性分桶邊界做 digitize，再除以訓練集大小。移植同時報告這個公式、把分母改成測試集大小的版本，以及多數類基線。

## 子圖推論

- 官方用 `littleballoffur` 的 Random Walk、Snowball、Forest Fire。這裡用 NetworkX 重寫。Forest Fire 的燃燒機率是套件預設的 0.4，燃燒個數來自 geometric 分布。若取樣在達到目標節點數前停住，會用尚未選到的節點補滿，官方程式沒有這一步。
- 正例子圖來自目標圖，負例子圖來自另一批圖，和官方的正負集合切法相同。
- 官方的 `element_l2` 其實是兩個嵌入的絕對差。移植沿用這個定義。
- 子圖編碼器是同一個池化家族的新網路，和攻擊 MLP 一起訓練，不共用目標模型的權重。

## 圖重建

- 官方 GraphVAE 用四階的圖匹配損失，再對解碼機率做 Bernoulli 抽樣。那個純 Python 匹配在這個環境裡不適合當作預設路徑。
- 移植凍結目標模型，只訓練解碼器，把 192 維嵌入映到上三角鄰接矩陣。這對應官方的 fine-tune 路徑，但損失是遮罩後的 BCE-with-logits，沒有匹配。重建時以 0.5 閾值二值化，而不是 Bernoulli 抽樣，因此同一種子會得到同一張圖。
- 評估使用正規化的 WL subtree kernel（初始顏色是度數，10 輪），以及度數、聚類係數、介數中心性、接近中心性的直方圖餘弦相似度。另外報告精確同構比例。官方的 WL 實作依賴 DGL，這裡沒有依賴 DGL。

## 防禦

- Laplace 絕對尺度重現官方的 `laplace(0, scale)`，尺度含 0、0.5、1、2、5、10。這不是差分隱私的 ε，沒有敏感度校準，也不提供隱私會計。
- 比較實驗另有：以校正集標準差為單位的 Laplace、同樣單位的 Gaussian、PCA 重建回原維度、以及依校正集每維 min/max 做的均勻量化。
- 校正集是目標模型在目標訓練分割上的嵌入。防禦參數視為公開。defense-aware 攻擊者把同一組參數用到自己的 shadow 嵌入上再訓練；unaware 攻擊者只在乾淨 shadow 嵌入上訓練，再攻擊被防禦的測試嵌入。
- 下游效用是一個 MLP，用目標模型的 attack-train 嵌入預測圖類別，在 attack-test 上計算準確率。官方防禦程式把這兩組集合對調，這裡改成訓練集訓練、測試集測試。
- 效用預算是未防禦準確率的 0.95、0.90、0.80。在仍達到預算的設定裡，留下 defense-aware 屬性準確率最低的那個。
- 子圖防禦只在 ENZYMES 的 MeanPool 上，對少數強度重訓攻擊器。其餘模型的比較以防禦後的屬性推論為準。

## 沒有做的部分

- 跨架構遷移（例如在 MeanPool 上訓練攻擊、拿去攻擊 DiffPool）沒有跑。
- 官方預設的 100 個 epoch、以及不做 `max_nodes` 過濾的完整 DD，沒有在這台 CPU 上重跑。把 config 裡的 `target_epochs` 改成 100、放寬 `max_nodes` 與 `max_graphs` 就可以沿同一支程式擴大規模。
