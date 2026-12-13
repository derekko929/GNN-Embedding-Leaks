"""Multi-task property inference from a 192-d graph embedding."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from gnn_leaks import PROPERTIES
from gnn_leaks.metrics import digitize, equal_freq_bins, property_baselines


class MultiTaskMLP(nn.Module):
    """Shared trunk plus one head per graph property.

    The repository stacks two linear layers and then applies softmax before
    cross-entropy. This port inserts ReLU and trains on logits, which is the
    multi-task MLP described in the paper.
    """

    def __init__(self, in_dim: int, properties: list[str], num_classes: int):
        super().__init__()
        self.properties = list(properties)
        self.num_classes = num_classes
        self.trunk = nn.Sequential(
            nn.Linear(in_dim, 250),
            nn.ReLU(),
            nn.Linear(250, 100),
            nn.ReLU(),
        )
        self.heads = nn.ModuleDict({name: nn.Linear(100, num_classes) for name in self.properties})

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        hidden = self.trunk(x)
        return {name: head(hidden) for name, head in self.heads.items()}


def _loader(embeddings: np.ndarray, labels: np.ndarray, batch_size: int, shuffle: bool) -> DataLoader:
    x = torch.tensor(embeddings, dtype=torch.float32)
    y = torch.tensor(labels, dtype=torch.long)
    return DataLoader(TensorDataset(x, y), batch_size=batch_size, shuffle=shuffle)


def train_property_attack(
    train_emb: np.ndarray,
    test_emb: np.ndarray,
    train_props: dict[str, np.ndarray],
    test_props: dict[str, np.ndarray],
    num_classes: int,
    epochs: int,
    seed: int,
    device: torch.device,
) -> dict:
    torch.manual_seed(seed)
    properties = list(PROPERTIES)
    train_labels = []
    test_labels = []
    bins = {}
    baselines = {}
    for name in properties:
        edges = equal_freq_bins(train_props[name], num_classes)
        bins[name] = edges
        train_y = digitize(train_props[name], edges)
        test_y = digitize(test_props[name], edges)
        train_labels.append(train_y)
        test_labels.append(test_y)
        baselines[name] = property_baselines(train_y, test_y, edges)
    train_y = np.stack(train_labels, axis=1)
    test_y = np.stack(test_labels, axis=1)

    model = MultiTaskMLP(train_emb.shape[1], properties, num_classes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loader = _loader(train_emb, train_y, batch_size=32, shuffle=True)
    model.train()
    for _ in range(epochs):
        for feats, labels in loader:
            feats = feats.to(device)
            labels = labels.to(device)
            optimizer.zero_grad()
            outputs = model(feats)
            loss = sum(F.cross_entropy(outputs[name], labels[:, i]) for i, name in enumerate(properties))
            loss.backward()
            optimizer.step()

    accuracy = evaluate_property_attack(model, test_emb, test_y, properties, device)
    return {
        "num_classes": num_classes,
        "accuracy": accuracy,
        "baseline": baselines,
        "bins": {name: edges.tolist() for name, edges in bins.items()},
        "model": model,
        "properties": properties,
        "test_labels": test_y,
    }


@torch.no_grad()
def evaluate_property_attack(model: MultiTaskMLP, embeddings: np.ndarray, labels: np.ndarray, properties: list[str], device: torch.device) -> dict[str, float]:
    model.eval()
    loader = _loader(embeddings, labels, batch_size=64, shuffle=False)
    correct = {name: 0 for name in properties}
    total = 0
    for feats, batch_labels in loader:
        feats = feats.to(device)
        outputs = model(feats)
        batch_labels = batch_labels.to(device)
        total += batch_labels.size(0)
        for i, name in enumerate(properties):
            pred = outputs[name].argmax(dim=1)
            correct[name] += int(pred.eq(batch_labels[:, i]).sum().item())
    return {name: correct[name] / max(total, 1) for name in properties}
