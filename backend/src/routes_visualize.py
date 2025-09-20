from io import BytesIO
from flask import send_file, request
from flask_jwt_extended import jwt_required
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy.orm import Session
from typing import Optional
from .db import get_db
from .models import Dataset


plt.switch_backend("Agg")


def register_visualize_routes(app, settings):
    @app.post("/visualize/scatter")
    @jwt_required(optional=True)
    def scatter():
        payload = request.get_json() or {}
        dataset_id = int(payload.get("dataset_id", 0))
        x_col = payload.get("x")
        y_col = payload.get("y")
        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds:
                return {"error": "dataset not found"}, 404
            if ds.filename.endswith('.csv'):
                df = pd.read_csv(ds.filename)
            else:
                df = pd.read_excel(ds.filename)
            fig, ax = plt.subplots(figsize=(5,4))
            ax.scatter(df[x_col], df[y_col], alpha=0.6)
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col)
            ax.set_title("Scatter")
            buf = BytesIO()
            fig.tight_layout()
            fig.savefig(buf, format='png')
            buf.seek(0)
            return send_file(buf, mimetype='image/png')
        finally:
            db.close()