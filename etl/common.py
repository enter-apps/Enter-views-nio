"""Controle de execução compartilhado pelos jobs (tabela etl_runs): idempotência por versão da origem."""
import traceback
import hashlib, json
import psycopg
from . import config


def row_hash(row: dict) -> str:
    row = {k: v for k, v in row.items() if k not in ("carga_em", "row_hash")}
    return hashlib.sha1(json.dumps(row, sort_keys=True, default=str).encode()).hexdigest()


def app_conn():
    return psycopg.connect(config.DATABASE_URL)


def start(app, job):
    with app.cursor() as c:
        c.execute("insert into etl_runs (job) values (%s) returning id", (job,))
        rid = c.fetchone()[0]
    app.commit()
    return rid


def last_version(app, job):
    with app.cursor() as c:
        c.execute("select source_data_input from etl_runs where job=%s and status='ok' order by id desc limit 1", (job,))
        r = c.fetchone()
    return r[0] if r else None


def skip(app, run_id, version):
    with app.cursor() as c:
        c.execute("update etl_runs set status='skipped', finished_at=now(), source_data_input=%s where id=%s", (version, run_id))
    app.commit()


def ok(app, run_id, version, total, changed, deleted):
    with app.cursor() as c:
        c.execute("""update etl_runs set status='ok', finished_at=now(), source_data_input=%s,
                     rows_total=%s, rows_changed=%s, rows_deleted=%s where id=%s""",
                  (version, total, changed, deleted, run_id))
    app.commit()


def fail(app, run_id):
    app.rollback()
    with app.cursor() as c:
        c.execute("update etl_runs set status='failed', finished_at=now(), error=%s where id=%s",
                  (traceback.format_exc()[-2000:], run_id))
    app.commit()


def upsert(cur, table, key, cols, rows, hash_col=True):
    """Grava só o que mudou (compara row_hash) e apaga o que saiu da origem. Devolve (mudou, apagados)."""
    cur.execute(f"select {key}, row_hash from {table}")
    atual = dict(cur.fetchall())
    novos = {r[key] for r in rows}
    mudou = [r for r in rows if atual.get(r[key]) != r["row_hash"]]
    apagar = [k for k in atual if k not in novos]
    if mudou:
        ph = ",".join(["%s"] * len(cols))
        upd = ",".join(f"{k}=excluded.{k}" for k in cols if k != key)
        cur.executemany(f"insert into {table} ({','.join(cols)}) values ({ph}) on conflict ({key}) do update set {upd}, carga_em=now()",
                        [[r[k] for k in cols] for r in mudou])
    if apagar:
        cur.execute(f"delete from {table} where {key} = any(%s)", (apagar,))
    return len(mudou), len(apagar)
