# 實驗報告

這些數字來自這次執行的設定，不是論文表格的逐格複製品。
防禦是嵌入後處理，不是差分隱私保證。

## ENZYMES / mean_pool

- 嵌入維度：192
- 目標模型測試準確率：0.452
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.629 | 0.597 | 0.403 |
| 2 | num_edges | 0.548 | 0.468 | 0.532 |
| 2 | density | 0.581 | 0.597 | 0.403 |
| 2 | diameter | 0.742 | 0.758 | 0.242 |
| 2 | radius | 0.742 | 0.758 | 0.242 |
| 4 | num_nodes | 0.339 | 0.226 | 0.242 |
| 4 | num_edges | 0.355 | 0.355 | 0.258 |
| 4 | density | 0.419 | 0.323 | 0.242 |
| 4 | diameter | 0.565 | 0.355 | 0.210 |
| 4 | radius | 0.565 | 0.516 | 0.145 |
| 6 | num_nodes | 0.177 | 0.145 | 0.177 |
| 6 | num_edges | 0.161 | 0.161 | 0.161 |
| 6 | density | 0.226 | 0.113 | 0.161 |
| 6 | diameter | 0.355 | 0.242 | 0.145 |
| 6 | radius | 0.290 | 0.242 | 0.145 |
| 8 | num_nodes | 0.194 | 0.129 | 0.113 |
| 8 | num_edges | 0.226 | 0.194 | 0.113 |
| 8 | density | 0.210 | 0.145 | 0.145 |
| 8 | diameter | 0.258 | 0.242 | 0.145 |
| 8 | radius | 0.419 | 0.242 | 0.097 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.680 | 0.516 |
| snowball | 0.661 | 0.548 |
| forest_fire | 0.652 | 0.524 |

### 圖重建

- WL similarity：0.136
- degree cosine：0.337
- clustering cosine：0.223
- betweenness cosine：0.911
- closeness cosine：0.416
- isomorphism rate：0.067

### 防禦

- 未防禦的下游準確率：0.371
- 未防禦的屬性推論平均準確率：0.448

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.371 | 0.448 | 0.448 |
| laplace_absolute | 0.0 | 0.371 | 0.448 | 0.448 |
| laplace_absolute | 0.5 | 0.274 | 0.313 | 0.361 |
| laplace_absolute | 1.0 | 0.210 | 0.294 | 0.332 |
| laplace_absolute | 2.0 | 0.210 | 0.290 | 0.242 |
| laplace_absolute | 5.0 | 0.194 | 0.335 | 0.239 |
| laplace_absolute | 10.0 | 0.177 | 0.258 | 0.216 |
| laplace | 0.1 | 0.371 | 0.426 | 0.452 |
| gaussian | 0.1 | 0.371 | 0.384 | 0.445 |
| laplace | 0.25 | 0.403 | 0.348 | 0.419 |
| gaussian | 0.25 | 0.355 | 0.397 | 0.455 |
| laplace | 0.5 | 0.290 | 0.361 | 0.439 |
| gaussian | 0.5 | 0.339 | 0.387 | 0.400 |
| laplace | 1.0 | 0.226 | 0.281 | 0.345 |
| gaussian | 1.0 | 0.274 | 0.365 | 0.390 |
| laplace | 2.0 | 0.161 | 0.335 | 0.371 |
| gaussian | 2.0 | 0.145 | 0.313 | 0.355 |
| pca | 128 | 0.355 | 0.429 | 0.452 |
| pca | 64 | 0.355 | 0.419 | 0.455 |
| pca | 32 | 0.339 | 0.394 | 0.442 |
| pca | 16 | 0.355 | 0.348 | 0.439 |
| pca | 8 | 0.290 | 0.335 | 0.419 |
| quantize | 8 | 0.387 | 0.423 | 0.448 |
| quantize | 4 | 0.371 | 0.406 | 0.435 |
| quantize | 2 | 0.355 | 0.432 | 0.423 |
| quantize | 1 | 0.274 | 0.319 | 0.294 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：laplace strength=0.25，utility=0.403，aware=0.348
- 預算 0.9：laplace strength=0.25，utility=0.403，aware=0.348
- 預算 0.8：laplace strength=0.25，utility=0.403，aware=0.348

