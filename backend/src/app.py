from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from .config import Settings
from .db import init_db
from .routes import register_routes


def create_app() -> Flask:
    settings = Settings()
    app = Flask(__name__)

    app.config["JWT_SECRET_KEY"] = settings.jwt_secret
    app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB

    CORS(app, supports_credentials=True)
    JWTManager(app)

    init_db(settings)
    register_routes(app, settings)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000, debug=True)