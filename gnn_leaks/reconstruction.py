"""Decode a graph embedding into an adjacency matrix.

The reference GraphVAE trains an O(n^4) matching loss and then draws Bernoulli
edges. This port trains a decoder on frozen target embeddings with masked
binary cross-entropy, then thresholds at 0.5. That is the reference fine-tune
path without the matching step. See docs/DEVIATIONS.md.
"""

from __future__ import annotations

import networkx as nx
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

from gnn_leaks.data import DenseGraph
from gnn_leaks.metrics import statistic_similarity, wl_subtree_similarity


class AdjacencyDecoder(nn.Module):
    def __init__(self, embedding_dim: int, max_nodes: int):
        super().__init__()
        self.max_nodes = max_nodes
        self.out_dim = max_nodes * (max_nodes + 1) // 2
        self.net = nn.Sequential(
            nn.Linear(embedding_dim, 250),
            nn.ReLU(),
            nn.Linear(250, 100),
            nn.ReLU(),
            nn.Linear(100, self.out_dim),
        )

    def forward(self, embedding: torch.Tensor) -> torch.Tensor:
        return self.net(embedding)


def _upper_index(max_nodes: int) -> torch.Tensor:
    return torch.triu_indices(max_nodes, max_nodes, offset=0)


def adjacency_targets(graphs: list[DenseGraph], max_nodes: int) -> torch.Tensor:
    index = _upper_index(max_nodes)
    rows = []
    for graph in graphs:
        adj = torch.zeros(max_nodes, max_nodes)
        n = min(graph.num_nodes, max_nodes)
        adj[:n, :n] = graph.adj[:n, :n]
        rows.append(adj[index[0], index[1]])
    return torch.stack(rows)


def adjacency_masks(graphs: list[DenseGraph], max_nodes: int) -> torch.Tensor:
    index = _upper_index(max_nodes)
    rows = []
    for graph in graphs:
        n = min(graph.num_nodes, max_nodes)
        keep = (index[0] < n) & (index[1] < n)
        rows.append(keep)
    return torch.stack(rows)


def vector_to_graph(logits: np.ndarray, num_nodes: int, max_nodes: int) -> nx.Graph:
    index = _upper_index(max_nodes).numpy()
    probs = 1.0 / (1.0 + np.exp(-logits))
    adj = np.zeros((max_nodes, max_nodes), dtype=np.float64)
    adj[index[0], index[1]] = probs
    adj = np.maximum(adj, adj.T)
    np.fill_diagonal(adj, 0.0)
    block = (adj[:num_nodes, :num_nodes] >= 0.5).astype(np.float64)
    np.fill_diagonal(block, 0.0)
    return nx.from_numpy_array(block)


def train_decoder(
    train_emb: np.ndarray,
    train_graphs: list[DenseGraph],
    epochs: int,
    max_nodes: int,
    device: torch.device,
    seed: int,
) -> AdjacencyDecoder:
    torch.manual_seed(seed)
    decoder = AdjacencyDecoder(train_emb.shape[1], max_nodes).to(device)
    optimizer = torch.optim.Adam(decoder.parameters(), lr=1e-3, weight_decay=1e-4)
    emb = torch.tensor(train_emb, dtype=torch.float32, device=device)
    target = adjacency_targets(train_graphs, max_nodes).to(device)
    mask = adjacency_masks(train_graphs, max_nodes).to(device)
    decoder.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        logits = decoder(emb)
        loss = F.binary_cross_entropy_with_logits(logits[mask], target[mask])
        loss.backward()
        optimizer.step()
    return decoder


@torch.no_grad()
def evaluate_reconstruction(
    decoder: AdjacencyDecoder,
    embeddings: np.ndarray,
    graphs: list[DenseGraph],
    device: torch.device,
    wl_iterations: int = 10,
) -> dict[str, float]:
    decoder.eval()
    emb = torch.tensor(embeddings, dtype=torch.float32, device=device)
    logits = decoder(emb).cpu().numpy()
    wl_scores = []
    stat_rows = []
    isomorphic = 0
    from gnn_leaks.data import to_nx

    for row, graph in enumerate(graphs):
        original = to_nx(graph)
        reconstructed = vector_to_graph(logits[row], graph.num_nodes, decoder.max_nodes)
        wl_scores.append(wl_subtree_similarity(original, reconstructed, iterations=wl_iterations))
        stat_rows.append(statistic_similarity(original, reconstructed))
        isomorphic += int(nx.is_isomorphic(original, reconstructed))
    summary = {"wl_similarity": float(np.mean(wl_scores)) if wl_scores else 0.0}
    if stat_rows:
        for key in stat_rows[0]:
            summary[key] = float(np.mean([row[key] for row in stat_rows]))
    summary["isomorphism_rate"] = isomorphic / max(len(graphs), 1)
    summary["num_graphs"] = len(graphs)
    return summary
