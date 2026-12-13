# 實驗報告

這些數字來自這次執行的設定，不是論文表格的逐格複製品。
防禦是嵌入後處理，不是差分隱私保證。

## AIDS / mean_pool

- 嵌入維度：192
- 目標模型測試準確率：1.000
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.568 | 0.523 | 0.477 |
| 2 | num_edges | 0.568 | 0.523 | 0.477 |
| 2 | density | 0.636 | 0.432 | 0.432 |
| 2 | diameter | 0.568 | 0.500 | 0.500 |
| 2 | radius | 0.864 | 0.864 | 0.136 |
| 4 | num_nodes | 0.273 | 0.250 | 0.159 |
| 4 | num_edges | 0.295 | 0.295 | 0.318 |
| 4 | density | 0.364 | 0.250 | 0.250 |
| 4 | diameter | 0.250 | 0.250 | 0.227 |
| 4 | radius | 0.364 | 0.614 | 0.136 |
| 8 | num_nodes | 0.182 | 0.273 | 0.159 |
| 8 | num_edges | 0.205 | 0.227 | 0.205 |
| 8 | density | 0.159 | 0.136 | 0.182 |
| 8 | diameter | 0.205 | 0.182 | 0.068 |
| 8 | radius | 0.523 | 0.614 | 0.182 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.604 | 0.602 |
| snowball | 0.682 | 0.636 |
| forest_fire | 0.401 | 0.432 |

### 圖重建

- WL similarity：0.080
- degree cosine：0.472
- clustering cosine：0.960
- betweenness cosine：0.724
- closeness cosine：0.146
- isomorphism rate：0.000

### 防禦

- 未防禦的下游準確率：0.977
- 未防禦的屬性推論平均準確率：0.309

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.977 | 0.309 | 0.309 |
| laplace_absolute | 0.0 | 0.977 | 0.309 | 0.309 |
| laplace_absolute | 1.0 | 0.932 | 0.264 | 0.364 |
| laplace_absolute | 2.0 | 0.909 | 0.336 | 0.314 |
| laplace_absolute | 5.0 | 0.864 | 0.314 | 0.236 |
| laplace_absolute | 10.0 | 0.841 | 0.282 | 0.327 |
| laplace | 0.25 | 0.977 | 0.400 | 0.327 |
| gaussian | 0.25 | 0.977 | 0.423 | 0.300 |
| laplace | 0.5 | 0.977 | 0.350 | 0.318 |
| gaussian | 0.5 | 0.977 | 0.391 | 0.355 |
| laplace | 1.0 | 0.955 | 0.336 | 0.345 |
| gaussian | 1.0 | 0.955 | 0.373 | 0.350 |
| laplace | 2.0 | 0.977 | 0.345 | 0.323 |
| gaussian | 2.0 | 0.977 | 0.273 | 0.318 |
| pca | 64 | 0.977 | 0.436 | 0.295 |
| pca | 32 | 0.977 | 0.409 | 0.295 |
| pca | 8 | 1.000 | 0.409 | 0.314 |
| quantize | 8 | 1.000 | 0.400 | 0.309 |
| quantize | 4 | 1.000 | 0.418 | 0.305 |
| quantize | 1 | 0.977 | 0.309 | 0.391 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：laplace_absolute strength=1.0，utility=0.932，aware=0.264
- 預算 0.9：laplace_absolute strength=1.0，utility=0.932，aware=0.264
- 預算 0.8：laplace_absolute strength=1.0，utility=0.932，aware=0.264

## AIDS / diff_pool

