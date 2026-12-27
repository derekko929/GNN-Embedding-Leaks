"""Downstream graph-classification accuracy from released embeddings."""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class LabelMLP(nn.Module):
    def __init__(self, in_dim: int, num_classes: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def utility_accuracy(
    train_emb: np.ndarray,
    train_y: np.ndarray,
    test_emb: np.ndarray,
    test_y: np.ndarray,
    epochs: int,
    device: torch.device,
    seed: int,
) -> float:
    train_y = np.asarray(train_y, dtype=np.int64)
    test_y = np.asarray(test_y, dtype=np.int64)
    classes = int(max(train_y.max(initial=0), test_y.max(initial=0)) + 1)
    if classes < 2 or len(train_y) < 2 or len(test_y) < 1:
        return float(np.mean(test_y == train_y[0])) if len(test_y) else 0.0
    torch.manual_seed(seed)
    model = LabelMLP(train_emb.shape[1], classes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loader = DataLoader(
        TensorDataset(torch.tensor(train_emb, dtype=torch.float32), torch.tensor(train_y)),
        batch_size=32,
        shuffle=True,
    )
    model.train()
    for _ in range(epochs):
        for feats, labels in loader:
            feats, labels = feats.to(device), labels.to(device)
            optimizer.zero_grad()
            loss = F.cross_entropy(model(feats), labels)
            loss.backward()
            optimizer.step()
    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor(test_emb, dtype=torch.float32, device=device))
        pred = logits.argmax(dim=1).cpu().numpy()
    return float(np.mean(pred == test_y))
