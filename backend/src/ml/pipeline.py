from dataclasses import dataclass
from typing import Literal, Optional, Dict, Any, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from .interpretations import get_segment_interpretations


Algorithm = Literal["auto", "kmeans", "hierarchical", "dbscan"]


@dataclass
class SegmentParams:
    # Set to "auto" to enable dynamic algorithm and hyperparameter selection
    algorithm: Algorithm = "auto"
    n_clusters: Optional[int] = 4  # If None and algorithm is kmeans/auto, will be chosen automatically
    features: Optional[list[str]] = None
    random_state: int = 42
    interpretation_strategy: str = "auto"
    # Optional mapping from canonical feature names to dataset columns
    # Supported keys: 'income', 'spending', 'age', 'recency', 'frequency', 'monetary'
    column_mapping: Optional[Dict[str, str]] = None
    # DBSCAN
    eps: Optional[float] = None  # If None and algorithm is dbscan/auto, will be estimated automatically
    min_samples: int = 5


@dataclass
class SegmentResult:
    labels: np.ndarray
    metrics: Dict[str, Any]
    interpretations: Optional[Dict[str, Any]] = None


def preprocess(df: pd.DataFrame, features: Optional[list[str]] = None) -> Tuple[np.ndarray, list[str]]:
    """Select numeric features, drop rows with NA, and standardize.
    Returns standardized array X and list of used feature names.
    """
    if features:
        df = df[features]
    df = df.select_dtypes(include=["number"]).dropna()
    scaler = StandardScaler()
    X = scaler.fit_transform(df.values)
    return X, list(df.columns)


def _safe_silhouette(X: np.ndarray, labels: np.ndarray) -> float:
    """Compute silhouette score safely, handling noise (-1) and degenerate cases."""
    unique = set(labels.tolist())
    # Handle DBSCAN noise by excluding -1 labels
    if -1 in unique:
        mask = labels != -1
        if mask.sum() < 2:
            return -1.0
        sub_labels = labels[mask]
        if len(set(sub_labels.tolist())) < 2:
            return -1.0
        try:
            return float(silhouette_score(X[mask], sub_labels))
        except Exception:
            return -1.0
    if len(unique) <= 1 or len(unique) >= len(labels):
        return -1.0
    try:
        return float(silhouette_score(X, labels))
    except Exception:
        return -1.0


def _choose_k_via_silhouette(
    X: np.ndarray,
    k_min: int = 2,
    k_max: int = 10,
    random_state: int = 42,
) -> Tuple[int, Dict[int, float]]:
    """Pick k that maximizes silhouette for KMeans."""
    ks = list(range(k_min, k_max + 1))
    sils: Dict[int, float] = {}
    best_k = ks[0]
    best_sil = -1.0
    for k in ks:
        km = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        labels = km.fit_predict(X)
        sil = _safe_silhouette(X, labels)
        sils[k] = sil
        if sil > best_sil:
            best_sil = sil
            best_k = k
    return best_k, sils


def _estimate_dbscan_eps(X: np.ndarray, min_samples: int = 5) -> float:
    """Heuristic to estimate DBSCAN eps via k-distance percentile."""
    n_neighbors = max(2, min_samples)
    nn = NearestNeighbors(n_neighbors=n_neighbors)
    nn.fit(X)
    distances, _ = nn.kneighbors(X)
    # Take the distance to the k-th neighbor
    kth_distances = distances[:, -1]
    # Use a high percentile as a robust estimate
    eps = float(np.percentile(kth_distances, 90))
    # Guard against zero eps on very tight clusters
    if eps <= 0:
        eps = float(np.mean(kth_distances) + np.std(kth_distances))
    # Final fallback
    return max(eps, 1e-6)