- 嵌入維度：192
- 目標模型測試準確率：0.955
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.682 | 0.523 | 0.477 |
| 2 | num_edges | 0.682 | 0.523 | 0.477 |
| 2 | density | 0.682 | 0.432 | 0.432 |
| 2 | diameter | 0.614 | 0.500 | 0.500 |
| 2 | radius | 0.864 | 0.864 | 0.136 |
| 4 | num_nodes | 0.432 | 0.250 | 0.159 |
| 4 | num_edges | 0.386 | 0.295 | 0.318 |
| 4 | density | 0.386 | 0.250 | 0.250 |
| 4 | diameter | 0.273 | 0.250 | 0.227 |
| 4 | radius | 0.364 | 0.614 | 0.136 |
| 8 | num_nodes | 0.227 | 0.273 | 0.159 |
| 8 | num_edges | 0.341 | 0.227 | 0.205 |
| 8 | density | 0.205 | 0.136 | 0.182 |
| 8 | diameter | 0.227 | 0.182 | 0.068 |
| 8 | radius | 0.318 | 0.614 | 0.182 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.454 | 0.455 |
| snowball | 0.418 | 0.398 |
| forest_fire | 0.422 | 0.420 |

### 圖重建

- WL similarity：0.122
- degree cosine：0.579
- clustering cosine：0.960
- betweenness cosine：0.751
- closeness cosine：0.257
- isomorphism rate：0.000

### 防禦

- 未防禦的下游準確率：0.955
- 未防禦的屬性推論平均準確率：0.368

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.955 | 0.368 | 0.368 |
| laplace_absolute | 0.0 | 0.955 | 0.368 | 0.368 |
| laplace_absolute | 1.0 | 0.977 | 0.282 | 0.291 |
| laplace_absolute | 2.0 | 0.932 | 0.350 | 0.255 |
| laplace_absolute | 5.0 | 0.977 | 0.268 | 0.205 |
| laplace_absolute | 10.0 | 0.818 | 0.341 | 0.286 |
| laplace | 0.25 | 0.955 | 0.277 | 0.391 |
| gaussian | 0.25 | 0.955 | 0.327 | 0.345 |
| laplace | 0.5 | 0.977 | 0.305 | 0.355 |
| gaussian | 0.5 | 0.955 | 0.350 | 0.341 |
| laplace | 1.0 | 1.000 | 0.359 | 0.273 |
| gaussian | 1.0 | 0.977 | 0.336 | 0.341 |
| laplace | 2.0 | 0.932 | 0.291 | 0.282 |
| gaussian | 2.0 | 1.000 | 0.255 | 0.245 |
| pca | 64 | 0.955 | 0.373 | 0.391 |
| pca | 32 | 0.955 | 0.382 | 0.400 |
| pca | 8 | 0.977 | 0.409 | 0.386 |
| quantize | 8 | 0.932 | 0.373 | 0.368 |
| quantize | 4 | 0.932 | 0.377 | 0.386 |
| quantize | 1 | 0.955 | 0.264 | 0.309 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：gaussian strength=2.0，utility=1.000，aware=0.255
- 預算 0.9：gaussian strength=2.0，utility=1.000，aware=0.255
- 預算 0.8：gaussian strength=2.0，utility=1.000，aware=0.255

## AIDS / mincut_pool

- 嵌入維度：192
- 目標模型測試準確率：0.977
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.500 | 0.523 | 0.477 |
| 2 | num_edges | 0.455 | 0.523 | 0.477 |
| 2 | density | 0.409 | 0.432 | 0.432 |
| 2 | diameter | 0.409 | 0.500 | 0.500 |
| 2 | radius | 0.864 | 0.864 | 0.136 |
| 4 | num_nodes | 0.205 | 0.250 | 0.159 |
| 4 | num_edges | 0.227 | 0.295 | 0.318 |
| 4 | density | 0.182 | 0.250 | 0.250 |
| 4 | diameter | 0.114 | 0.250 | 0.227 |
| 4 | radius | 0.136 | 0.614 | 0.136 |
| 8 | num_nodes | 0.205 | 0.273 | 0.159 |
| 8 | num_edges | 0.227 | 0.227 | 0.205 |
| 8 | density | 0.023 | 0.136 | 0.182 |
| 8 | diameter | 0.091 | 0.182 | 0.068 |
| 8 | radius | 0.364 | 0.614 | 0.182 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.394 | 0.386 |
| snowball | 0.426 | 0.489 |
| forest_fire | 0.382 | 0.409 |

### 圖重建

- WL similarity：0.147
- degree cosine：0.596
- clustering cosine：0.963
- betweenness cosine：0.750
- closeness cosine：0.289
- isomorphism rate：0.033

