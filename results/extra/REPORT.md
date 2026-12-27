# 實驗報告

這些數字來自這次執行的設定，不是論文表格的逐格複製品。
防禦是嵌入後處理，不是差分隱私保證。

## DD / mean_pool

- 嵌入維度：192
- 目標模型測試準確率：0.750
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.000 | 0.500 | 0.000 |
| 4 | num_edges | 0.000 | 0.500 | 0.000 |
| 4 | density | 0.083 | 0.167 | 0.000 |
| 4 | diameter | 0.250 | 0.250 | 0.083 |
| 4 | radius | 0.583 | 0.583 | 0.167 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.632 | 0.500 |

### 防禦

- 未防禦的下游準確率：0.750
- 未防禦的屬性推論平均準確率：0.183

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.750 | 0.183 | 0.183 |
| laplace_absolute | 0.0 | 0.750 | 0.183 | 0.183 |
| laplace_absolute | 1.0 | 0.583 | 0.367 | 0.300 |
| laplace_absolute | 5.0 | 0.833 | 0.200 | 0.317 |
| laplace_absolute | 10.0 | 0.417 | 0.333 | 0.300 |
| laplace | 0.5 | 0.750 | 0.250 | 0.217 |
| gaussian | 0.5 | 0.750 | 0.233 | 0.200 |
| laplace | 1.0 | 0.750 | 0.217 | 0.267 |
| gaussian | 1.0 | 0.750 | 0.283 | 0.233 |
| pca | 32 | 0.750 | 0.200 | 0.183 |
| pca | 8 | 0.750 | 0.200 | 0.183 |
| quantize | 4 | 0.750 | 0.200 | 0.183 |
| quantize | 1 | 0.750 | 0.200 | 0.200 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：laplace_absolute strength=0.0，utility=0.750，aware=0.183
- 預算 0.8：laplace_absolute strength=0.0，utility=0.750，aware=0.183

## DD / diff_pool

- 嵌入維度：192
- 目標模型測試準確率：0.750
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.500 | 0.500 | 0.000 |
| 4 | num_edges | 0.167 | 0.500 | 0.000 |
| 4 | density | 0.333 | 0.167 | 0.000 |
| 4 | diameter | 0.500 | 0.250 | 0.083 |
| 4 | radius | 0.583 | 0.583 | 0.167 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.549 | 0.500 |

### 防禦

- 未防禦的下游準確率：0.750
- 未防禦的屬性推論平均準確率：0.417

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.750 | 0.417 | 0.417 |
| laplace_absolute | 0.0 | 0.750 | 0.417 | 0.417 |
| laplace_absolute | 1.0 | 0.750 | 0.350 | 0.400 |
| laplace_absolute | 5.0 | 0.750 | 0.167 | 0.367 |
| laplace_absolute | 10.0 | 0.417 | 0.333 | 0.217 |
| laplace | 0.5 | 0.750 | 0.283 | 0.417 |
| gaussian | 0.5 | 0.750 | 0.317 | 0.350 |
| laplace | 1.0 | 0.750 | 0.367 | 0.317 |
| gaussian | 1.0 | 0.750 | 0.233 | 0.333 |
| pca | 32 | 0.750 | 0.483 | 0.417 |
| pca | 8 | 0.750 | 0.483 | 0.417 |
| quantize | 4 | 0.750 | 0.417 | 0.417 |
| quantize | 1 | 0.750 | 0.417 | 0.350 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：laplace_absolute strength=5.0，utility=0.750，aware=0.167
- 預算 0.8：laplace_absolute strength=5.0，utility=0.750，aware=0.167

## DD / mincut_pool

- 嵌入維度：192
- 目標模型測試準確率：0.750
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.000 | 0.500 | 0.000 |
| 4 | num_edges | 0.000 | 0.500 | 0.000 |
| 4 | density | 0.333 | 0.167 | 0.000 |
| 4 | diameter | 0.250 | 0.250 | 0.083 |
| 4 | radius | 0.583 | 0.583 | 0.167 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.472 | 0.458 |

### 防禦

- 未防禦的下游準確率：0.750
- 未防禦的屬性推論平均準確率：0.233

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.750 | 0.233 | 0.233 |
| laplace_absolute | 0.0 | 0.750 | 0.233 | 0.233 |
| laplace_absolute | 1.0 | 0.750 | 0.350 | 0.433 |
| laplace_absolute | 5.0 | 0.833 | 0.183 | 0.417 |
| laplace_absolute | 10.0 | 0.417 | 0.333 | 0.283 |
| laplace | 0.5 | 0.750 | 0.183 | 0.250 |
| gaussian | 0.5 | 0.750 | 0.200 | 0.233 |
| laplace | 1.0 | 0.750 | 0.317 | 0.317 |
| gaussian | 1.0 | 0.750 | 0.317 | 0.283 |
| pca | 32 | 0.750 | 0.517 | 0.233 |
| pca | 8 | 0.750 | 0.467 | 0.233 |
| quantize | 4 | 0.750 | 0.517 | 0.233 |
| quantize | 1 | 0.750 | 0.500 | 0.233 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：laplace_absolute strength=5.0，utility=0.833，aware=0.183
- 預算 0.8：laplace_absolute strength=5.0，utility=0.833，aware=0.183

