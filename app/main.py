"""API de leitura: devolve o snapshot compacto (colunar, gzip, ETag) e o indicador de atualização.
Filtros rodam no navegador; o servidor só serve dados já prontos (consulta barata, cache por carga)."""
import hashlib, json, os
import psycopg
from psycopg_pool import ConnectionPool
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import pathlib

pool = ConnectionPool(os.environ.get("DATABASE_URL", ""), min_size=1, max_size=4, open=False)
app = FastAPI(title="views-nio")
app.add_middleware(GZipMiddleware, minimum_size=1024)
_cache = {"run": None, "body": None, "etag": None}

COLS = ["id_processo","cnj","data_entrada","data_distribuicao","data_citacao","celula","status","tipo_encerramento",
        "orgao","uf","uf_cep","cep_status","data_fato_gerador","juiz","comarca","municipio_ibge","municipio","regiao","produto","objeto","sub_objeto","tipo_de_acao",
        "rito","valor_causa","adverso_escritorio","elegivel","risco","causa_real","tem_extracao","ped_mask","ass_mask","tem_alegacao","alegacao_mask","sob_mask"]


def require_user(request: Request):
    """Login = ingress do Enter Apps (Control Room). Ele autentica e entrega o e-mail em um cabeçalho, cujo nome vem
    de SSO_EMAIL_HEADER (descubra-o com IDENTITY_DIAGNOSTIC=on). Quem é liberado é definido no Control Room.
    Sem e-mail na requisição, nega. AUTH_MODE=off só para desenvolvimento local."""
    if os.environ.get("AUTH_MODE") == "off":
        return "dev"
    header = os.environ.get("SSO_EMAIL_HEADER")
    if not header:
        raise HTTPException(503, "SSO_EMAIL_HEADER não configurado")
    email = (request.headers.get(header) or "").strip().lower()
    if not email or "@" not in email:
        raise HTTPException(401, "não autenticado")
    return email


@app.get("/api/diagnostico-identidade")
def diagnostico_identidade(request: Request):
    """Só com IDENTITY_DIAGNOSTIC=on: lista nomes de cabeçalho para descobrir qual traz o e-mail (valores mascarados)."""
    if os.environ.get("IDENTITY_DIAGNOSTIC") != "on":
        raise HTTPException(404)
    skip = {"cookie", "authorization", "x-forwarded-for"}
    return {k: ("<e-mail>" if "@" in v else f"<{len(v)} caracteres>") for k, v in request.headers.items() if k.lower() not in skip}


@app.on_event("startup")
def _open():
    pool.open()


@app.on_event("shutdown")
def _close():
    pool.close()


def _last_run(cur):
    cur.execute("select id, finished_at, source_data_input, rows_total from etl_runs where status='ok' order by id desc limit 1")
    return cur.fetchone()


@app.get("/healthz")
def healthz():
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("select 1")
        run = _last_run(cur)
    return {"ok": True, "has_data": bool(run)}


@app.get("/api/meta")
def meta(user=Depends(require_user)):
    with pool.connection() as c, c.cursor() as cur:
        run = _last_run(cur)
    if not run:
        raise HTTPException(503, "sem carga ainda")
    return {"atualizado_em": run[1].isoformat(), "base_carregada_em": run[2], "processos": run[3]}


@app.get("/api/entradas")
def entradas(request: Request, user=Depends(require_user)):
    with pool.connection() as c, c.cursor() as cur:
        run = _last_run(cur)
        if not run:
            raise HTTPException(503, "sem carga ainda")
        if _cache["run"] != run[0]:  # recalcula só quando houve carga nova
            cur.execute(f"select {','.join(COLS)} from entradas_snapshot order by data_entrada")
            rows = cur.fetchall()
            cols = {k: [r[i].isoformat() if hasattr(r[i], "isoformat") else (float(r[i]) if r[i].__class__.__name__ == "Decimal" else r[i]) for r in rows]
                    for i, k in enumerate(COLS)}
            body = json.dumps({"atualizado_em": run[1].isoformat(), "n": len(rows), "cols": cols}, separators=(",", ":")).encode()
            _cache.update(run=run[0], body=body, etag='"%s"' % hashlib.sha1(body).hexdigest()[:16])
    if request.headers.get("if-none-match") == _cache["etag"]:
        return Response(status_code=304, headers={"ETag": _cache["etag"]})
    return Response(_cache["body"], media_type="application/json",
                    headers={"ETag": _cache["etag"], "Cache-Control": "private, max-age=60"})


_STATIC = pathlib.Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=_STATIC), name="static")


@app.get("/")
def home(user=Depends(require_user)):
    return FileResponse(_STATIC / "index.html", headers={"Cache-Control": "no-cache"})