### 防禦

- 未防禦的下游準確率：0.977
- 未防禦的屬性推論平均準確率：0.173

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.977 | 0.173 | 0.173 |
| laplace_absolute | 0.0 | 0.977 | 0.173 | 0.173 |
| laplace_absolute | 1.0 | 0.977 | 0.236 | 0.223 |
| laplace_absolute | 2.0 | 0.955 | 0.314 | 0.218 |
| laplace_absolute | 5.0 | 0.886 | 0.305 | 0.259 |
| laplace_absolute | 10.0 | 0.841 | 0.300 | 0.250 |
| laplace | 0.25 | 0.977 | 0.209 | 0.186 |
| gaussian | 0.25 | 0.977 | 0.218 | 0.191 |
| laplace | 0.5 | 0.977 | 0.264 | 0.241 |
| gaussian | 0.5 | 0.977 | 0.250 | 0.205 |
| laplace | 1.0 | 0.932 | 0.336 | 0.195 |
| gaussian | 1.0 | 0.977 | 0.250 | 0.200 |
| laplace | 2.0 | 0.886 | 0.264 | 0.232 |
| gaussian | 2.0 | 0.977 | 0.245 | 0.223 |
| pca | 64 | 0.977 | 0.177 | 0.191 |
| pca | 32 | 0.977 | 0.209 | 0.200 |
| pca | 8 | 0.977 | 0.223 | 0.195 |
| quantize | 8 | 0.955 | 0.186 | 0.177 |
| quantize | 4 | 0.955 | 0.200 | 0.168 |
| quantize | 1 | 0.955 | 0.168 | 0.195 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：quantize strength=1，utility=0.955，aware=0.168
- 預算 0.9：quantize strength=1，utility=0.955，aware=0.168
- 預算 0.8：quantize strength=1，utility=0.955，aware=0.168

## NCI1 / mean_pool

- 嵌入維度：192
- 目標模型測試準確率：0.705
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.568 | 0.432 | 0.568 |
| 2 | num_edges | 0.523 | 0.500 | 0.500 |
| 2 | density | 0.591 | 0.409 | 0.591 |
| 2 | diameter | 0.523 | 0.568 | 0.432 |
| 2 | radius | 0.636 | 0.591 | 0.591 |
| 4 | num_nodes | 0.432 | 0.341 | 0.318 |
| 4 | num_edges | 0.295 | 0.364 | 0.273 |
| 4 | density | 0.318 | 0.091 | 0.318 |
| 4 | diameter | 0.364 | 0.250 | 0.318 |
| 4 | radius | 0.409 | 0.409 | 0.273 |
| 8 | num_nodes | 0.159 | 0.136 | 0.227 |
| 8 | num_edges | 0.114 | 0.136 | 0.114 |
| 8 | density | 0.068 | 0.045 | 0.136 |
| 8 | diameter | 0.227 | 0.091 | 0.182 |
| 8 | radius | 0.136 | 0.182 | 0.227 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.576 | 0.500 |
| snowball | 0.646 | 0.534 |
| forest_fire | 0.566 | 0.568 |

### 圖重建

- WL similarity：0.070
- degree cosine：0.237
- clustering cosine：1.000
- betweenness cosine：0.687
- closeness cosine：0.059
- isomorphism rate：0.000

### 防禦

