from pathlib import Path
from typing import Optional
from flask import request
from flask_jwt_extended import jwt_required
import pandas as pd
from sqlalchemy.orm import Session
from .db import get_db
from .models import Dataset, SegmentationRun
from .ml.pipeline import SegmentParams, run_segmentation, elbow_curve
from .security import FileEncryptor


def register_segment_routes(app, settings):
    export_dir = Path(settings.export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    # Decryption for datasets
    key = FileEncryptor.load_or_create_key(Path(settings.data_key_file))
    enc = FileEncryptor(key)

    @app.post("/preprocess")
    @jwt_required(optional=True)
    def preprocess_route():
        payload = request.get_json() or {}
        dataset_id = int(payload.get("dataset_id", 0))
        features = payload.get("features")
        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds:
                return {"error": "dataset not found"}, 404
            df = _load_df(ds, enc)
            X, cols = __pre(df, features)
            return {"columns": cols, "rows": X[:50].tolist()}
        finally:
            db.close()

    @app.post("/segment")
    @jwt_required(optional=True)
    def segment():
        payload = request.get_json() or {}
        dataset_id = int(payload.get("dataset_id", 0))
        algorithm = (payload.get("algorithm") or "auto").lower()

        # n_clusters can be null in auto/kmeans-auto-k mode
        raw_n = payload.get("n_clusters", None)
        n_clusters = None
        if raw_n is not None and str(raw_n).strip().lower() not in ("", "none", "null"):  # keep None otherwise
            try:
                n_clusters = int(raw_n)
            except Exception:
                n_clusters = None

        features = payload.get("features")
        interpretation_strategy = payload.get("interpretation_strategy", "auto")

        # Optional column mapping for interpretation
        column_mapping = payload.get("column_mapping")

        # Optional DBSCAN parameters
        raw_eps = payload.get("eps", None)
        eps = None
        try:
            eps = float(raw_eps) if raw_eps is not None and str(raw_eps).strip() != "" else None
        except Exception:
            eps = None
        try:
            min_samples = int(payload.get("min_samples", 5))
        except Exception:
            min_samples = 5

        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds:
                return {"error": "dataset not found"}, 404
            df = _load_df(ds, enc)

            params = SegmentParams(
                algorithm=algorithm,
                n_clusters=n_clusters,
                features=features,
                interpretation_strategy=interpretation_strategy,
                column_mapping=column_mapping,
                eps=eps,
                min_samples=min_samples,
            )
            result = run_segmentation(df, params)

            # Save labels to CSV and Excel using the actually used algorithm name
            used_algo = result.metrics.get("algorithm", algorithm)
            out_csv = export_dir / f"segment_{dataset_id}_{used_algo}.csv"
            out_xlsx = export_dir / f"segment_{dataset_id}_{used_algo}.xlsx"
            df_out = df.copy()
            df_out["cluster"] = result.labels
            df_out.to_csv(out_csv, index=False)
            try:
                df_out.to_excel(out_xlsx, index=False)
            except Exception:
                pass

            run = SegmentationRun(
                dataset_id=dataset_id,
                algorithm=used_algo,
                params={
                    "algorithm_requested": algorithm,
                    "n_clusters": n_clusters,
                    "features": features,
                    "interpretation_strategy": interpretation_strategy,
                    "eps": eps,
                    "min_samples": min_samples,
                },
                metrics=result.metrics,
                result_path=str(out_csv),
            )
            db.add(run)
            db.commit()

            response = {
                "labels": result.labels.tolist(),
                "metrics": result.metrics,
                "result_csv": f"/exports/{out_csv.name}",
                "result_xlsx": f"/exports/{out_xlsx.name}",
            }

            if result.interpretations:
                response["interpretations"] = result.interpretations

            return response
        finally:
            db.close()

    @app.post("/elbow")
    @jwt_required(optional=True)
    def elbow():
        payload = request.get_json() or {}
        dataset_id = int(payload.get("dataset_id", 0))
        k_min = int(payload.get("k_min", 2))
        k_max = int(payload.get("k_max", 10))
        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds:
                return {"error": "dataset not found"}, 404
            df = _load_df(ds, enc)
            ks, inertias = elbow_curve(df, k_min, k_max)
            return {"k": ks, "inertia": inertias}
        finally:
            db.close()


def _load_df(ds: Dataset, enc: FileEncryptor) -> pd.DataFrame:
    from io import BytesIO
    blob = Path(ds.filename).read_bytes()
    data = enc.decrypt(blob)
    ext = Path(ds.original_name).suffix.lower()
    if ext == ".csv":
        return pd.read_csv(BytesIO(data))
    return pd.read_excel(BytesIO(data))


def __pre(df, features):
    from .ml.pipeline import preprocess
    X, cols = preprocess(df, features)
    return X, cols