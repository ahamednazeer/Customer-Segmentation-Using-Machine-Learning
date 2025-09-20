from flask import request
from flask import jsonify
from flask_jwt_extended import create_access_token, jwt_required
from sqlalchemy.orm import Session
from .db import get_db
from .models import User
from .security import PasswordHasher
from typing import TypedDict


class LoginPayload(TypedDict):
    email: str
    password: str


def register_auth_routes(app, settings):
    hasher = PasswordHasher()

    @app.post("/auth/signup")
    def signup():
        payload: LoginPayload = request.get_json() or {}
        email = (payload.get("email") or "").strip().lower()
        password = payload.get("password") or ""
        role = payload.get("role") or "user"
        if not email or not password:
            return {"error": "email and password required"}, 400
        db: Session = next(get_db())
        try:
            if db.query(User).filter(User.email == email).first():
                return {"error": "email already exists"}, 400
            user = User(email=email, password_hash=hasher.hash(password), role=role)
            db.add(user)
            db.commit()
            return {"message": "ok"}
        finally:
            db.close()

    @app.post("/auth/login")
    def login():
        payload: LoginPayload = request.get_json() or {}
        email = (payload.get("email") or "").strip().lower()
        password = payload.get("password") or ""
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                return {"error": "invalid credentials"}, 401
            if not hasher.verify(password, user.password_hash):
                return {"error": "invalid credentials"}, 401
            token = create_access_token(identity=str(user.id))
            return {"access_token": token}
        finally:
            db.close()

    @app.get("/auth/me")
    @jwt_required()
    def me():
        return jsonify({"message": "ok"})