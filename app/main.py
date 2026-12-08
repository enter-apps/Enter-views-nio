"""API de leitura: devolve o snapshot compacto (colunar, gzip, ETag) e o indicador de atualização.
Filtros rodam no navegador; o servidor só serve dados já prontos (consulta barata, cache por carga)."""
import hashlib, json, os
import psycopg
from psycopg_pool import ConnectionPool
from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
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


def _last_run(cur, job="entradas"):
    cur.execute("select id, finished_at, source_data_input, rows_total from etl_runs where status='ok' and job=%s order by id desc limit 1", (job,))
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


@app.post("/api/entradas/trechos-risco")
def trechos_risco(body: dict = Body(...), user=Depends(require_user)):
    """Trecho da petição inicial sobre área de risco para alguns CNJs da seleção (o texto não vai no snapshot completo:
    pesaria vários MB). Devolve, dos CNJs pedidos (no máximo 200), os que têm trecho (subobjeto area-de-risco) ou o dossiê
    de Fogo Cruzado; `limite` (padrão 5, máximo 200) corta a lista. `dossie` = o caso tem o documento do dossiê."""
    cnjs = [str(x) for x in (body.get("cnjs") or [])][:200]
    if not cnjs:
        return {"itens": []}
    try:
        limite = max(1, min(200, int(body.get("limite", 5))))
    except (TypeError, ValueError):
        limite = 5
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("""select cnj, risco_trecho, tem_dossie_fc from entradas_snapshot
                       where cnj = any(%s) and (risco_trecho is not null or tem_dossie_fc)
                       order by data_entrada desc limit %s""", (cnjs, limite))
        return {"itens": [{"cnj": a, "trecho": b, "dossie": bool(d)} for a, b, d in cur.fetchall()]}


_STATIC = pathlib.Path(__file__).parent / "static"
class _StaticSemCache(StaticFiles):
    """Arquivos do front sempre revalidam (ETag): quem já abriu o app não fica com JS antigo misturado ao index novo."""
    async def get_response(self, path, scope):
        resp = await super().get_response(path, scope)
        resp.headers["Cache-Control"] = "no-cache"
        return resp


app.mount("/static", _StaticSemCache(directory=_STATIC), name="static")


@app.get("/")
def home(user=Depends(require_user)):
    return FileResponse(_STATIC / "index.html", headers={"Cache-Control": "no-cache"})


# ---------------- Subsídios e Acordos ----------------
import csv, io
from datetime import datetime
from zoneinfo import ZoneInfo
from etl.dates import dias_uteis, FERIADOS

_cache2 = {}


def _val(v):
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return float(v) if v.__class__.__name__ == "Decimal" else v


def _colunar(cur, sql, cols, params=None):
    cur.execute(sql, params)
    rows = cur.fetchall()
    return {k: [_val(r[i]) for r in rows] for i, k in enumerate(cols)}, len(rows)


def _servir(request, job, chave, montar):
    """Mesmo padrão de /api/entradas: monta o corpo só quando houve carga nova do job; ETag + 304."""
    with pool.connection() as c, c.cursor() as cur:
        run = _last_run(cur, job)
        if not run:
            raise HTTPException(503, "sem carga ainda")
        if _cache2.get(chave, (None,))[0] != run[0]:
            corpo = montar(cur)
            corpo["atualizado_em"] = run[1].isoformat()
            body = json.dumps(corpo, separators=(",", ":")).encode()
            _cache2[chave] = (run[0], body, '"%s"' % hashlib.sha1(body).hexdigest()[:16])
    _, body, etag = _cache2[chave]
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return Response(body, media_type="application/json", headers={"ETag": etag, "Cache-Control": "private, max-age=60"})


SUB_CASOS_COLS = ["id_processo","cnj","categoria","n_principal","n_complementar","pendente","pendente_tipo","pendente_desde",
                  "operador","principal_cadastro_em","principal_disponibilizado_em","dias_principal_du",
                  "dias_escritorio_du","dias_operador_du","principal_status","compl_status","n_compl_validos","compl_primeira_em","compl_disponibilizado_em",
                  "conclusao","causa_real","escritorio","sp_disp","sp_pend","sp_ind","sp_canc","sc_disp","sc_pend","sc_ind","sc_canc","elegivel","celula","uf","objeto","sub_objeto","data_entrada","valor_pago"]
TAREFA_COLS = ["task_id","cnj","id_processo","tipo","status","prazo"]


