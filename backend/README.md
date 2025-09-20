# Customer Segmentation Backend

## Setup
1. Create venv and install
```
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
```

2. Run
```
python -m src.app
```

## Environment
- CS_JWT_SECRET: JWT secret
- CS_DB_URL: SQLAlchemy DB URL (default sqlite:///./data/app.db)
- CS_UPLOAD_DIR: upload dir
- CS_EXPORT_DIR: export dir