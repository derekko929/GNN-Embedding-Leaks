"""Bucketization, baselines, WL subtree similarity, and graph-statistic distances."""

from __future__ import annotations

import math
from collections import Counter

import networkx as nx
import numpy as np


def equal_freq_bins(values: np.ndarray, num_class: int) -> np.ndarray:
    """Quantile edges used by ``reference/lib_property_infer/attack.py``."""
    if num_class < 2:
        raise ValueError("num_class must be at least 2")
    order = np.sort(np.asarray(values, dtype=np.float64))
    bins = np.zeros(num_class - 1, dtype=np.float64)
    unit = order.size / num_class
    last = order.size - 1
    for i in range(num_class - 1):
        lo = min(int(np.floor(unit * (i + 1))), last)
        hi = min(int(np.ceil(unit * (i + 1))), last)
        bins[i] = 0.5 * (order[lo] + order[hi])
    return bins


def digitize(values: np.ndarray, bins: np.ndarray) -> np.ndarray:
    return np.digitize(np.asarray(values, dtype=np.float64), bins).astype(np.int64)


def property_baselines(train_labels: np.ndarray, test_labels: np.ndarray, bins: np.ndarray) -> dict[str, float]:
    """Original constant baseline, plus a majority-class baseline.

    The repository re-digitizes the mean training *class index* with the
    property-value bin edges, and divides by the training-set size. The
    corrected entry uses the test-set size. Majority is the usual constant
    predictor and is reported alongside the repository formula.
    """
    train_labels = np.asarray(train_labels)
    test_labels = np.asarray(test_labels)
    majority = Counter(train_labels.tolist()).most_common(1)[0][0]
    mean_label = float(np.mean(train_labels))
    constant = digitize(np.full(test_labels.shape, mean_label), bins)
    hits = float(np.sum(constant == test_labels))
    return {
        "majority": float(np.mean(test_labels == majority)),
        "repository_mean_bucket": hits / max(len(test_labels), 1),
        "repository_mean_bucket_train_denominator": hits / max(len(train_labels), 1),
    }


def wl_subtree_similarity(graph: nx.Graph, other: nx.Graph, iterations: int = 10) -> float:
    """Normalized WL subtree kernel. Identical graphs score 1."""
    if graph.number_of_nodes() == 0 or other.number_of_nodes() == 0:
        return 0.0
    g_nodes = list(graph.nodes())
    h_nodes = list(other.nodes())
    g_color = {node: graph.degree(node) for node in g_nodes}
    h_color = {node: other.degree(node) for node in h_nodes}
    kernel = 0.0
    self_g = 0.0
    self_h = 0.0
    for _ in range(iterations + 1):
        cg = Counter(g_color.values())
        ch = Counter(h_color.values())
        labels = set(cg) | set(ch)
        kernel += sum(cg[label] * ch[label] for label in labels)
        self_g += sum(count * count for count in cg.values())
        self_h += sum(count * count for count in ch.values())
        sig_g = {
            node: (g_color[node], tuple(sorted(g_color[nbr] for nbr in graph.neighbors(node))))
            for node in g_nodes
        }
        sig_h = {
            node: (h_color[node], tuple(sorted(h_color[nbr] for nbr in other.neighbors(node))))
            for node in h_nodes
        }
        vocab = {sig: i for i, sig in enumerate(sorted(set(sig_g.values()) | set(sig_h.values())))}
        g_color = {node: vocab[sig_g[node]] for node in g_nodes}
        h_color = {node: vocab[sig_h[node]] for node in h_nodes}
    if self_g == 0 or self_h == 0:
        return 0.0
    return float(kernel / math.sqrt(self_g * self_h))


def _cosine(left: np.ndarray, right: np.ndarray) -> float:
    left = np.asarray(left, dtype=np.float64).ravel()
    right = np.asarray(right, dtype=np.float64).ravel()
    denom = np.linalg.norm(left) * np.linalg.norm(right)
    if denom == 0:
        return 0.0
    return float(np.dot(left, right) / denom)


def histogram_cosine(left: np.ndarray, right: np.ndarray, bins: np.ndarray) -> float:
    left_hist, _ = np.histogram(left, bins=bins)
    right_hist, _ = np.histogram(right, bins=bins)
    return _cosine(left_hist.astype(np.float64), right_hist.astype(np.float64))


def graph_statistics(graph: nx.Graph) -> dict[str, np.ndarray]:
    degrees = np.asarray([deg for _, deg in graph.degree()], dtype=np.float64)
    clustering = np.asarray(list(nx.clustering(graph).values()), dtype=np.float64) if graph.number_of_nodes() else np.zeros(0)
    betweenness = np.asarray(list(nx.betweenness_centrality(graph).values()), dtype=np.float64) if graph.number_of_nodes() else np.zeros(0)
    closeness = np.asarray(list(nx.closeness_centrality(graph).values()), dtype=np.float64) if graph.number_of_nodes() else np.zeros(0)
    return {
        "degree": degrees,
        "clustering": clustering,
        "betweenness": betweenness,
        "closeness": closeness,
    }


def statistic_similarity(original: nx.Graph, reconstructed: nx.Graph) -> dict[str, float]:
    left = graph_statistics(original)
    right = graph_statistics(reconstructed)
    degree_bins = np.arange(0, max(left["degree"].max(initial=0), right["degree"].max(initial=0), 1) + 2) - 0.5
    unit_bins = np.linspace(0.0, 1.0, 11)
    return {
        "degree_cosine": histogram_cosine(left["degree"], right["degree"], degree_bins),
        "clustering_cosine": histogram_cosine(left["clustering"], right["clustering"], unit_bins),
        "betweenness_cosine": histogram_cosine(left["betweenness"], right["betweenness"], unit_bins),
        "closeness_cosine": histogram_cosine(left["closeness"], right["closeness"], unit_bins),
    }