def _montar_subsidios(cur):
    # casos já unidos ao snapshot de Entradas (elegibilidade, célula, UF, objeto): o filtro roda no navegador
    casos, n = _colunar(cur, """select s.id_processo, s.cnj, s.categoria, s.n_principal, s.n_complementar, s.pendente, s.pendente_tipo,
                  s.pendente_desde, s.operador, s.principal_cadastro_em, s.principal_disponibilizado_em, s.dias_principal_du,
                  s.dias_escritorio_du, s.dias_operador_du, s.principal_status, s.compl_status, s.n_compl_validos, s.compl_primeira_em, s.compl_disponibilizado_em,
                  s.conclusao, s.causa_real, s.escritorio, s.sp_disp, s.sp_pend, s.sp_ind, s.sp_canc, s.sc_disp, s.sc_pend, s.sc_ind, s.sc_canc, coalesce(e.elegivel, false), e.celula, e.uf, e.objeto, e.sub_objeto, e.data_entrada, e.valor_pago
                  from subsidios_casos_snapshot s left join entradas_snapshot e using (id_processo) order by s.id_processo""", SUB_CASOS_COLS)
    tarefas, nt = _colunar(cur, "select task_id, cnj, id_processo, tipo, status, prazo from tarefas_snapshot order by prazo", TAREFA_COLS)
    return {"n": n, "casos": casos, "n_tarefas": nt, "tarefas": tarefas, "feriados": sorted(d.isoformat() for d in FERIADOS)}


@app.get("/api/subsidios")
def subsidios(request: Request, user=Depends(require_user)):
    return _servir(request, "subsidios", "subsidios", _montar_subsidios)


AC_COLS = ["acordo_id","cnj","escritorio","fase","fase_ordem","rito","uf","assunto","origem","entrada_em","encerrado_em",
           "desfecho","motivo_recusa","tentativas","proposta_1","proposta_ultima","contra_ultima","valor_final","alcada_efetiva",
           "alcada_aprovada","audiencia_em","arquivado","submetido_em","apto_em","tem_proposta","sem_acao_registrada","elegivel","sub_objeto","valor_pago","subsidio_disp_em"]
EV_COLS_API = ["acordo_id","ts","evento","de_fase","para_fase","tipo","valor","resultado","motivo","tentativa_n"]


def _montar_acordos(cur):
    casos, n = _colunar(cur, """select a.acordo_id, a.cnj, a.escritorio, a.fase, a.fase_ordem, a.rito, coalesce(a.uf, e.uf), a.assunto, a.origem,
                  a.entrada_em, a.encerrado_em, a.desfecho, a.motivo_recusa, a.tentativas, a.proposta_1, a.proposta_ultima,
                  a.contra_ultima, a.valor_final, a.alcada_efetiva, a.alcada_aprovada, a.audiencia_em, a.arquivado, a.submetido_em, a.apto_em, a.tem_proposta, a.sem_acao_registrada,
                  e.elegivel, e.sub_objeto, e.valor_pago, sd.principal_disponibilizado_em
                  from acordos_casos_snapshot a left join lateral (select * from entradas_snapshot x where regexp_replace(x.cnj,'\\D','','g') = a.cnj_digitos limit 1) e on true
                  left join lateral (select principal_disponibilizado_em from subsidios_casos_snapshot z where regexp_replace(z.cnj,'\\D','','g') = a.cnj_digitos limit 1) sd on true
                  where not a.excluido order by a.entrada_em""", AC_COLS)
    eventos, ne = _colunar(cur, """select v.acordo_id, v.ts, v.evento, v.de_fase, v.para_fase, v.tipo, v.valor, v.resultado, v.motivo, v.tentativa_n
                  from acordos_eventos_snapshot v join acordos_casos_snapshot a using (acordo_id) where not a.excluido
                  and v.evento in ('criado','update','reaberto','aprovacao_solicitada','task_concluida') order by v.acordo_id, v.ts""", EV_COLS_API)
    return {"n": n, "casos": casos, "n_eventos": ne, "eventos": eventos}


@app.get("/api/acordos")
def acordos(request: Request, user=Depends(require_user)):
    return _servir(request, "acordos", "acordos", _montar_acordos)


@app.get("/api/subsidios/export.csv")
def export_subsidios(horizonte_du: int = 5, user=Depends(require_user)):
    """Exportação a nível de CNJ: tarefas com prazo até N dias úteis, com situação do subsídio e operador. Só elegíveis."""
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("""select t.cnj, t.tipo, t.status, t.prazo, s.categoria, s.pendente, s.pendente_tipo, s.pendente_desde, s.operador,
                       e.celula, e.uf, e.objeto, e.sub_objeto
                       from tarefas_snapshot t join subsidios_casos_snapshot s using (id_processo)
                       join entradas_snapshot e using (id_processo) where e.elegivel order by t.prazo, t.cnj""")
        rows = cur.fetchall()
    out = io.StringIO(); w = csv.writer(out, delimiter=";")
    w.writerow(["CNJ", "Tarefa", "Status da tarefa", "Prazo", "Dias úteis até o prazo", "Situação do subsídio", "Subsídio pendente",
                "Tipo pendente", "Pendente desde", "Operador", "Célula", "UF", "Objeto", "Subobjeto"])
    for r in rows:
        du = dias_uteis(hoje, r[3])
        if du is None or du > horizonte_du:
            continue
        w.writerow([r[0], r[1], r[2], r[3].isoformat(), du, r[4], "sim" if r[5] else "não", r[6] or "",
                    r[7].date().isoformat() if r[7] else "", r[8] or "", r[9], r[10], r[11], r[12]])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=subsidios_prioridades.csv"})