## ENZYMES / diff_pool

- 嵌入維度：192
- 目標模型測試準確率：0.435
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.645 | 0.597 | 0.403 |
| 2 | num_edges | 0.532 | 0.468 | 0.532 |
| 2 | density | 0.629 | 0.597 | 0.403 |
| 2 | diameter | 0.726 | 0.758 | 0.242 |
| 2 | radius | 0.742 | 0.758 | 0.242 |
| 4 | num_nodes | 0.371 | 0.226 | 0.242 |
| 4 | num_edges | 0.403 | 0.355 | 0.258 |
| 4 | density | 0.355 | 0.323 | 0.242 |
| 4 | diameter | 0.452 | 0.355 | 0.210 |
| 4 | radius | 0.452 | 0.516 | 0.145 |
| 6 | num_nodes | 0.226 | 0.145 | 0.177 |
| 6 | num_edges | 0.097 | 0.161 | 0.161 |
| 6 | density | 0.274 | 0.113 | 0.161 |
| 6 | diameter | 0.210 | 0.242 | 0.145 |
| 6 | radius | 0.242 | 0.242 | 0.145 |
| 8 | num_nodes | 0.226 | 0.129 | 0.113 |
| 8 | num_edges | 0.161 | 0.194 | 0.113 |
| 8 | density | 0.210 | 0.145 | 0.145 |
| 8 | diameter | 0.194 | 0.242 | 0.145 |
| 8 | radius | 0.226 | 0.242 | 0.097 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.450 | 0.435 |
| snowball | 0.379 | 0.403 |
| forest_fire | 0.379 | 0.411 |

### 圖重建

- WL similarity：0.223
- degree cosine：0.668
- clustering cosine：0.379
- betweenness cosine：0.883
- closeness cosine：0.671
- isomorphism rate：0.067

### 防禦

- 未防禦的下游準確率：0.387
- 未防禦的屬性推論平均準確率：0.406

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.387 | 0.406 | 0.406 |
| laplace_absolute | 0.0 | 0.387 | 0.406 | 0.406 |
| laplace_absolute | 0.5 | 0.387 | 0.390 | 0.394 |
| laplace_absolute | 1.0 | 0.355 | 0.323 | 0.361 |
| laplace_absolute | 2.0 | 0.258 | 0.306 | 0.368 |
| laplace_absolute | 5.0 | 0.161 | 0.339 | 0.342 |
| laplace_absolute | 10.0 | 0.161 | 0.277 | 0.235 |
| laplace | 0.1 | 0.403 | 0.348 | 0.381 |
| gaussian | 0.1 | 0.403 | 0.410 | 0.403 |
| laplace | 0.25 | 0.452 | 0.400 | 0.397 |
| gaussian | 0.25 | 0.371 | 0.445 | 0.403 |
| laplace | 0.5 | 0.290 | 0.352 | 0.365 |
| gaussian | 0.5 | 0.387 | 0.355 | 0.406 |
| laplace | 1.0 | 0.242 | 0.277 | 0.381 |
| gaussian | 1.0 | 0.355 | 0.377 | 0.368 |
| laplace | 2.0 | 0.194 | 0.306 | 0.303 |
| gaussian | 2.0 | 0.210 | 0.290 | 0.303 |
| pca | 128 | 0.387 | 0.410 | 0.413 |
| pca | 64 | 0.403 | 0.390 | 0.413 |
| pca | 32 | 0.371 | 0.442 | 0.413 |
| pca | 16 | 0.403 | 0.439 | 0.432 |
| pca | 8 | 0.339 | 0.384 | 0.371 |
| quantize | 8 | 0.387 | 0.400 | 0.403 |
| quantize | 4 | 0.387 | 0.371 | 0.394 |
| quantize | 2 | 0.355 | 0.297 | 0.365 |
| quantize | 1 | 0.403 | 0.265 | 0.371 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：quantize strength=1，utility=0.403，aware=0.265
- 預算 0.9：quantize strength=1，utility=0.403，aware=0.265
- 預算 0.8：quantize strength=1，utility=0.403，aware=0.265

