"""Embedding post-processing defenses.

Laplace noise reproduces the repository's perturbation. Gaussian noise, PCA
reconstruction, and uniform quantization are the comparative extension.

None of these mechanisms is calibrated as differential privacy. A noise scale
here is a heuristic knob, not an epsilon.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA


def embedding_std(embeddings: np.ndarray) -> float:
    return float(max(np.std(embeddings), 1e-8))


def fit_defense(name: str, strength, calibration: np.ndarray) -> dict:
    """Public post-processing parameters, fit without the test split.

    ``strength`` is an absolute Laplace scale, a noise multiplier, a PCA
    width, or a bit width, depending on ``name``.
    """
    calibration = np.asarray(calibration, dtype=np.float64)
    spec = {"name": name, "strength": strength}
    if name == "laplace_absolute":
        spec["scale"] = float(strength)
    elif name == "laplace":
        spec["scale"] = float(strength) * embedding_std(calibration)
    elif name == "gaussian":
        spec["std"] = float(strength) * embedding_std(calibration)
    elif name == "pca":
        width = int(strength)
        components = max(1, min(width, calibration.shape[0], calibration.shape[1]))
        pca = PCA(n_components=components, svd_solver="full", random_state=0)
        pca.fit(calibration)
        spec["pca"] = pca
        spec["components"] = components
    elif name == "quantize":
        bits = int(strength)
        low = calibration.min(axis=0)
        high = calibration.max(axis=0)
        spec.update({"bits": bits, "low": low, "high": high})
    elif name == "none":
        pass
    else:
        raise ValueError(f"unsupported defense: {name}")
    return spec


def apply_defense(spec: dict, embeddings: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    embeddings = np.asarray(embeddings, dtype=np.float64)
    name = spec["name"]
    if name == "none":
        return embeddings.copy()
    if name in {"laplace", "laplace_absolute"}:
        scale = float(spec["scale"])
        if scale == 0:
            return embeddings.copy()
        return embeddings + rng.laplace(0.0, scale, size=embeddings.shape)
    if name == "gaussian":
        std = float(spec["std"])
        if std == 0:
            return embeddings.copy()
        return embeddings + rng.normal(0.0, std, size=embeddings.shape)
    if name == "pca":
        pca: PCA = spec["pca"]
        return pca.inverse_transform(pca.transform(embeddings))
    if name == "quantize":
        bits = int(spec["bits"])
        if bits >= 16:
            return embeddings.copy()
        low = spec["low"]
        high = spec["high"]
        span = np.maximum(high - low, 1e-8)
        levels = max(2, 2 ** bits)
        unit = np.clip((embeddings - low) / span, 0.0, 1.0)
        quantized = np.round(unit * (levels - 1)) / (levels - 1)
        return quantized * span + low
    raise ValueError(f"unsupported defense: {name}")


def select_under_budgets(
    rows: list[dict],
    budgets: list[float],
    utility_key: str,
    privacy_key: str,
    clean_utility: float,
) -> dict[str, dict | None]:
    """Pick the lowest attack score that still meets each utility budget.

    A budget of 0.9 means downstream accuracy must stay at least 90% of the
    undefended embedding classifier. Lower ``privacy_key`` is better privacy.
    """
    chosen: dict[str, dict | None] = {}
    for budget in budgets:
        floor = float(budget) * float(clean_utility)
        feasible = [row for row in rows if float(row[utility_key]) + 1e-12 >= floor]
        if not feasible:
            chosen[str(budget)] = None
            continue
        feasible.sort(key=lambda row: (float(row[privacy_key]), -float(row[utility_key])))
        best = dict(feasible[0])
        best["budget"] = float(budget)
        best["utility_floor"] = floor
        chosen[str(budget)] = best
    return chosen
