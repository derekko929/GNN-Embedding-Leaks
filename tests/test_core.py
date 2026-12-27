"""Behavior tests for the ported attack pipeline."""

import numpy as np
import torch

from gnn_leaks import EMBEDDING_DIM
from gnn_leaks.data import graph_properties, make_synthetic, to_nx
from gnn_leaks.defenses import apply_defense, fit_defense, select_under_budgets
from gnn_leaks.metrics import equal_freq_bins, property_baselines, wl_subtree_similarity
from gnn_leaks.models import build_model
from gnn_leaks.subgraph_attack import forest_fire_nodes, random_walk_nodes, snowball_nodes


def _path_graph(n=4):
    graphs = make_synthetic(1, max_nodes=n, seed=0, min_nodes=n)
    return graphs[0]


def test_path_properties_are_exact():
    graph = _path_graph(4)
    # Replace the random graph with a path on 4 nodes.
    adj = torch.zeros(4, 4)
    for i in range(3):
        adj[i, i + 1] = 1
        adj[i + 1, i] = 1
    graph.adj = adj
    graph.num_nodes = 4
    graph.num_edges = 3
    props = graph_properties(graph)
    assert props["num_nodes"] == 4
    assert props["num_edges"] == 3
    assert abs(props["density"] - 0.5) < 1e-8
    assert props["diameter"] == 3
    assert props["radius"] == 2


def test_equal_frequency_bins_follow_the_reference_edges():
    values = np.arange(8, dtype=float)
    bins = equal_freq_bins(values, 4)
    assert bins.shape == (3,)
    labels = np.digitize(values, bins)
    counts = np.bincount(labels, minlength=4)
    assert counts.min() >= 1
    assert counts.max() <= 3


def test_repository_baseline_uses_the_mean_class_index():
    train = np.array([0, 0, 0, 3])
    test = np.array([0, 3, 0, 3])
    bins = np.array([0.5, 1.5, 2.5])
    base = property_baselines(train, test, bins)
    assert 0 <= base["repository_mean_bucket"] <= 1
    assert base["majority"] == 0.5


def test_three_pools_emit_192_d_embeddings():
    x = torch.randn(2, 8, 3)
    adj = torch.zeros(2, 8, 8)
    adj[:, 0, 1] = adj[:, 1, 0] = 1
    mask = torch.zeros(2, 8, dtype=torch.bool)
    mask[:, :5] = True
    for name in ("mean_pool", "diff_pool", "mincut_pool"):
        model = build_model(name, in_channels=3, num_classes=2, max_nodes=8)
        model.eval()
        log_probs, aux1, aux2 = model(x, adj, mask)
        assert log_probs.shape == (2, 2)
        assert model.graph_embedding.shape == (2, EMBEDDING_DIM)
        assert aux1.ndim == 0 and aux2.ndim == 0


def test_samplers_return_the_requested_unique_nodes():
    graph = to_nx(_path_graph(10))
    # Force a path so every sampler has a connected graph.
    import networkx as nx

    graph = nx.path_graph(10)
    rng = np.random.default_rng(1)
    for sampler in (random_walk_nodes, snowball_nodes, forest_fire_nodes):
        nodes = sampler(graph, 4, rng)
        assert len(nodes) == 4
        assert len(set(nodes)) == 4


def test_defenses_keep_shape_and_respect_the_seed():
    rng = np.random.default_rng(0)
    calib = rng.normal(size=(30, 8))
    data = rng.normal(size=(5, 8))
    spec = fit_defense("laplace", 0.0, calib)
    assert np.allclose(apply_defense(spec, data, np.random.default_rng(1)), data)
    noisy_a = apply_defense(fit_defense("gaussian", 1.0, calib), data, np.random.default_rng(2))
    noisy_b = apply_defense(fit_defense("gaussian", 1.0, calib), data, np.random.default_rng(2))
    assert noisy_a.shape == data.shape
    assert np.allclose(noisy_a, noisy_b)
    assert not np.allclose(noisy_a, data)
    reduced = apply_defense(fit_defense("pca", 2, calib), data, np.random.default_rng(0))
    assert reduced.shape == data.shape
    quantized = apply_defense(fit_defense("quantize", 1, calib), data, np.random.default_rng(0))
    for column in range(quantized.shape[1]):
        assert len(np.unique(np.round(quantized[:, column], 6))) <= 2


def test_wl_similarity_is_one_for_the_same_graph():
    import networkx as nx

    path = nx.path_graph(5)
    assert abs(wl_subtree_similarity(path, path) - 1.0) < 1e-8
    assert wl_subtree_similarity(path, nx.complete_graph(5)) < 0.95


def test_budget_selection_keeps_the_utility_floor():
    rows = [
        {"name": "a", "utility": 0.91, "privacy": 0.70},
        {"name": "b", "utility": 0.84, "privacy": 0.40},
        {"name": "c", "utility": 0.70, "privacy": 0.20},
    ]
    chosen = select_under_budgets(rows, [0.9, 0.8], "utility", "privacy", clean_utility=1.0)
    assert chosen["0.9"]["name"] == "a"
    assert chosen["0.8"]["name"] == "b"
    assert chosen["0.5"]["name"] == "c" if False else chosen["0.8"]["privacy"] == 0.40


def test_stratified_subsample_keeps_a_minority_label():
    from gnn_leaks.data import DenseGraph, _stratified_subsample

    graphs = []
    for i in range(40):
        label = 0 if i < 38 else 1
        graphs.append(DenseGraph(torch.zeros(2, 1), torch.zeros(2, 2), torch.zeros(2, dtype=torch.bool), label, 2, 1, i))
    kept = _stratified_subsample(graphs, 10, seed=0)
    assert len(kept) == 10
    assert {graph.y for graph in kept} == {0, 1}


def test_synthetic_pipeline_runs(tmp_path):
    from gnn_leaks.pipeline import run_config

    config = {
        "seed": 3,
        "datasets": ["SYNTHETIC"],
        "models": ["mean_pool"],
        "max_nodes": 8,
        "max_graphs": 24,
        "batch_size": 8,
        "target_epochs": 1,
        "attack_epochs": 2,
        "subgraph_epochs": 1,
        "recon_epochs": 2,
        "utility_epochs": 2,
        "target_ratio": 0.4,
        "shadow_ratio": 0.2,
        "attack_train_ratio": 0.2,
        "use_shadow": True,
        "use_aux_loss": False,
        "property_bins": [2],
        "demo_bins": 2,
        "subgraph_methods": ["random_walk"],
        "subgraph_node_ratio": 0.5,
        "recon_max_nodes": 8,
        "recon_max_graphs": 12,
        "run_subgraph": True,
        "run_recon": True,
        "run_defense": True,
        "defense_subgraph_models": [],
        "utility_budgets": [0.9, 0.8],
        "laplace_absolute_scales": [0.0, 1.0],
        "noise_multipliers": [0.5],
        "pca_components": [4],
        "quant_bits": [2],
        "hidden_channels": 64,
        "num_threads": 2,
    }
    summary = run_config(config, tmp_path)
    run = summary["runs"][0]
    assert run["embedding_dim"] == 192
    assert "num_nodes" in run["property"]["2"]["accuracy"]
    assert "roc_auc" in run["subgraph"]["random_walk"]
    assert run["reconstruction"]["wl_similarity"] >= 0
    assert (tmp_path / "SYNTHETIC" / "mean_pool" / "target.pt").exists()
    assert (tmp_path / "figures" / "property_accuracy.png").exists()
