from pathlib import Path
from flask import send_file, send_from_directory, request
from flask_jwt_extended import jwt_required
from sqlalchemy.orm import Session
from typing import Optional
from .db import get_db
from .models import SegmentationRun


def register_export_routes(app, settings):
    export_dir = Path(settings.export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    @app.get("/export/<int:run_id>")
    @jwt_required(optional=True)
    def export_result(run_id: int):
        db: Session = next(get_db())
        try:
            run: Optional[SegmentationRun] = db.get(SegmentationRun, run_id)
            if not run:
                return {"error": "not found"}, 404
            return send_file(run.result_path, as_attachment=True)
        finally:
            db.close()

    # Serve files directly from the exports directory (CSV/XLSX)
    @app.get("/exports/<path:filename>")
    @jwt_required(optional=True)
    def export_file(filename: str):
        path = export_dir / filename
        if not path.exists():
            return {"error": "file not found"}, 404
        return send_from_directory(export_dir, filename, as_attachment=True)

    @app.post("/export/pdf")
    @jwt_required(optional=True)
    def export_pdf():
        # Placeholder for PDF generation
        payload = request.get_json() or {}
        return {"message": "PDF generation not implemented", "payload": payload}, 501