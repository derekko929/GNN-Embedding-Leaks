# Reference snapshot

This directory is the unmodified code uploaded in commit `be097c4` (`Upload cleaned code.`), moved here so later porting work stays separate.

It is the public implementation of Zhang et al., "Inference Attacks Against Graph Neural Networks", USENIX Security 2022:

https://github.com/Zhangzhk0819/GNN-Embedding-Leaks

The snapshot does not run on the current stack without changes. `main.py` imports `dispatcher_shell` and `exp.exp_defense_adv_train`, which are not in the tree. It also depends on removed PyTorch Geometric APIs (`DenseDataLoader`) and on `littleballoffur` and DGL. The runnable port is the `gnn_leaks` package. Differences are listed in `docs/DEVIATIONS.md`.
