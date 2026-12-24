"""Confere o estado da migration 7b3e9c1a4d52 no banco."""

from sqlalchemy import text

from app.db.session import SessionLocal

db = SessionLocal()
try:
    revisao = db.execute(text("select version_num from alembic_version")).scalar()
    print("revisao:", revisao)

    definicao = db.execute(
        text(
            "select pg_get_constraintdef(oid) from pg_constraint "
            "where conname = 'ck_ocorrencia_tipo_ocorrencia'"
        )
    ).scalar()
    print("constraint:", definicao)

    posto = db.execute(
        text(
            "select is_nullable from information_schema.columns "
            "where table_name = 'abastecimento' and column_name = 'posto'"
        )
    ).scalar()
    print("posto nullable:", posto)
finally:
    db.close()