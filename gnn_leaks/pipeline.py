"""Train target models, run the three attacks, and compare defenses."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from gnn_leaks.data import load_dataset, property_matrix, split_indices, take
from gnn_leaks.defenses import apply_defense, fit_defense, select_under_budgets
from gnn_leaks.models import build_model, checkpoint_dict, embed_graphs, load_model, train_model
from gnn_leaks.property_attack import evaluate_property_attack, train_property_attack
from gnn_leaks.reconstruction import evaluate_reconstruction, train_decoder
from gnn_leaks.seed import get_device, set_seed
from gnn_leaks.serialize import write_json
from gnn_leaks.subgraph_attack import build_pairs, train_subgraph_attack
from gnn_leaks.utility import utility_accuracy


class Logger:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = path.open("a", encoding="utf-8")

    def log(self, message: str) -> None:
        print(message, flush=True)
        self.handle.write(message + "\n")
        self.handle.flush()


def _mean(scores: dict[str, float]) -> float:
    return float(np.mean(list(scores.values()))) if scores else 0.0


def _strip_model(result: dict) -> dict:
    return {key: value for key, value in result.items() if key not in {"model", "test_labels"}}


def _repeat_rows(embeddings: np.ndarray) -> np.ndarray:
    return np.repeat(embeddings, 2, axis=0).astype(np.float32)


def _defense_grid(config: dict) -> list[tuple[str, float]]:
    grid = [("none", 0.0)]
    for scale in config.get("laplace_absolute_scales", []):
        grid.append(("laplace_absolute", float(scale)))
    for mult in config.get("noise_multipliers", []):
        grid.append(("laplace", float(mult)))
        grid.append(("gaussian", float(mult)))
    for width in config.get("pca_components", []):
        grid.append(("pca", int(width)))
    for bits in config.get("quant_bits", []):
        grid.append(("quantize", int(bits)))
    return grid


def _train_or_load(name, graphs_train, graphs_test, arch, path: Path, config, device, logger: Logger, seed):
    if path.exists() and not config.get("force_retrain", False):
        model, payload = load_model(str(path), device)
        if payload.get("arch") == arch:
            logger.log(f"  loaded {path.name} test_acc={payload.get('test_acc')}")
            return model, float(payload.get("test_acc", 0.0))
    model = build_model(**arch)
    acc = train_model(
        name,
        model,
        graphs_train,
        graphs_test,
        epochs=int(config["target_epochs"]),
        batch_size=int(config["batch_size"]),
        use_aux_loss=bool(config.get("use_aux_loss", False)),
        device=device,
        seed=seed,
        log=logger.log,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint_dict(name, model, arch, acc, seed), path)
    logger.log(f"  saved {path.name} test_acc={acc:.3f}")
    return model, acc


def run_config(config: dict, output_dir: str | Path) -> dict:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "config.json", config)
    logger = Logger(output / "run.log")
    set_seed(int(config["seed"]))
    device = get_device()
    torch.set_num_threads(int(config.get("num_threads", 4)))
    logger.log(f"device={device} seed={config['seed']}")
    records = []
    for dataset_name in config["datasets"]:
        try:
            record = run_dataset(config, dataset_name, output, device, logger)
            records.extend(record)
        except Exception as exc:
            logger.log(f"FAILED {dataset_name}: {exc}")
            records.append({"dataset": dataset_name, "error": str(exc)})
    summary = {"config": config, "runs": records, "privacy_note": "Defenses are heuristic embedding post-processing. They are not a differential-privacy guarantee."}
    write_json(output / "summary.json", summary)
    from gnn_leaks.plotting import plot_summary
    from gnn_leaks.report import write_report

    plot_summary(summary, output / "figures")
    write_report(summary, output / "REPORT.md")
    logger.log(f"wrote {output / 'summary.json'}")
    return summary


def run_dataset(config, dataset_name, output: Path, device, logger: Logger) -> list[dict]:
    logger.log(f"=== dataset {dataset_name} ===")
    graphs, info = load_dataset(
        dataset_name,
        max_nodes=int(config["max_nodes"]),
        max_graphs=int(config["max_graphs"]),
        seed=int(config["seed"]),
        raw_root=config.get("raw_root", "data/raw"),
    )
    if len(graphs) < 8:
        raise RuntimeError(f"{dataset_name} kept only {len(graphs)} graphs under max_nodes={config['max_nodes']}")
    splits = split_indices(
        len(graphs),
        float(config["target_ratio"]),
        float(config["shadow_ratio"]),
        float(config["attack_train_ratio"]),
        int(config["seed"]),
    )
    info["splits"] = {key: len(value) for key, value in splits.items()}
    info["num_features"] = int(graphs[0].x.shape[1])
    info["num_classes"] = len({g.y for g in graphs})
    dataset_dir = output / dataset_name
    write_json(dataset_dir / "dataset.json", info)
    write_json(dataset_dir / "split.json", splits)
    logger.log(
        f"  graphs={len(graphs)} features={info['num_features']} classes={info['num_classes']} "
        f"splits={info['splits']}"
    )
    logger.log("  computing graph properties")
    props = property_matrix(graphs)
    records = []
    for model_name in config["models"]:
        records.append(
            run_model(config, dataset_name, model_name, graphs, splits, props, info, dataset_dir / model_name, device, logger)
        )
    return records


def run_model(config, dataset_name, model_name, graphs, splits, props, info, out: Path, device, logger) -> dict:
    logger.log(f"--- {dataset_name} / {model_name} ---")
    out.mkdir(parents=True, exist_ok=True)
    in_channels = int(graphs[0].x.shape[1])
    num_classes = int(info["num_classes"])
    max_nodes = int(config["max_nodes"])
    hidden = int(config.get("hidden_channels", 64))
    arch = {
        "name": model_name,
        "in_channels": in_channels,
        "num_classes": num_classes,
        "max_nodes": max_nodes,
        "hidden_channels": hidden,
    }
    seed = int(config["seed"])
    target, target_acc = _train_or_load(
        model_name, take(graphs, splits["target"]), take(graphs, splits["attack_test"]), arch, out / "target.pt", config, device, logger, seed
    )
    use_shadow = bool(config.get("use_shadow", False)) and len(splits["shadow"]) >= 4
    if use_shadow:
        shadow, shadow_acc = _train_or_load(
            model_name,
            take(graphs, splits["shadow"]),
            take(graphs, splits["target"]),
            arch,
            out / "shadow.pt",
            config,
            device,
            logger,
            seed + 1,
        )
    else:
        shadow, shadow_acc = target, target_acc
        logger.log("  shadow model falls back to the target model")

    batch_size = int(config["batch_size"])
    attack_train = take(graphs, splits["attack_train"])
    attack_test = take(graphs, splits["attack_test"])
    target_train_emb = embed_graphs(target, attack_train, batch_size, device).numpy()
    shadow_train_emb = embed_graphs(shadow, attack_train, batch_size, device).numpy()
    target_test_emb = embed_graphs(target, attack_test, batch_size, device).numpy()
    calib_emb = embed_graphs(target, take(graphs, splits["target"]), batch_size, device).numpy()
    train_y = np.asarray([g.y for g in attack_train], dtype=np.int64)
    test_y = np.asarray([g.y for g in attack_test], dtype=np.int64)
    np.savez_compressed(
        out / "embeddings.npz",
        target_train_emb=target_train_emb,
        shadow_train_emb=shadow_train_emb,
        target_test_emb=target_test_emb,
        calibration_emb=calib_emb,
        train_y=train_y,
        test_y=test_y,
        **{f"train_{name}": props[name][splits["attack_train"]] for name in props},
        **{f"test_{name}": props[name][splits["attack_test"]] for name in props},
    )
    logger.log(f"  embeddings target_test={tuple(target_test_emb.shape)} dim={target_test_emb.shape[1]}")

    train_props = {name: props[name][splits["attack_train"]] for name in props}
    test_props = {name: props[name][splits["attack_test"]] for name in props}
    property_results = {}
    demo_bins = int(config.get("demo_bins", 4))
    for bins in config.get("property_bins", [4]):
        logger.log(f"  property inference bins={bins}")
        trained = train_property_attack(
            shadow_train_emb,
            target_test_emb,
            train_props,
            test_props,
            num_classes=int(bins),
            epochs=int(config["attack_epochs"]),
            seed=seed,
            device=device,
        )
        if int(bins) == demo_bins:
            torch.save(
                {
                    "state_dict": trained["model"].state_dict(),
                    "in_dim": int(shadow_train_emb.shape[1]),
                    "properties": trained["properties"],
                    "num_classes": int(bins),
                    "bins": trained["bins"],
                },
                out / "property_attack.pt",
            )
        property_results[str(bins)] = _strip_model(trained)
        logger.log(f"    acc={trained['accuracy']}")
    write_json(out / "property.json", property_results)

    subgraph_results = {}
    if config.get("run_subgraph", True):
        for method in config.get("subgraph_methods", []):
            logger.log(f"  subgraph inference {method}")
            train_pairs = build_pairs(
                graphs, splits["attack_train"], splits["attack_test"], shadow_train_emb, method, float(config["subgraph_node_ratio"]), seed
            )
            test_pairs = build_pairs(
                graphs, splits["attack_test"], splits["attack_train"], target_test_emb, method, float(config["subgraph_node_ratio"]), seed + 1
            )
            trained = train_subgraph_attack(
                model_name,
                in_channels,
                num_classes,
                max_nodes,
                hidden,
                train_pairs,
                test_pairs,
                epochs=int(config["subgraph_epochs"]),
                batch_size=batch_size,
                device=device,
                seed=seed,
            )
            subgraph_results[method] = _strip_model(trained)
            if method == config.get("subgraph_methods", ["random_walk"])[0]:
                torch.save(trained["model"].state_dict(), out / "subgraph_attack.pt")
                np.savez_compressed(out / "subgraph_pairs.npz", **{f"train_{k}": v for k, v in train_pairs.items()}, **{f"test_{k}": v for k, v in test_pairs.items()})
            logger.log(f"    auc={trained['roc_auc']:.3f} acc={trained['accuracy']:.3f}")
    write_json(out / "subgraph.json", subgraph_results)

    recon = {"skipped": True}
    if config.get("run_recon", True):
        recon_max = int(config["recon_max_nodes"])
        cap = int(config.get("recon_max_graphs", 40))
        tr_idx = [i for i, g in enumerate(attack_train) if g.num_nodes <= recon_max][:cap]
        te_idx = [i for i, g in enumerate(attack_test) if g.num_nodes <= recon_max][:cap]
        if len(tr_idx) >= 4 and len(te_idx) >= 2:
            logger.log(f"  reconstruction train={len(tr_idx)} test={len(te_idx)}")
            decoder = train_decoder(
                target_train_emb[tr_idx],
                [attack_train[i] for i in tr_idx],
                epochs=int(config["recon_epochs"]),
                max_nodes=recon_max,
                device=device,
                seed=seed,
            )
            torch.save({"state_dict": decoder.state_dict(), "max_nodes": recon_max, "embedding_dim": int(target_train_emb.shape[1])}, out / "decoder.pt")
            recon = evaluate_reconstruction(decoder, target_test_emb[te_idx], [attack_test[i] for i in te_idx], device)
            recon["skipped"] = False
            logger.log(f"    wl={recon['wl_similarity']:.3f}")
        else:
            logger.log("  reconstruction skipped: not enough graphs under recon_max_nodes")
    write_json(out / "reconstruction.json", recon)

    defense = {"skipped": True}
    if config.get("run_defense", True):
        logger.log("  defenses")
        defense = run_defenses(
            config,
            model_name,
            calib_emb,
            target_train_emb,
            shadow_train_emb,
            target_test_emb,
            train_y,
            test_y,
            train_props,
            test_props,
            subgraph_results,
            graphs,
            splits,
            in_channels,
            num_classes,
            max_nodes,
            hidden,
            batch_size,
            device,
            seed,
            logger,
        )
    write_json(out / "defense.json", defense)

    return {
        "dataset": dataset_name,
        "model": model_name,
        "embedding_dim": int(target_test_emb.shape[1]),
        "target_test_acc": target_acc,
        "shadow_test_acc": shadow_acc,
        "use_shadow": use_shadow,
        "num_train_attack": len(attack_train),
        "num_test_attack": len(attack_test),
        "property": property_results,
        "subgraph": subgraph_results,
        "reconstruction": recon,
        "defense": defense,
    }


def run_defenses(
    config,
    model_name,
    calib_emb,
    target_train_emb,
    shadow_train_emb,
    target_test_emb,
    train_y,
    test_y,
    train_props,
    test_props,
    subgraph_results,
    graphs,
    splits,
    in_channels,
    num_classes,
    max_nodes,
    hidden,
    batch_size,
    device,
    seed,
    logger,
) -> dict:
    epochs = int(config["utility_epochs"])
    clean_utility = utility_accuracy(target_train_emb, train_y, target_test_emb, test_y, epochs, device, seed)
    demo_bins = int(config.get("demo_bins", 4))
    clean_attack = train_property_attack(
        shadow_train_emb, target_test_emb, train_props, test_props, demo_bins, int(config["attack_epochs"]), seed, device
    )
    clean_scores = clean_attack["accuracy"]
    rows = []
    rng = np.random.default_rng(seed)
    do_sub = model_name in config.get("defense_subgraph_models", [])
    sub_method = "random_walk"
    sub_grid = _normalize_grid(config.get("defense_subgraph_grid", []))
    if do_sub:
        base_train_pairs = build_pairs(
            graphs, splits["attack_train"], splits["attack_test"], shadow_train_emb, sub_method, float(config["subgraph_node_ratio"]), seed
        )
        base_test_pairs = build_pairs(
            graphs, splits["attack_test"], splits["attack_train"], target_test_emb, sub_method, float(config["subgraph_node_ratio"]), seed + 1
        )

    for name, strength in _defense_grid(config):
        spec = fit_defense("none" if name == "none" else name, strength, calib_emb)
        local_rng = np.random.default_rng(rng.integers(0, 2**31 - 1))
        def_train = apply_defense(spec, target_train_emb, local_rng)
        def_shadow = apply_defense(spec, shadow_train_emb, local_rng)
        def_test = apply_defense(spec, target_test_emb, local_rng)
        utility = utility_accuracy(def_train, train_y, def_test, test_y, epochs, device, seed)
        if name == "none":
            aware_scores = clean_scores
            unaware_scores = clean_scores
        else:
            aware = train_property_attack(
                def_shadow, def_test, train_props, test_props, demo_bins, int(config["attack_epochs"]), seed, device
            )
            aware_scores = aware["accuracy"]
            unaware_scores = evaluate_property_attack(
                clean_attack["model"], def_test, clean_attack["test_labels"], clean_attack["properties"], device
            )
        row = {
            "defense": name,
            "strength": strength,
            "detail": {
                key: spec[key]
                for key in ("scale", "std", "components", "bits")
                if key in spec
            },
            "utility": utility,
            "property_aware": aware_scores,
            "property_aware_mean": _mean(aware_scores),
            "property_unaware": unaware_scores,
            "property_unaware_mean": _mean(unaware_scores),
        }
        if do_sub and (name == "none" or (name, strength) in sub_grid):
            train_pairs = dict(base_train_pairs)
            test_pairs = dict(base_test_pairs)
            train_pairs["emb"] = _repeat_rows(def_shadow)
            test_pairs["emb"] = _repeat_rows(def_test)
            sub_aware = train_subgraph_attack(
                model_name, in_channels, num_classes, max_nodes, hidden, train_pairs, test_pairs,
                epochs=int(config["subgraph_epochs"]), batch_size=batch_size, device=device, seed=seed,
            )
            clean_pairs = dict(base_train_pairs)
            held_test = dict(base_test_pairs)
            held_test["emb"] = _repeat_rows(def_test)
            sub_unaware = train_subgraph_attack(
                model_name, in_channels, num_classes, max_nodes, hidden, clean_pairs, held_test,
                epochs=max(3, int(config["subgraph_epochs"]) // 2), batch_size=batch_size, device=device, seed=seed,
            )
            row["subgraph_aware_auc"] = sub_aware["roc_auc"]
            row["subgraph_unaware_auc"] = sub_unaware["roc_auc"]
        rows.append(row)
        logger.log(
            f"    {name} {strength}: utility={utility:.3f} "
            f"aware={row['property_aware_mean']:.3f} unaware={row['property_unaware_mean']:.3f}"
        )

    comparable = [row for row in rows if row["defense"] != "none"]
    budgets = select_under_budgets(
        comparable,
        [float(b) for b in config.get("utility_budgets", [0.95, 0.9, 0.8])],
        utility_key="utility",
        privacy_key="property_aware_mean",
        clean_utility=clean_utility,
    )
    return {
        "skipped": False,
        "demo_bins": demo_bins,
        "clean_utility": clean_utility,
        "clean_property": clean_scores,
        "clean_property_mean": _mean(clean_scores),
        "rows": rows,
        "utility_budgets": budgets,
        "note": "Noise scales are not differential-privacy epsilons.",
    }


def _normalize_grid(grid) -> set:
    normalized = set()
    for name, strength in grid:
        if name in {"pca", "quantize"}:
            normalized.add((name, int(strength)))
        else:
            normalized.add((name, float(strength)))
    return normalized
