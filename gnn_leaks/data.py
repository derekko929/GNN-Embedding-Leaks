"""Dataset loading, dense padding, splits, and graph properties.

Property definitions follow ``reference/lib_property_infer/attack.py``:
number of nodes, number of undirected edges, density, diameter, and radius.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import comb

import networkx as nx
import numpy as np
import torch

from gnn_leaks import PROPERTIES


@dataclass
class DenseGraph:
    """One graph, zero-padded to ``max_nodes`` in the top-left block."""

    x: torch.Tensor
    adj: torch.Tensor
    mask: torch.Tensor
    y: int
    num_nodes: int
    num_edges: int
    source_index: int = -1

    def to(self, device: torch.device) -> "DenseGraph":
        return DenseGraph(
            self.x.to(device),
            self.adj.to(device),
            self.mask.to(device),
            self.y,
            self.num_nodes,
            self.num_edges,
            self.source_index,
        )


@dataclass
class DenseBatch:
    x: torch.Tensor
    adj: torch.Tensor
    mask: torch.Tensor
    y: torch.Tensor

    def to(self, device: torch.device) -> "DenseBatch":
        return DenseBatch(
            self.x.to(device),
            self.adj.to(device),
            self.mask.to(device),
            self.y.to(device),
        )


def collate(graphs: list[DenseGraph]) -> DenseBatch:
    return DenseBatch(
        x=torch.stack([g.x for g in graphs]),
        adj=torch.stack([g.adj for g in graphs]),
        mask=torch.stack([g.mask for g in graphs]),
        y=torch.tensor([g.y for g in graphs], dtype=torch.long),
    )


def iter_batches(graphs: list[DenseGraph], batch_size: int, shuffle: bool, rng: np.random.Generator):
    order = np.arange(len(graphs))
    if shuffle:
        rng.shuffle(order)
    for start in range(0, len(order), batch_size):
        chosen = order[start : start + batch_size]
        if shuffle and len(chosen) < 2:
            continue
        yield collate([graphs[int(i)] for i in chosen])


def to_nx(graph: DenseGraph) -> nx.Graph:
    n = graph.num_nodes
    adj = graph.adj[:n, :n].detach().cpu().numpy()
    adj = np.maximum(adj, adj.T)
    np.fill_diagonal(adj, 0.0)
    return nx.from_numpy_array((adj > 0).astype(float))


def _pad_graph(x: np.ndarray, adj: np.ndarray, y: int, max_nodes: int, source_index: int) -> DenseGraph:
    n, feat = x.shape
    adj = np.maximum(adj, adj.T)
    np.fill_diagonal(adj, 0.0)
    adj = (adj > 0).astype(np.float32)
    num_edges = int(np.triu(adj, k=1).sum())
    x_pad = np.zeros((max_nodes, feat), dtype=np.float32)
    a_pad = np.zeros((max_nodes, max_nodes), dtype=np.float32)
    mask = np.zeros(max_nodes, dtype=bool)
    x_pad[:n] = x
    a_pad[:n, :n] = adj
    mask[:n] = True
    return DenseGraph(
        x=torch.from_numpy(x_pad),
        adj=torch.from_numpy(a_pad),
        mask=torch.from_numpy(mask),
        y=int(y),
        num_nodes=n,
        num_edges=num_edges,
        source_index=source_index,
    )


def make_synthetic(
    n_graphs: int,
    max_nodes: int,
    n_classes: int = 2,
    feat_dim: int = 4,
    seed: int = 0,
    min_nodes: int = 6,
) -> list[DenseGraph]:
    """Small planted-density graphs used to test the pipeline without a download."""
    rng = np.random.default_rng(seed)
    graphs = []
    for i in range(n_graphs):
        n = int(rng.integers(min_nodes, max_nodes + 1))
        label = i % n_classes
        prob = 0.18 + 0.22 * label
        raw = rng.random((n, n)) < prob
        adj = np.triu(raw, k=1).astype(np.float32)
        adj = adj + adj.T
        x = rng.normal(0.0, 1.0, size=(n, feat_dim)).astype(np.float32)
        x[:, 0] += 0.4 * n
        graphs.append(_pad_graph(x, adj, label, max_nodes, i))
    return graphs


def _graph_from_pyg(data, max_nodes: int, source_index: int, feature_limit: int | None) -> DenseGraph | None:
    n = int(data.num_nodes)
    if n < 2 or n > max_nodes:
        return None
    if data.x is None:
        degrees = np.bincount(data.edge_index[0].cpu().numpy(), minlength=n).astype(np.float32)
        x = degrees.reshape(n, 1)
    else:
        x = data.x.detach().cpu().numpy().astype(np.float32)
        if feature_limit is not None and x.shape[1] > feature_limit:
            x = x[:, :feature_limit]
    adj = np.zeros((n, n), dtype=np.float32)
    if data.edge_index is not None and data.edge_index.numel() > 0:
        src = data.edge_index[0].cpu().numpy()
        dst = data.edge_index[1].cpu().numpy()
        adj[src, dst] = 1.0
    y = 0 if data.y is None else int(data.y.view(-1)[0].item())
    graph = _pad_graph(x, adj, y, max_nodes, source_index)
    if graph.num_edges < 1:
        return None
    return graph


def load_dataset(name: str, max_nodes: int, max_graphs: int, seed: int, raw_root: str = "data/raw") -> tuple[list[DenseGraph], dict]:
    if name.upper() == "SYNTHETIC":
        graphs, label_map = _remap_labels(make_synthetic(n_graphs=max_graphs, max_nodes=max_nodes, seed=seed))
        return graphs, {
            "name": "SYNTHETIC",
            "source": "synthetic",
            "max_nodes": max_nodes,
            "requested_graphs": max_graphs,
            "kept_graphs": len(graphs),
            "label_map": label_map,
            "num_features": int(graphs[0].x.shape[1]),
            "num_classes": len(label_map),
            "source_indices": [g.source_index for g in graphs],
        }

    from torch_geometric.datasets import TUDataset

    feature_limit = 65 if name == "OVCAR-8H" else None
    dataset = TUDataset(root=raw_root, name=name, use_node_attr=True)
    kept: list[DenseGraph] = []
    eligible: list[int] = []
    for index in range(len(dataset)):
        graph = _graph_from_pyg(dataset[index], max_nodes, index, feature_limit)
        if graph is not None:
            eligible.append(index)
            kept.append(graph)
    kept = _stratified_subsample(kept, max_graphs, seed)
    graphs, label_map = _remap_labels(kept)
    info = {
        "name": name,
        "source": "TUDataset",
        "tu_graphs": len(dataset),
        "eligible_graphs": len(eligible),
        "kept_graphs": len(graphs),
        "max_nodes": max_nodes,
        "feature_limit": feature_limit,
        "num_features": int(graphs[0].x.shape[1]) if graphs else 0,
        "num_classes": len(label_map),
        "label_map": label_map,
        "source_indices": [g.source_index for g in graphs],
    }
    return graphs, info


def _stratified_subsample(graphs: list[DenseGraph], max_graphs: int, seed: int) -> list[DenseGraph]:
    """Keep both labels when a cap would otherwise draw only the majority class.

    OVCAR-8H has about 38k graphs of one label and 2k of the other, so a
    uniform draw of 50 graphs is usually single-class. Quotas are equal
    across the labels present after the node filter, then leftover slots
    are filled from the remaining graphs.
    """
    if not max_graphs or len(graphs) <= max_graphs:
        return graphs
    rng = np.random.default_rng(seed)
    by_label: dict[int, list[int]] = {}
    for index, graph in enumerate(graphs):
        by_label.setdefault(int(graph.y), []).append(index)
    labels = sorted(by_label)
    quota = max(1, max_graphs // len(labels))
    chosen: list[int] = []
    for label in labels:
        pool = by_label[label]
        take_n = min(len(pool), quota)
        picked = rng.choice(pool, size=take_n, replace=False)
        chosen.extend(int(i) for i in np.atleast_1d(picked))
    chosen_set = set(chosen)
    remain = [i for i in range(len(graphs)) if i not in chosen_set]
    need = max_graphs - len(chosen)
    if need > 0 and remain:
        extra = rng.choice(remain, size=min(need, len(remain)), replace=False)
        chosen.extend(int(i) for i in np.atleast_1d(extra))
    chosen = sorted(chosen[:max_graphs])
    return [graphs[i] for i in chosen]


def _remap_labels(graphs: list[DenseGraph]) -> tuple[list[DenseGraph], dict]:
    labels = sorted({g.y for g in graphs})
    mapping = {int(label): i for i, label in enumerate(labels)}
    remapped = []
    for graph in graphs:
        remapped.append(
            DenseGraph(
                graph.x,
                graph.adj,
                graph.mask,
                mapping[int(graph.y)],
                graph.num_nodes,
                graph.num_edges,
                graph.source_index,
            )
        )
    return remapped, {str(k): v for k, v in mapping.items()}


def split_indices(n: int, target_ratio: float, shadow_ratio: float, attack_train_ratio: float, seed: int) -> dict[str, list[int]]:
    if n < 8:
        raise ValueError(f"need at least 8 graphs to split, got {n}")
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    n_target = max(2, int(round(n * target_ratio)))
    n_shadow = int(round(n * shadow_ratio))
    n_attack = max(2, int(round(n * attack_train_ratio)))
    if n_target + n_shadow + n_attack >= n:
        n_shadow = max(0, n - n_target - n_attack - 2)
    cursor = 0
    target = perm[cursor : cursor + n_target]
    cursor += n_target
    shadow = perm[cursor : cursor + n_shadow]
    cursor += n_shadow
    attack_train = perm[cursor : cursor + n_attack]
    cursor += n_attack
    attack_test = perm[cursor:]
    if len(attack_test) < 2 or len(attack_train) < 2:
        raise ValueError("attack split is too small; lower the other ratios")
    return {
        "target": [int(i) for i in target],
        "shadow": [int(i) for i in shadow],
        "attack_train": [int(i) for i in attack_train],
        "attack_test": [int(i) for i in attack_test],
    }


def take(graphs: list[DenseGraph], indices: list[int]) -> list[DenseGraph]:
    return [graphs[i] for i in indices]


def connect_components(graph: nx.Graph) -> nx.Graph:
    """Link components so diameter and radius are defined.

    The reference code inserts a random bridge. This port links the
    smallest node id of each component to the next, which does not depend
    on the RNG. The bridge is used only for diameter and radius.
    """
    graph = graph.copy()
    components = [sorted(c) for c in nx.connected_components(graph)]
    components.sort(key=lambda nodes: nodes[0])
    for left, right in zip(components, components[1:]):
        graph.add_edge(left[0], right[0])
    return graph


def graph_properties(graph: DenseGraph) -> dict[str, float]:
    n = graph.num_nodes
    m = graph.num_edges
    density = float(m) / comb(n, 2) if n > 1 else 0.0
    nx_graph = connect_components(to_nx(graph))
    if nx_graph.number_of_nodes() <= 1:
        diameter, radius = 0.0, 0.0
    else:
        diameter = float(nx.diameter(nx_graph))
        radius = float(nx.radius(nx_graph))
    values = {
        "num_nodes": float(n),
        "num_edges": float(m),
        "density": float(density),
        "diameter": diameter,
        "radius": radius,
    }
    return {name: values[name] for name in PROPERTIES}


def property_matrix(graphs: list[DenseGraph]) -> dict[str, np.ndarray]:
    rows = [graph_properties(graph) for graph in graphs]
    return {name: np.asarray([row[name] for row in rows], dtype=np.float64) for name in PROPERTIES}
