import hashlib
from dataclasses import dataclass
from cryptography.fernet import Fernet
from pathlib import Path


@dataclass
class PasswordHasher:
    # Simple salted SHA256 (for demo). For production, use argon2/bcrypt.
    salt: str = "static-salt"

    def hash(self, password: str) -> str:
        return hashlib.sha256((self.salt + password).encode()).hexdigest()

    def verify(self, password: str, hashed: str) -> bool:
        return self.hash(password) == hashed


class FileEncryptor:
    def __init__(self, key: bytes | None = None):
        self.key = key or Fernet.generate_key()
        self.fernet = Fernet(self.key)

    def encrypt(self, data: bytes) -> bytes:
        return self.fernet.encrypt(data)

    def decrypt(self, token: bytes) -> bytes:
        return self.fernet.decrypt(token)

    @staticmethod
    def load_or_create_key(path: Path) -> bytes:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            return path.read_bytes()
        key = Fernet.generate_key()
        path.write_bytes(key)
        return key