- 未防禦的下游準確率：0.682
- 未防禦的屬性推論平均準確率：0.364

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.682 | 0.364 | 0.364 |
| laplace_absolute | 0.0 | 0.682 | 0.364 | 0.364 |
| laplace_absolute | 1.0 | 0.545 | 0.336 | 0.332 |
| laplace_absolute | 2.0 | 0.568 | 0.336 | 0.295 |
| laplace_absolute | 5.0 | 0.523 | 0.245 | 0.286 |
| laplace_absolute | 10.0 | 0.409 | 0.286 | 0.364 |
| laplace | 0.25 | 0.727 | 0.459 | 0.359 |
| gaussian | 0.25 | 0.727 | 0.414 | 0.373 |
| laplace | 0.5 | 0.795 | 0.373 | 0.332 |
| gaussian | 0.5 | 0.705 | 0.359 | 0.400 |
| laplace | 1.0 | 0.659 | 0.295 | 0.286 |
| gaussian | 1.0 | 0.614 | 0.373 | 0.341 |
| laplace | 2.0 | 0.545 | 0.277 | 0.309 |
| gaussian | 2.0 | 0.591 | 0.318 | 0.341 |
| pca | 64 | 0.727 | 0.336 | 0.364 |
| pca | 32 | 0.727 | 0.323 | 0.359 |
| pca | 8 | 0.773 | 0.405 | 0.359 |
| quantize | 8 | 0.727 | 0.314 | 0.364 |
| quantize | 4 | 0.727 | 0.309 | 0.368 |
| quantize | 1 | 0.636 | 0.345 | 0.345 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：laplace strength=1.0，utility=0.659，aware=0.295
- 預算 0.9：laplace strength=1.0，utility=0.659，aware=0.295
- 預算 0.8：laplace strength=2.0，utility=0.545，aware=0.277

## NCI1 / diff_pool

- 嵌入維度：192
- 目標模型測試準確率：0.727
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.386 | 0.432 | 0.568 |
| 2 | num_edges | 0.409 | 0.500 | 0.500 |
| 2 | density | 0.341 | 0.409 | 0.591 |
| 2 | diameter | 0.386 | 0.568 | 0.432 |
| 2 | radius | 0.295 | 0.591 | 0.591 |
| 4 | num_nodes | 0.250 | 0.341 | 0.318 |
| 4 | num_edges | 0.227 | 0.364 | 0.273 |
| 4 | density | 0.205 | 0.091 | 0.318 |
| 4 | diameter | 0.205 | 0.250 | 0.318 |
| 4 | radius | 0.295 | 0.409 | 0.273 |
| 8 | num_nodes | 0.114 | 0.136 | 0.227 |
| 8 | num_edges | 0.114 | 0.136 | 0.114 |
| 8 | density | 0.159 | 0.045 | 0.136 |
| 8 | diameter | 0.159 | 0.091 | 0.182 |
| 8 | radius | 0.136 | 0.182 | 0.227 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.466 | 0.523 |
| snowball | 0.492 | 0.455 |
| forest_fire | 0.533 | 0.545 |

### 圖重建

- WL similarity：0.242
- degree cosine：0.745
- clustering cosine：0.990
- betweenness cosine：0.795
- closeness cosine：0.447
- isomorphism rate：0.000

### 防禦

- 未防禦的下游準確率：0.568
- 未防禦的屬性推論平均準確率：0.236

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.568 | 0.236 | 0.236 |
| laplace_absolute | 0.0 | 0.568 | 0.236 | 0.236 |
| laplace_absolute | 1.0 | 0.545 | 0.305 | 0.300 |
| laplace_absolute | 2.0 | 0.659 | 0.323 | 0.214 |
| laplace_absolute | 5.0 | 0.432 | 0.232 | 0.355 |
| laplace_absolute | 10.0 | 0.432 | 0.291 | 0.191 |
| laplace | 0.25 | 0.500 | 0.268 | 0.223 |
| gaussian | 0.25 | 0.614 | 0.218 | 0.241 |
| laplace | 0.5 | 0.636 | 0.223 | 0.227 |
| gaussian | 0.5 | 0.568 | 0.232 | 0.241 |
| laplace | 1.0 | 0.500 | 0.273 | 0.214 |
| gaussian | 1.0 | 0.591 | 0.223 | 0.191 |
| laplace | 2.0 | 0.500 | 0.286 | 0.286 |
| gaussian | 2.0 | 0.614 | 0.268 | 0.268 |
| pca | 64 | 0.568 | 0.209 | 0.232 |
| pca | 32 | 0.568 | 0.186 | 0.255 |
| pca | 8 | 0.591 | 0.282 | 0.277 |
| quantize | 8 | 0.568 | 0.214 | 0.232 |
| quantize | 4 | 0.568 | 0.209 | 0.241 |
| quantize | 1 | 0.568 | 0.200 | 0.200 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：pca strength=32，utility=0.568，aware=0.186
- 預算 0.9：pca strength=32，utility=0.568，aware=0.186
- 預算 0.8：pca strength=32，utility=0.568，aware=0.186

