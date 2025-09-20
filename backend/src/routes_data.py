import os
from pathlib import Path
from typing import Optional
from flask import request, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
import pandas as pd
from sqlalchemy.orm import Session
from .db import get_db
from .models import Dataset
from .security import FileEncryptor


ALLOWED_EXTS = {".csv", ".xlsx"}


def secure_filename(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in ("_", ".", "-"))


def register_data_routes(app, settings):
    upload_dir: Path = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Prepare encryption key
    key = FileEncryptor.load_or_create_key(Path(settings.data_key_file))
    enc = FileEncryptor(key)

    @app.post("/upload")
    @jwt_required(optional=True)
    def upload():
        if "file" not in request.files:
            return {"error": "no file"}, 400
        f = request.files["file"]
        if not f.filename:
            return {"error": "empty filename"}, 400
        ext = Path(f.filename).suffix.lower()
        if ext not in ALLOWED_EXTS:
            return {"error": "unsupported file type"}, 400

        safe_name = secure_filename(f.filename)
        target = upload_dir / (safe_name + ".enc")

        # Encrypt file contents at rest
        raw = f.read()
        target.write_bytes(enc.encrypt(raw))

        # Get user ID from JWT token (if authenticated)
        user_id = get_jwt_identity()
        owner_id = int(user_id) if user_id else 0

        # Persist record
        db: Session = next(get_db())
        try:
            ds = Dataset(owner_id=owner_id, filename=str(target), original_name=f.filename, meta={})
            db.add(ds)
            db.commit()
            return {"dataset_id": ds.id, "filename": f.filename}
        finally:
            db.close()

    def _load_df(ds: Dataset) -> pd.DataFrame:
        # Decrypt and parse in-memory
        blob = Path(ds.filename).read_bytes()
        data = enc.decrypt(blob)
        ext = Path(ds.original_name).suffix.lower()
        if ext == ".csv":
            from io import BytesIO
            return pd.read_csv(BytesIO(data))
        else:
            from io import BytesIO
            return pd.read_excel(BytesIO(data))

    @app.get("/data/<int:dataset_id>")
    @jwt_required(optional=True)
    def data_head(dataset_id: int):
        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds:
                return {"error": "dataset not found"}, 404
            df = _load_df(ds)
            
            # Check if full data is requested
            full = request.args.get('full', 'false').lower() == 'true'
            
            if full:
                # Return full dataset (limit to reasonable size for frontend)
                max_rows = min(len(df), 10000)  # Limit to 10k rows for performance
                data_df = df.head(max_rows)
            else:
                # Return preview (first 50 rows)
                data_df = df.head(50)
            
            return {
                "columns": list(data_df.columns),
                "rows": data_df.fillna("").to_dict(orient="records"),
                "shape": [int(df.shape[0]), int(df.shape[1])],
                "is_full": full
            }
        finally:
            db.close()

    @app.get("/download/<int:dataset_id>")
    @jwt_required(optional=True)
    def download(dataset_id: int):
        db: Session = next(get_db())
        try:
            ds: Optional[Dataset] = db.get(Dataset, dataset_id)
            if not ds or not os.path.exists(ds.filename):
                return {"error": "dataset not found"}, 404
            # Decrypt to memory and send
            from io import BytesIO
            data = enc.decrypt(Path(ds.filename).read_bytes())
            bio = BytesIO(data)
            bio.seek(0)
            return send_file(bio, as_attachment=True, download_name=Path(ds.original_name).name)
        finally:
            db.close()