def _auto_select_strategy(
    X: np.ndarray,
    params: SegmentParams,
) -> Tuple[str, Dict[str, Any]]:
    """Choose algorithm and its key hyperparameters from data.

    Returns
    -------
    (algorithm, details) where details may include n_clusters or eps/min_samples and
    comparative silhouette scores.
    """
    # 1) Try KMeans with silhouette-based k selection
    best_k, k_sils = _choose_k_via_silhouette(X, k_min=2, k_max=10, random_state=params.random_state)
    km = KMeans(n_clusters=best_k, random_state=params.random_state, n_init=10)
    km_labels = km.fit_predict(X)
    km_sil = _safe_silhouette(X, km_labels)

    # 2) Try DBSCAN with heuristic eps
    eps = params.eps if params.eps is not None else _estimate_dbscan_eps(X, params.min_samples)
    db = DBSCAN(eps=eps, min_samples=params.min_samples)
    db_labels = db.fit_predict(X)
    db_sil = _safe_silhouette(X, db_labels)

    # 3) Prefer the model with higher silhouette; tie-breaker prefers simpler KMeans
    if db_sil > km_sil + 0.02:  # give DBSCAN a small margin due to noise handling
        return "dbscan", {
            "eps": eps,
            "min_samples": params.min_samples,
            "silhouette": db_sil,
            "candidate_silhouette": {"kmeans": km_sil, "dbscan": db_sil},
            "kmeans_sil_by_k": k_sils,
        }
    else:
        return "kmeans", {
            "n_clusters": best_k,
            "silhouette": km_sil,
            "candidate_silhouette": {"kmeans": km_sil, "dbscan": db_sil},
            "kmeans_sil_by_k": k_sils,
        }


def run_segmentation(df: pd.DataFrame, params: SegmentParams) -> SegmentResult:
    X, used_features = preprocess(df, params.features)

    chosen_algo = params.algorithm
    chosen_params: Dict[str, Any] = {}

    # Auto-mode: pick best algorithm/hyperparameters from data
    if params.algorithm == "auto" or (params.algorithm == "kmeans" and not params.n_clusters):
        chosen_algo, details = _auto_select_strategy(X, params)
        chosen_params.update(details)

    # Explicit algorithms fall back to provided params
    if chosen_algo == "kmeans":
        n_clusters = chosen_params.get("n_clusters", params.n_clusters or 4)
        model = KMeans(n_clusters=n_clusters, random_state=params.random_state, n_init=10)
        labels = model.fit_predict(X)
        metrics: Dict[str, Any] = {
            "inertia": float(model.inertia_),
            "silhouette": _safe_silhouette(X, labels),
            "features": used_features,
            "algorithm": "kmeans",
            "n_clusters": int(n_clusters),
        }
        # Include candidate comparisons if from auto
        if "candidate_silhouette" in chosen_params:
            metrics.update({
                "candidate_silhouette": chosen_params["candidate_silhouette"],
                "kmeans_sil_by_k": chosen_params.get("kmeans_sil_by_k"),
            })

    elif chosen_algo == "hierarchical":
        n_clusters = params.n_clusters or 4
        model = AgglomerativeClustering(n_clusters=n_clusters)
        labels = model.fit_predict(X)
        metrics = {
            "silhouette": _safe_silhouette(X, labels),
            "features": used_features,
            "algorithm": "hierarchical",
            "n_clusters": int(n_clusters),
        }

    elif chosen_algo == "dbscan":
        eps = chosen_params.get("eps", params.eps if params.eps is not None else _estimate_dbscan_eps(X, params.min_samples))
        model = DBSCAN(eps=eps, min_samples=params.min_samples)
        labels = model.fit_predict(X)
        metrics = {
            "silhouette": _safe_silhouette(X, labels),
            "features": used_features,
            "algorithm": "dbscan",
            "eps": float(eps),
            "min_samples": int(params.min_samples),
        }
        if "candidate_silhouette" in chosen_params:
            metrics.update({
                "candidate_silhouette": chosen_params["candidate_silhouette"],
                "kmeans_sil_by_k": chosen_params.get("kmeans_sil_by_k"),
            })

    else:
        raise ValueError("Unsupported algorithm")

    # Generate interpretations
    interpretations = None
    try:
        interpretations = get_segment_interpretations(
            df,
            labels,
            params.interpretation_strategy,
            column_mapping=params.column_mapping,
        )
    except Exception as e:
        # Non-fatal: interpretations depend on downstream logic
        print(f"Warning: Could not generate interpretations: {e}")

    return SegmentResult(labels=labels, metrics=metrics, interpretations=interpretations)


def elbow_curve(df: pd.DataFrame, k_min: int = 2, k_max: int = 10):
    X, _ = preprocess(df)
    ks = list(range(k_min, k_max + 1))
    inertias = []
    for k in ks:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        km.fit(X)
        inertias.append(float(km.inertia_))
    return ks, inertias