## ENZYMES / mincut_pool

- 嵌入維度：192
- 目標模型測試準確率：0.516
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.419 | 0.597 | 0.403 |
| 2 | num_edges | 0.452 | 0.468 | 0.532 |
| 2 | density | 0.323 | 0.597 | 0.403 |
| 2 | diameter | 0.565 | 0.758 | 0.242 |
| 2 | radius | 0.565 | 0.758 | 0.242 |
| 4 | num_nodes | 0.258 | 0.226 | 0.242 |
| 4 | num_edges | 0.290 | 0.355 | 0.258 |
| 4 | density | 0.258 | 0.323 | 0.242 |
| 4 | diameter | 0.355 | 0.355 | 0.210 |
| 4 | radius | 0.339 | 0.516 | 0.145 |
| 6 | num_nodes | 0.177 | 0.145 | 0.177 |
| 6 | num_edges | 0.177 | 0.161 | 0.161 |
| 6 | density | 0.177 | 0.113 | 0.161 |
| 6 | diameter | 0.194 | 0.242 | 0.145 |
| 6 | radius | 0.210 | 0.242 | 0.145 |
| 8 | num_nodes | 0.097 | 0.129 | 0.113 |
| 8 | num_edges | 0.129 | 0.194 | 0.113 |
| 8 | density | 0.145 | 0.145 | 0.145 |
| 8 | diameter | 0.161 | 0.242 | 0.145 |
| 8 | radius | 0.339 | 0.242 | 0.097 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.292 | 0.347 |
| snowball | 0.469 | 0.476 |
| forest_fire | 0.438 | 0.468 |

### 圖重建

- WL similarity：0.222
- degree cosine：0.669
- clustering cosine：0.501
- betweenness cosine：0.931
- closeness cosine：0.594
- isomorphism rate：0.067

### 防禦

- 未防禦的下游準確率：0.403
- 未防禦的屬性推論平均準確率：0.300

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.403 | 0.300 | 0.300 |
| laplace_absolute | 0.0 | 0.403 | 0.300 | 0.300 |
| laplace_absolute | 0.5 | 0.355 | 0.281 | 0.258 |
| laplace_absolute | 1.0 | 0.290 | 0.252 | 0.261 |
| laplace_absolute | 2.0 | 0.242 | 0.319 | 0.319 |
| laplace_absolute | 5.0 | 0.194 | 0.335 | 0.319 |
| laplace_absolute | 10.0 | 0.145 | 0.281 | 0.310 |
| laplace | 0.1 | 0.387 | 0.306 | 0.300 |
| gaussian | 0.1 | 0.371 | 0.290 | 0.281 |
| laplace | 0.25 | 0.419 | 0.265 | 0.232 |
| gaussian | 0.25 | 0.403 | 0.332 | 0.290 |
| laplace | 0.5 | 0.355 | 0.242 | 0.281 |
| gaussian | 0.5 | 0.403 | 0.290 | 0.284 |
| laplace | 1.0 | 0.339 | 0.248 | 0.281 |
| gaussian | 1.0 | 0.258 | 0.277 | 0.219 |
| laplace | 2.0 | 0.161 | 0.365 | 0.332 |
| gaussian | 2.0 | 0.242 | 0.271 | 0.339 |
| pca | 128 | 0.419 | 0.268 | 0.277 |
| pca | 64 | 0.403 | 0.239 | 0.245 |
| pca | 32 | 0.339 | 0.223 | 0.265 |
| pca | 16 | 0.403 | 0.313 | 0.258 |
| pca | 8 | 0.355 | 0.281 | 0.210 |
| quantize | 8 | 0.403 | 0.290 | 0.294 |
| quantize | 4 | 0.403 | 0.281 | 0.290 |
| quantize | 2 | 0.371 | 0.258 | 0.277 |
| quantize | 1 | 0.323 | 0.310 | 0.329 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：pca strength=64，utility=0.403，aware=0.239
- 預算 0.9：pca strength=64，utility=0.403，aware=0.239
- 預算 0.8：pca strength=32，utility=0.339，aware=0.223
