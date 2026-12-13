"""Subgraph membership inference.

Given only the released graph embedding, decide whether a candidate subgraph
was sampled from that graph. Positive candidates are induced subgraphs of the
target; negative candidates are sampled from a different graph.
"""

from __future__ import annotations

import networkx as nx
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from gnn_leaks.data import DenseGraph
from gnn_leaks.models import PoolNet, build_model


def random_walk_nodes(graph: nx.Graph, k: int, rng: np.random.Generator) -> list[int]:
    nodes = list(graph.nodes())
    start = int(rng.choice(nodes))
    sampled = [start]
    current = start
    steps = 0
    seen = {start}
    while len(sampled) < k and steps < k * 40:
        steps += 1
        neighbors = list(graph.neighbors(current))
        if not neighbors:
            current = int(rng.choice(nodes))
            continue
        current = int(rng.choice(neighbors))
        if current not in seen:
            seen.add(current)
            sampled.append(current)
    return _fill(graph, sampled, k, rng)


def snowball_nodes(graph: nx.Graph, k: int, rng: np.random.Generator) -> list[int]:
    start = int(rng.choice(list(graph.nodes())))
    sampled = [start]
    frontier = [start]
    seen = {start}
    while len(sampled) < k and frontier:
        nxt = []
        order = list(frontier)
        rng.shuffle(order)
        for node in order:
            neighbors = list(graph.neighbors(node))
            rng.shuffle(neighbors)
            for nbr in neighbors:
                if nbr not in seen:
                    seen.add(nbr)
                    sampled.append(nbr)
                    nxt.append(nbr)
                    if len(sampled) >= k:
                        return sampled[:k]
        frontier = nxt
    return _fill(graph, sampled, k, rng)


def forest_fire_nodes(graph: nx.Graph, k: int, rng: np.random.Generator, p: float = 0.4) -> list[int]:
    """Geometric neighbor burning, matching littleballoffur's default p=0.4."""
    start = int(rng.choice(list(graph.nodes())))
    sampled = [start]
    seen = {start}
    guard = 0
    while len(sampled) < k and guard < k * 20:
        guard += 1
        source = int(sampled[int(rng.integers(0, len(sampled)))])
        neighbors = [node for node in graph.neighbors(source) if node not in seen]
        if not neighbors:
            continue
        burn = min(len(neighbors), int(rng.geometric(p)))
        chosen = rng.choice(neighbors, size=burn, replace=False)
        for node in np.atleast_1d(chosen):
            node = int(node)
            if node not in seen and len(sampled) < k:
                seen.add(node)
                sampled.append(node)
    return _fill(graph, sampled, k, rng)


SAMPLERS = {
    "random_walk": random_walk_nodes,
    "snowball": snowball_nodes,
    "forest_fire": forest_fire_nodes,
}


def _fill(graph: nx.Graph, sampled: list[int], k: int, rng: np.random.Generator) -> list[int]:
    if len(sampled) >= k:
        return sampled[:k]
    remain = [node for node in graph.nodes() if node not in set(sampled)]
    rng.shuffle(remain)
    sampled = list(sampled) + remain[: k - len(sampled)]
    return sampled[:k]


def sample_nodes(method: str, graph: nx.Graph, k: int, rng: np.random.Generator) -> list[int]:
    if method not in SAMPLERS:
        raise ValueError(f"unsupported sampler: {method}")
    k = max(1, min(k, graph.number_of_nodes()))
    return SAMPLERS[method](graph, k, rng)


def induced_dense(graph: DenseGraph, nodes: list[int]) -> DenseGraph:
    """Pack an induced subgraph into the front of the original padded tensors."""
    index = torch.tensor(nodes, dtype=torch.long)
    feat = graph.x[index]
    block = graph.adj[index][:, index]
    k = len(nodes)
    max_nodes, feat_dim = graph.x.shape
    x = torch.zeros(max_nodes, feat_dim)
    adj = torch.zeros(max_nodes, max_nodes)
    mask = torch.zeros(max_nodes, dtype=torch.bool)
    x[:k] = feat
    adj[:k, :k] = block
    mask[:k] = True
    return DenseGraph(x, adj, mask, graph.y, k, int(torch.triu(block, diagonal=1).sum().item()), graph.source_index)


