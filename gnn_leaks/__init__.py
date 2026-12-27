"""Port of Zhang et al., Inference Attacks Against Graph Neural Networks (USENIX Security 2022).

The unmodified upstream snapshot lives in ``reference/``. This package is the
runnable port plus the comparative-defense extension. See ``docs/DEVIATIONS.md``.
"""

__version__ = "0.1.0"

EMBEDDING_DIM = 192
HIDDEN_CHANNELS = 64
PROPERTIES = ("num_nodes", "num_edges", "density", "diameter", "radius")
POOLS = ("mean_pool", "diff_pool", "mincut_pool")
SAMPLERS = ("random_walk", "snowball", "forest_fire")
