"""GraphSAGE backbones with MeanPool, DiffPool, and MinCutPool.

Three DenseSAGE layers are concatenated, so the graph embedding is
``3 * hidden_channels``. The default hidden size 64 yields 192 dimensions,
matching the released models.
"""

from __future__ import annotations

from math import ceil

import torch
import torch.nn.functional as F
from torch import nn
from torch_geometric.nn import DenseSAGEConv, dense_diff_pool, dense_mincut_pool

from gnn_leaks import EMBEDDING_DIM, HIDDEN_CHANNELS
from gnn_leaks.data import DenseBatch, DenseGraph, iter_batches


class SAGEBlock(nn.Module):
    """Three-layer dense GraphSAGE block from the reference ``GNN`` class."""

    def __init__(self, in_channels: int, hidden_channels: int, out_channels: int, lin: bool = True):
        super().__init__()
        self.conv1 = DenseSAGEConv(in_channels, hidden_channels, normalize=False)
        self.bn1 = nn.BatchNorm1d(hidden_channels)
        self.conv2 = DenseSAGEConv(hidden_channels, hidden_channels, normalize=False)
        self.bn2 = nn.BatchNorm1d(hidden_channels)
        self.conv3 = DenseSAGEConv(hidden_channels, out_channels, normalize=False)
        self.bn3 = nn.BatchNorm1d(out_channels)
        self.lin = nn.Linear(2 * hidden_channels + out_channels, out_channels) if lin else None

    def _bn(self, layer: nn.BatchNorm1d, x: torch.Tensor) -> torch.Tensor:
        batch, nodes, channels = x.shape
        return layer(x.reshape(batch * nodes, channels)).reshape(batch, nodes, channels)

    def forward(self, x: torch.Tensor, adj: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor:
        x1 = self._bn(self.bn1, F.relu(self.conv1(x, adj, mask)))
        x2 = self._bn(self.bn2, F.relu(self.conv2(x1, adj, mask)))
        x3 = self._bn(self.bn3, F.relu(self.conv3(x2, adj, mask)))
        hidden = torch.cat([x1, x2, x3], dim=-1)
        if self.lin is not None:
            hidden = F.relu(self.lin(hidden))
        if mask is not None:
            hidden = hidden * mask.unsqueeze(-1).to(hidden.dtype)
        return hidden


class PoolNet(nn.Module):
    graph_embedding: torch.Tensor

    def __init__(self, num_classes: int, hidden_channels: int):
        super().__init__()
        self.hidden_channels = hidden_channels
        self.embedding_dim = 3 * hidden_channels
        self.lin1 = nn.Linear(self.embedding_dim, hidden_channels)
        self.lin2 = nn.Linear(hidden_channels, num_classes)
        self.register_buffer("graph_embedding", torch.zeros(1, self.embedding_dim), persistent=False)

    def classify(self, embedding: torch.Tensor) -> torch.Tensor:
        self.graph_embedding = embedding
        return F.log_softmax(self.lin2(F.relu(self.lin1(embedding))), dim=-1)


class MeanPoolNet(PoolNet):
    def __init__(self, in_channels: int, num_classes: int, max_nodes: int, hidden_channels: int = HIDDEN_CHANNELS):
        super().__init__(num_classes, hidden_channels)
        self.max_nodes = max_nodes
        self.conv = SAGEBlock(in_channels, hidden_channels, hidden_channels, lin=False)

    def forward(self, x, adj, mask=None):
        hidden = F.relu(self.conv(x, adj, mask))
        # Unmasked mean, as in the reference. Zero padding then scales the
        # embedding with the fraction of real nodes.
        embedding = hidden.mean(dim=1)
        zeros = embedding.new_zeros(())
        return self.classify(embedding), zeros, zeros


class DiffPoolNet(PoolNet):
    def __init__(self, in_channels: int, num_classes: int, max_nodes: int, hidden_channels: int = HIDDEN_CHANNELS):
        super().__init__(num_classes, hidden_channels)
        self.max_nodes = max_nodes
        clusters = max(1, ceil(0.25 * max_nodes))
        self.gnn1_pool = SAGEBlock(in_channels, hidden_channels, clusters, lin=True)
        self.gnn1_embed = SAGEBlock(in_channels, hidden_channels, hidden_channels, lin=False)
        clusters2 = max(1, ceil(0.25 * clusters))
        self.gnn2_pool = SAGEBlock(self.embedding_dim, hidden_channels, clusters2, lin=True)
        self.gnn2_embed = SAGEBlock(self.embedding_dim, hidden_channels, hidden_channels, lin=False)
        self.gnn3_embed = SAGEBlock(self.embedding_dim, hidden_channels, hidden_channels, lin=False)

    def forward(self, x, adj, mask=None):
        assign = self.gnn1_pool(x, adj, mask)
        embedded = self.gnn1_embed(x, adj, mask)
        x, adj, link1, ent1 = dense_diff_pool(embedded, adj, assign, mask)
        assign = self.gnn2_pool(x, adj)
        embedded = self.gnn2_embed(x, adj)
        x, adj, link2, ent2 = dense_diff_pool(x, adj, assign)
        x = self.gnn3_embed(x, adj)
        embedding = x.mean(dim=1)
        return self.classify(embedding), link1 + link2, ent1 + ent2


class MinCutPoolNet(PoolNet):
    def __init__(self, in_channels: int, num_classes: int, max_nodes: int, hidden_channels: int = HIDDEN_CHANNELS):
        super().__init__(num_classes, hidden_channels)
        self.max_nodes = max_nodes
        self.conv1 = SAGEBlock(in_channels, hidden_channels, hidden_channels, lin=False)
        clusters = max(1, ceil(0.5 * max_nodes))
        self.pool1 = nn.Linear(self.embedding_dim, clusters)
        self.conv2 = SAGEBlock(self.embedding_dim, hidden_channels, hidden_channels, lin=False)
        clusters2 = max(1, ceil(0.5 * clusters))
        self.pool2 = nn.Linear(self.embedding_dim, clusters2)
        self.conv3 = SAGEBlock(self.embedding_dim, hidden_channels, hidden_channels, lin=False)

    def forward(self, x, adj, mask=None):
        x = F.relu(self.conv1(x, adj, mask))
        x, adj, cut1, ortho1 = dense_mincut_pool(x, adj, self.pool1(x), mask)
        x = F.relu(self.conv2(x, adj))
        x, adj, cut2, ortho2 = dense_mincut_pool(x, adj, self.pool2(x))
        x = self.conv3(x, adj)
        embedding = x.mean(dim=1)
        return self.classify(embedding), cut1 + cut2, ortho1 + ortho2


def build_model(name: str, in_channels: int, num_classes: int, max_nodes: int, hidden_channels: int = HIDDEN_CHANNELS) -> PoolNet:
    if 3 * hidden_channels != EMBEDDING_DIM and hidden_channels != HIDDEN_CHANNELS:
        pass
    kwargs = dict(in_channels=in_channels, num_classes=num_classes, max_nodes=max_nodes, hidden_channels=hidden_channels)
    if name == "mean_pool":
        return MeanPoolNet(**kwargs)
    if name == "diff_pool":
        return DiffPoolNet(**kwargs)
    if name == "mincut_pool":
        return MinCutPoolNet(**kwargs)
    raise ValueError(f"unsupported pool: {name}")


def _learning_rate(name: str) -> tuple[float, float]:
    if name == "diff_pool":
        return 1e-3, 0.0
    return 5e-4, 1e-4


def train_model(
    name: str,
    model: PoolNet,
    train_graphs: list[DenseGraph],
    test_graphs: list[DenseGraph],
    epochs: int,
    batch_size: int,
    use_aux_loss: bool,
    device: torch.device,
    seed: int,
    log=None,
) -> float:
    rng = __import__("numpy").random.default_rng(seed)
    lr, weight_decay = _learning_rate(name)
    model.to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    best = 0.0
    for epoch in range(epochs):
        model.train()
        total = 0.0
        seen = 0
        for batch in iter_batches(train_graphs, batch_size, shuffle=True, rng=rng):
            batch = batch.to(device)
            optimizer.zero_grad()
            log_probs, aux1, aux2 = model(batch.x, batch.adj, batch.mask)
            loss = F.nll_loss(log_probs, batch.y)
            if use_aux_loss:
                loss = loss + aux1 + aux2
            if not torch.isfinite(loss):
                optimizer.zero_grad()
                continue
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()
            total += float(loss.detach()) * batch.y.size(0)
            seen += batch.y.size(0)
        acc = evaluate_model(model, test_graphs, batch_size, device)
        best = max(best, acc)
        if log and (epoch == 0 or epoch + 1 == epochs or (epoch + 1) % 5 == 0):
            log(f"  epoch {epoch + 1}/{epochs} loss={total / max(seen, 1):.4f} test_acc={acc:.3f}")
    return evaluate_model(model, test_graphs, batch_size, device)


@torch.no_grad()
def evaluate_model(model: PoolNet, graphs: list[DenseGraph], batch_size: int, device: torch.device) -> float:
    if not graphs:
        return 0.0
    model.eval()
    correct = 0
    rng = __import__("numpy").random.default_rng(0)
    for batch in iter_batches(graphs, batch_size, shuffle=False, rng=rng):
        batch = batch.to(device)
        log_probs = model(batch.x, batch.adj, batch.mask)[0]
        correct += int(log_probs.argmax(dim=1).eq(batch.y).sum().item())
    return correct / len(graphs)


@torch.no_grad()
def embed_graphs(model: PoolNet, graphs: list[DenseGraph], batch_size: int, device: torch.device) -> torch.Tensor:
    model.eval()
    outputs = []
    rng = __import__("numpy").random.default_rng(0)
    for batch in iter_batches(graphs, batch_size, shuffle=False, rng=rng):
        batch = batch.to(device)
        model(batch.x, batch.adj, batch.mask)
        outputs.append(model.graph_embedding.detach().cpu())
    if not outputs:
        return torch.zeros(0, model.embedding_dim)
    return torch.cat(outputs, dim=0)


def checkpoint_dict(name: str, model: PoolNet, arch: dict, test_acc: float, seed: int) -> dict:
    return {
        "pool": name,
        "state_dict": model.state_dict(),
        "arch": arch,
        "embedding_dim": int(model.embedding_dim),
        "test_acc": float(test_acc),
        "seed": int(seed),
    }


def load_model(path: str, device: torch.device) -> tuple[PoolNet, dict]:
    payload = torch.load(path, map_location=device, weights_only=False)
    model = build_model(**payload["arch"])
    model.load_state_dict(payload["state_dict"])
    model.to(device)
    model.eval()
    return model, payload