## OVCAR-8H / mean_pool

- 嵌入維度：192
- 目標模型測試準確率：0.500
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.250 | 0.167 | 0.250 |
| 4 | num_edges | 0.333 | 0.333 | 0.250 |
| 4 | density | 0.250 | 0.167 | 0.250 |
| 4 | diameter | 0.417 | 0.417 | 0.250 |
| 4 | radius | 0.333 | 0.417 | 0.250 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.458 | 0.500 |

### 防禦

- 未防禦的下游準確率：0.500
- 未防禦的屬性推論平均準確率：0.317

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.500 | 0.317 | 0.317 |
| laplace_absolute | 0.0 | 0.500 | 0.317 | 0.317 |
| laplace_absolute | 1.0 | 0.333 | 0.283 | 0.300 |
| laplace_absolute | 5.0 | 0.167 | 0.250 | 0.250 |
| laplace_absolute | 10.0 | 0.250 | 0.167 | 0.333 |
| laplace | 0.5 | 0.500 | 0.300 | 0.383 |
| gaussian | 0.5 | 0.500 | 0.300 | 0.283 |
| laplace | 1.0 | 0.583 | 0.300 | 0.350 |
| gaussian | 1.0 | 0.500 | 0.283 | 0.317 |
| pca | 32 | 0.500 | 0.383 | 0.317 |
| pca | 8 | 0.500 | 0.367 | 0.317 |
| quantize | 4 | 0.500 | 0.383 | 0.317 |
| quantize | 1 | 0.500 | 0.383 | 0.400 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：gaussian strength=1.0，utility=0.500，aware=0.283
- 預算 0.8：gaussian strength=1.0，utility=0.500，aware=0.283

## OVCAR-8H / diff_pool

- 嵌入維度：192
- 目標模型測試準確率：0.500
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.250 | 0.167 | 0.250 |
| 4 | num_edges | 0.167 | 0.333 | 0.250 |
| 4 | density | 0.250 | 0.167 | 0.250 |
| 4 | diameter | 0.333 | 0.417 | 0.250 |
| 4 | radius | 0.417 | 0.417 | 0.250 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.514 | 0.500 |

### 防禦

- 未防禦的下游準確率：0.833
- 未防禦的屬性推論平均準確率：0.283

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.833 | 0.283 | 0.283 |
| laplace_absolute | 0.0 | 0.833 | 0.283 | 0.283 |
| laplace_absolute | 1.0 | 0.500 | 0.350 | 0.283 |
| laplace_absolute | 5.0 | 0.333 | 0.333 | 0.283 |
| laplace_absolute | 10.0 | 0.250 | 0.183 | 0.233 |
| laplace | 0.5 | 0.500 | 0.283 | 0.283 |
| gaussian | 0.5 | 0.583 | 0.283 | 0.283 |
| laplace | 1.0 | 0.667 | 0.250 | 0.250 |
| gaussian | 1.0 | 0.583 | 0.200 | 0.317 |
| pca | 32 | 0.750 | 0.283 | 0.283 |
| pca | 8 | 0.833 | 0.283 | 0.283 |
| quantize | 4 | 0.750 | 0.317 | 0.283 |
| quantize | 1 | 0.833 | 0.333 | 0.283 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：laplace_absolute strength=0.0，utility=0.833，aware=0.283
- 預算 0.8：laplace strength=1.0，utility=0.667，aware=0.250

## OVCAR-8H / mincut_pool

- 嵌入維度：192
- 目標模型測試準確率：0.500
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 4 | num_nodes | 0.250 | 0.167 | 0.250 |
| 4 | num_edges | 0.250 | 0.333 | 0.250 |
| 4 | density | 0.167 | 0.167 | 0.250 |
| 4 | diameter | 0.417 | 0.417 | 0.250 |
| 4 | radius | 0.333 | 0.417 | 0.250 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.486 | 0.500 |

### 防禦

- 未防禦的下游準確率：0.750
- 未防禦的屬性推論平均準確率：0.283

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.750 | 0.283 | 0.283 |
| laplace_absolute | 0.0 | 0.750 | 0.283 | 0.283 |
| laplace_absolute | 1.0 | 0.333 | 0.267 | 0.250 |
| laplace_absolute | 5.0 | 0.167 | 0.250 | 0.300 |
| laplace_absolute | 10.0 | 0.250 | 0.183 | 0.350 |
| laplace | 0.5 | 0.500 | 0.283 | 0.350 |
| gaussian | 0.5 | 0.667 | 0.283 | 0.300 |
| laplace | 1.0 | 0.667 | 0.300 | 0.233 |
| gaussian | 1.0 | 0.417 | 0.283 | 0.333 |
| pca | 32 | 0.750 | 0.300 | 0.283 |
| pca | 8 | 0.750 | 0.283 | 0.283 |
| quantize | 4 | 0.750 | 0.333 | 0.283 |
| quantize | 1 | 0.917 | 0.300 | 0.283 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.9：laplace_absolute strength=0.0，utility=0.750，aware=0.283
- 預算 0.8：laplace_absolute strength=0.0，utility=0.750，aware=0.283
