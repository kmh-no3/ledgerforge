# LedgerForge（ledgerforge）
> FIコア（GL→AP/AR）を“作って理解する”ための、SAPライクなミニERP会計エンジン

**Forge the Ledger. Learn FI.**

- 目的: SAP FIの「伝票・期間・台帳・統制・取消・消込・サブレジャ連携」を、最小実装で腹落ちさせる
- 対象: FIコンサル（AP/AR/GL）、FI領域リード志望、会計×システムを手で理解したいエンジニア
- 注意: 本プロジェクトはSAP社とは無関係（学習・検証用途）

## Quickstart
```bash
# 1. 起動
docker compose up -d

# 2. マイグレーション
pip install -e ".[dev]" && alembic upgrade head

# 3. マスタデータ投入（初回のみ）
python -m scripts.seed

# 4. API起動
uvicorn ledgerforge.api.main:app --reload
```
- OpenAPI: `http://localhost:8000/docs`

## Docs
- 仕様: `docs/SPEC.md`
- ADR: `docs/ADR/`

## リポジトリ構成（概要）
```
ledgerforge/
  README.md
  pyproject.toml
  alembic.ini, alembic/
  scripts/
    seed.py          # マスタデータ投入
  docs/
    SPEC.md
    ADR/
  src/ledgerforge/
    api/             # FastAPI routes
    core/            # config, db
    models/          # SQLAlchemy models
    schemas/         # Pydantic schemas
    services/        # ビジネスロジック
  tests/
  docker-compose.yml
```
