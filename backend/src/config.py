from pydantic import Field
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Secrets and config
    jwt_secret: str = Field(default="change-me-super-secret")
    db_url: str = Field(default="sqlite:///./data/app.db")
    upload_dir: Path = Field(default=Path("./uploads"))
    export_dir: Path = Field(default=Path("./exports"))
    data_key_file: Path = Field(default=Path("./data/fernet.key"))  # encryption key storage

    class Config:
        env_prefix = "CS_"
        env_file = ".env"