class SubgraphAttackNet(nn.Module):
    def __init__(self, pool: str, in_channels: int, num_classes: int, max_nodes: int, hidden_channels: int):
        super().__init__()
        self.encoder: PoolNet = build_model(pool, in_channels, num_classes, max_nodes, hidden_channels)
        emb = self.encoder.embedding_dim
        self.mlp = nn.Sequential(
            nn.Linear(emb, 128),
            nn.ReLU(),
            nn.Linear(128, 50),
            nn.ReLU(),
            nn.Linear(50, 2),
        )

    def forward(self, x, adj, mask, graph_embedding):
        self.encoder(x, adj, mask)
        # element_l2 in the reference is the absolute difference.
        features = (graph_embedding - self.encoder.graph_embedding).abs()
        return self.mlp(features)


def build_pairs(
    graphs: list[DenseGraph],
    indices: list[int],
    negative_indices: list[int],
    embeddings: np.ndarray,
    method: str,
    ratio: float,
    seed: int,
) -> dict[str, np.ndarray]:
    from gnn_leaks.data import to_nx

    rng = np.random.default_rng(seed)
    xs, adjs, masks, embs, labels = [], [], [], [], []
    pool = [i for i in negative_indices if i not in set(indices)] or list(negative_indices)
    for row, index in enumerate(indices):
        graph = graphs[index]
        nx_graph = to_nx(graph)
        k = max(2, min(graph.num_nodes, int(round(graph.num_nodes * ratio))))
        positive = induced_dense(graph, sample_nodes(method, nx_graph, k, rng))
        neg_index = int(rng.choice(pool))
        if len(pool) > 1:
            while neg_index == index:
                neg_index = int(rng.choice(pool))
        other = graphs[neg_index]
        k_neg = max(2, min(other.num_nodes, int(round(other.num_nodes * ratio))))
        negative = induced_dense(other, sample_nodes(method, to_nx(other), k_neg, rng))
        for candidate, label in ((positive, 1), (negative, 0)):
            xs.append(candidate.x.numpy())
            adjs.append(candidate.adj.numpy())
            masks.append(candidate.mask.numpy())
            embs.append(embeddings[row])
            labels.append(label)
    return {
        "x": np.stack(xs),
        "adj": np.stack(adjs),
        "mask": np.stack(masks),
        "emb": np.stack(embs).astype(np.float32),
        "y": np.asarray(labels, dtype=np.int64),
    }


def _batches(pairs: dict[str, np.ndarray], batch_size: int, shuffle: bool):
    dataset = TensorDataset(
        torch.tensor(pairs["x"], dtype=torch.float32),
        torch.tensor(pairs["adj"], dtype=torch.float32),
        torch.tensor(pairs["mask"], dtype=torch.bool),
        torch.tensor(pairs["emb"], dtype=torch.float32),
        torch.tensor(pairs["y"], dtype=torch.long),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)


def train_subgraph_attack(
    pool: str,
    in_channels: int,
    num_classes: int,
    max_nodes: int,
    hidden_channels: int,
    train_pairs: dict[str, np.ndarray],
    test_pairs: dict[str, np.ndarray],
    epochs: int,
    batch_size: int,
    device: torch.device,
    seed: int,
) -> dict:
    torch.manual_seed(seed)
    model = SubgraphAttackNet(pool, in_channels, num_classes, max_nodes, hidden_channels).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loader = _batches(train_pairs, batch_size, shuffle=True)
    for _ in range(epochs):
        model.train()
        for x, adj, mask, emb, y in loader:
            x, adj, mask, emb, y = x.to(device), adj.to(device), mask.to(device), emb.to(device), y.to(device)
            if x.size(0) < 2:
                continue
            optimizer.zero_grad()
            logits = model(x, adj, mask, emb)
            loss = F.cross_entropy(logits, y)
            if not torch.isfinite(loss):
                continue
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()
    metrics = evaluate_subgraph_attack(model, test_pairs, batch_size, device)
    metrics["model"] = model
    return metrics


@torch.no_grad()
def evaluate_subgraph_attack(model: SubgraphAttackNet, pairs: dict[str, np.ndarray], batch_size: int, device: torch.device) -> dict[str, float]:
    model.eval()
    probs = []
    labels = []
    correct = 0
    total = 0
    for x, adj, mask, emb, y in _batches(pairs, batch_size, shuffle=False):
        x, adj, mask, emb = x.to(device), adj.to(device), mask.to(device), emb.to(device)
        logits = model(x, adj, mask, emb)
        pred = logits.argmax(dim=1).cpu()
        correct += int(pred.eq(y).sum().item())
        total += y.numel()
        probs.append(torch.softmax(logits, dim=1)[:, 1].cpu().numpy())
        labels.append(y.numpy())
    y_true = np.concatenate(labels)
    y_score = np.concatenate(probs)
    auc = float(roc_auc_score(y_true, y_score)) if len(np.unique(y_true)) > 1 else 0.5
    return {"accuracy": correct / max(total, 1), "roc_auc": auc}