## NCI1 / mincut_pool

- 嵌入維度：192
- 目標模型測試準確率：0.591
- 使用 shadow 模型：True

### 屬性推論

| bins | property | accuracy | majority baseline | repository baseline |
| --- | --- | --- | --- | --- |
| 2 | num_nodes | 0.386 | 0.432 | 0.568 |
| 2 | num_edges | 0.455 | 0.500 | 0.500 |
| 2 | density | 0.386 | 0.409 | 0.591 |
| 2 | diameter | 0.591 | 0.568 | 0.432 |
| 2 | radius | 0.364 | 0.591 | 0.591 |
| 4 | num_nodes | 0.295 | 0.341 | 0.318 |
| 4 | num_edges | 0.341 | 0.364 | 0.273 |
| 4 | density | 0.250 | 0.091 | 0.318 |
| 4 | diameter | 0.182 | 0.250 | 0.318 |
| 4 | radius | 0.295 | 0.409 | 0.273 |
| 8 | num_nodes | 0.114 | 0.136 | 0.227 |
| 8 | num_edges | 0.159 | 0.136 | 0.114 |
| 8 | density | 0.136 | 0.045 | 0.136 |
| 8 | diameter | 0.182 | 0.091 | 0.182 |
| 8 | radius | 0.182 | 0.182 | 0.227 |

### 子圖推論

| sampler | ROC AUC | accuracy |
| --- | --- | --- |
| random_walk | 0.570 | 0.511 |
| snowball | 0.508 | 0.500 |
| forest_fire | 0.372 | 0.432 |

### 圖重建

- WL similarity：0.294
- degree cosine：0.836
- clustering cosine：0.976
- betweenness cosine：0.842
- closeness cosine：0.816
- isomorphism rate：0.000

### 防禦

- 未防禦的下游準確率：0.727
- 未防禦的屬性推論平均準確率：0.273

| defense | strength | utility | aware property | unaware property |
| --- | --- | --- | --- | --- |
| none | 0.0 | 0.727 | 0.273 | 0.273 |
| laplace_absolute | 0.0 | 0.727 | 0.273 | 0.273 |
| laplace_absolute | 1.0 | 0.659 | 0.286 | 0.259 |
| laplace_absolute | 2.0 | 0.682 | 0.345 | 0.268 |
| laplace_absolute | 5.0 | 0.545 | 0.255 | 0.359 |
| laplace_absolute | 10.0 | 0.477 | 0.291 | 0.341 |
| laplace | 0.25 | 0.523 | 0.345 | 0.277 |
| gaussian | 0.25 | 0.795 | 0.355 | 0.273 |
| laplace | 0.5 | 0.659 | 0.273 | 0.223 |
| gaussian | 0.5 | 0.659 | 0.332 | 0.336 |
| laplace | 1.0 | 0.614 | 0.277 | 0.336 |
| gaussian | 1.0 | 0.545 | 0.264 | 0.359 |
| laplace | 2.0 | 0.455 | 0.309 | 0.318 |
| gaussian | 2.0 | 0.636 | 0.318 | 0.255 |
| pca | 64 | 0.727 | 0.277 | 0.223 |
| pca | 32 | 0.659 | 0.309 | 0.295 |
| pca | 8 | 0.614 | 0.323 | 0.295 |
| quantize | 8 | 0.727 | 0.268 | 0.277 |
| quantize | 4 | 0.727 | 0.236 | 0.264 |
| quantize | 1 | 0.614 | 0.223 | 0.295 |

效用預算下隱私最好的設定（aware property accuracy 越低越好）：

- 預算 0.95：quantize strength=4，utility=0.727，aware=0.236
- 預算 0.9：quantize strength=4，utility=0.727，aware=0.236
- 預算 0.8：quantize strength=1，utility=0.614，aware=0.223
