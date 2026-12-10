"""API de leitura: devolve o snapshot compacto (colunar, gzip, ETag) e o indicador de atualização.
Filtros rodam no navegador; o servidor só serve dados já prontos (consulta barata, cache por carga)."""
import hashlib, json, os, re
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


AN_COLS = ["operadora","ano_mes","cod_ibge","municipio","classificacao","acessos_total","telefonia_fixa","internet_fixa",
           "internet_cobre","internet_fibra","internet_outros"]
AN_DESDE = "2019-01"          # histórico servido ao painel; a tabela guarda desde 2007 (ver docs/anatel.md)
AN_CASOS_COLS = ["cod_ibge","ano_mes","n","n_elegivel","valor_pago","valor_causa"]


def _montar_anatel(cur):
    """Acessos da Anatel (mensal) + processos da Nio por município do CEP e mês de entrada (horário). Acesso é estoque:
    o painel compara a ÚLTIMA foto de acessos com processos de uma janela, nunca soma meses de acessos."""
    acessos, n = _colunar(cur, f"select {','.join(AN_COLS)} from anatel_acessos where ano_mes >= %s order by ano_mes, operadora, cod_ibge",
                          AN_COLS, (AN_DESDE,))
    casos, nc = _colunar(cur, """select coalesce(municipio_ibge::text,'') as cod_ibge, to_char(data_entrada,'YYYY-MM') as ano_mes, count(*),
                  count(*) filter (where elegivel), sum(valor_pago), sum(valor_causa)
                  from entradas_snapshot where data_entrada is not null group by 1, 2 order by 2, 1""", AN_CASOS_COLS)
    cur.execute("""select count(*), count(*) filter (where municipio_ibge is not null), count(*) filter (where cep_status='ok'),
                   count(*) filter (where cep_status='sem_cep'), count(*) filter (where cep_status='sem_documento'),
                   count(*) filter (where valor_pago is not null)
                   from entradas_snapshot""")
    t = cur.fetchone()
    cur.execute("select ultimo_mes, carga_em, bl_last_modified, tf_last_modified, cnpjs_fora_do_mapa from anatel_cargas order by id desc limit 1")
    cg = cur.fetchone()
    return {"n": n, "acessos": acessos, "n_casos": nc, "casos": casos,
            "cobertura": {"total": t[0], "com_municipio": t[1], "cep_ok": t[2], "sem_cep": t[3], "sem_comprovante": t[4], "com_valor_pago": t[5]},
            "anatel": {"ultimo_mes": cg[0], "carga_em": cg[1].isoformat(), "bl_publicado": cg[2], "tf_publicado": cg[3], "cnpjs_fora_do_mapa": cg[4]} if cg else None}


@app.get("/api/anatel")
def anatel(request: Request, user=Depends(require_user)):
    # dois relógios: a Anatel muda 1x/mês, os processos a cada hora; o cache vale enquanto os DOIS runs forem os mesmos
    with pool.connection() as c, c.cursor() as cur:
        ra, re_ = _last_run(cur, "anatel"), _last_run(cur, "entradas")
        if not ra or not re_:
            raise HTTPException(503, "sem carga ainda")
        chave = (ra[0], re_[0])
        if _cache2.get("anatel", (None,))[0] != chave:
            corpo = _montar_anatel(cur)
            corpo["atualizado_em"] = max(ra[1], re_[1]).isoformat()
            body = json.dumps(corpo, separators=(",", ":")).encode()
            _cache2["anatel"] = (chave, body, '"%s"' % hashlib.sha1(body).hexdigest()[:16])
    _, body, etag = _cache2["anatel"]
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return Response(body, media_type="application/json", headers={"ETag": etag, "Cache-Control": "private, max-age=60"})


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


# ---------------- Advogados ofensores ----------------
def _estagio(o, tem_dossie, possivel):
    """Mesmas etapas do task-manager (offending-lawyer/workflow.ts): documentado > aguardando Nio > aguardando análise > possível."""
    if o:
        if o["retirado_em"]:
            return "retirado"
        if o.get("documentado") or o["aceito_em"] or o["direto_em"]:
            return "documentado"
        if tem_dossie:
            return "aguardando_nio"
        return "aguardando_analise"
    return "possivel" if possivel else "sem_indicio"


def _montar_ofensores(cur, sfx=""):
    """sfx: '' = escopo e-law (padrão); '_todos' = JAPI inteira (só a Enter pede)."""
    import psycopg
    try:
        cur.execute(f"""select lawyer_key, nome, oabs, oab_principal, uf, casos_total, casos_ativos, enter_casos_90d, enter_clientes,
                       kpis, irregularidades, motivos, possivel, tendencia, casos_fora_elaw, recente from ofensores_advogados{sfx}""")
    except psycopg.errors.UndefinedColumn:  # entre o deploy e a primeira rodada da ETL que cria a coluna
        cur.connection.rollback()
        cur.execute("""select lawyer_key, nome, oabs, oab_principal, uf, casos_total, casos_ativos, enter_casos_90d, enter_clientes,
                       kpis, irregularidades, motivos, possivel, tendencia, 0, false from ofensores_advogados""")
    cand = {r[0]: dict(lawyer_key=r[0], nome=r[1], oabs=r[2], oab=r[3], uf=r[4], casos_total=r[5], casos_ativos=r[6],
                       enter_casos_90d=r[7], enter_clientes=r[8], kpis=r[9], irregularidades=r[10], motivos=r[11], possivel=r[12], tendencia=r[13], fora_elaw=r[14], recente=r[15])
            for r in cur.fetchall()}
    cur.execute("""select lawyer_key, nome, oabs, indicado_em, enviado_em, aceito_em, aceito_cnj, direto_em, retirado_em, observacao, documentado
                   from ofensores_oficializados""")
    ofi = {r[0]: dict(lawyer_key=r[0], nome=r[1], oabs=r[2], indicado_em=_val(r[3]), enviado_em=_val(r[4]), aceito_em=_val(r[5]),
                      aceito_cnj=r[6], direto_em=_val(r[7]), retirado_em=_val(r[8]), observacao=r[9], documentado=r[10]) for r in cur.fetchall()}
    cur.execute("""select id, lawyer_key, versao, nota, teses, arquivo_nome, arquivo_tamanho, criado_em, criado_por
                   from ofensores_dossies order by lawyer_key, versao desc""")
    dossies = [dict(id=r[0], lawyer_key=r[1], versao=r[2], nota=r[3], teses=r[4], arquivo=r[5], tamanho=r[6],
                    criado_em=_val(r[7]), criado_por=r[8]) for r in cur.fetchall()]
    com_dossie = {d["lawyer_key"] for d in dossies}
    advs = []
    for k in set(cand) | set(ofi):
        c = cand.get(k, {})
        o = ofi.get(k)
        estagio = _estagio({**o, "retirado_em": o["retirado_em"]} if o else None, k in com_dossie, c.get("possivel", False))
        advs.append({**c, "lawyer_key": k, "nome": (o or {}).get("nome") or c.get("nome"), "oabs": (o or {}).get("oabs") or c.get("oabs") or [],
                     "estagio": estagio, "oficializacao": o})
    advs.sort(key=lambda a: (-(a.get("kpis") or {}).get("processes", {}).get("last90d", 0), a["nome"] or ""))
    cur.execute(f"select mes, documentado, possivel, demais, total, advogados_documentados, advogados from ofensores_serie_mensal{sfx} order by mes")
    serie = [dict(mes=r[0], documentado=r[1], possivel=r[2], demais=r[3], total=r[4], advogados_documentados=r[5], advogados=r[6]) for r in cur.fetchall()]
    contagem = {}
    for a in advs:
        contagem[a["estagio"]] = contagem.get(a["estagio"], 0) + 1
    cur.execute(f"select cnj, lawyer_keys, resultado, decidido_em, valor, trecho from ofensores_casos_desfecho{sfx} order by decidido_em desc nulls last, cnj")
    desfechos = [dict(cnj=r[0], keys=r[1], r=r[2], d=_val(r[3]), v=float(r[4]) if r[4] is not None else None, t=r[5]) for r in cur.fetchall()]
    cur.execute(f"select dados, tendencia_nio, rede from ofensores_concentracao{sfx} where id=1")
    cr = cur.fetchone()
    conc = (cr[0] if cr else None) or None
    if conc:
        est = {a["lawyer_key"]: a["estagio"] for a in advs}
        for row in conc.get("rows", []):
            row["documentado"] = est.get(row["lawyer_key"]) in ("aguardando_nio", "documentado")
    rede = (cr[2] if cr else None) or None
    if rede:
        est = {a["lawyer_key"]: a["estagio"] for a in advs}
        for n in rede["nodes"]:
            n["estagio"] = est.get(n["key"], "sem_indicio")
        # oficializado sempre aparece na teia, mesmo fora dos maiores volumes que a cópia desenhou
        presentes = {n["key"] for n in rede["nodes"]}
        for a in advs:
            if a["estagio"] in ("documentado", "aguardando_nio") and a["lawyer_key"] not in presentes:
                o0 = (a.get("oabs") or [{}])[0]
                rede["nodes"].append(dict(key=a["lawyer_key"], name=a.get("nome"), oab=o0.get("number"), uf=o0.get("uf"),
                                          cases90d=int(((a.get("kpis") or {}).get("processes") or {}).get("last90d") or 0),
                                          estagio=a["estagio"]))
                rede["hidden"] = max(0, (rede.get("hidden") or 0) - 1)
    return {"advogados": advs, "serie": serie, "dossies": dossies, "contagem": contagem,
            "concentracao": conc, "tendencia_nio": cr[1] if cr else None, "rede": rede, "desfechos": desfechos,
            "ativos_com_ofensor": sum(a.get("casos_ativos") or 0 for a in advs if a["estagio"] == "documentado")}


@app.get("/api/ofensores")
def ofensores(request: Request, escopo: str = "", user=Depends(require_user)):
    sfx = _sfx(user, escopo)
    with pool.connection() as c, c.cursor() as cur:
        run = _last_run(cur, "ofensores")
        corpo = _montar_ofensores(cur, sfx)
    corpo["escopo"] = "todos" if sfx else "elaw"
    corpo["atualizado_em"] = run[1].isoformat() if run else None
    corpo["pode_subir"] = _eh_enter(user)
    corpo["voce"] = user  # o próprio e-mail de quem pede, para conferir a liberação
    return Response(json.dumps(corpo, separators=(",", ":")).encode(), media_type="application/json",
                    headers={"Cache-Control": "private, no-cache"})


def _sfx(user, escopo):
    """Escopo padrão = só casos que estão no e-law. 'todos' (JAPI inteira) só vale para a Enter; qualquer outro pedido volta ao padrão."""
    return "_todos" if escopo == "todos" and _eh_enter(user) else ""


def _casos_do_advogado(key, sfx=""):
    import psycopg
    with pool.connection() as c, c.cursor() as cur:
        try:
            cur.execute(f"""select cnj, distribuido_em, uf, irregularidades, elaw_advogado, divergencia from ofensores_casos_advogado{sfx} where lawyer_key=%s""", (key,))
            rows = [dict(cnj=r[0], d=_val(r[1]), uf=r[2], irr=r[3] or [], ea=r[4], dv=r[5]) for r in cur.fetchall()]
        except psycopg.errors.UndefinedColumn:  # entre o deploy e a primeira rodada da ETL que cria as colunas
            c.rollback()
            cur.execute(f"""select cnj, distribuido_em, uf, irregularidades from ofensores_casos_advogado{sfx} where lawyer_key=%s""", (key,))
            rows = [dict(cnj=r[0], d=_val(r[1]), uf=r[2], irr=r[3] or [], ea=None, dv=None) for r in cur.fetchall()]
    # prioriza quem tem irregularidade (mais regras primeiro) e, dentro do grupo, o mais recente
    com = sorted([x for x in rows if x["irr"]], key=lambda x: (-len(x["irr"]), _neg(x["d"])))
    sem = sorted([x for x in rows if not x["irr"]], key=lambda x: _neg(x["d"]))
    return com + sem


_DIV = {"sem_no_elaw": "e-law sem advogado (JAPI tem): ajustar cadastro no e-law",
        "nome_diferente": "Advogado do e-law difere da JAPI: ajustar cadastro no e-law",
        "oab_diferente": "Nome parecido, mas a OAB do e-law difere da JAPI: conferir cadastro no e-law"}


def _neg(d):
    return tuple(-ord(ch) for ch in (d or ""))


@app.get("/api/ofensores/teia")
def ofensores_teia(user=Depends(require_user)):
    """Teia 2 (Mercado telecom): grafo pronto, montado pela ETL (etl/teia.py). Vazio até a primeira carga."""
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("select grafo, gerado_em from teia_grafo where id = 1")
        r = cur.fetchone()
    corpo = dict(r[0], gerado_em=r[1].isoformat()) if r else dict(vazio=True)
    return Response(json.dumps(corpo, separators=(",", ":")).encode(), media_type="application/json",
                    headers={"Cache-Control": "private, no-cache"})


@app.get("/api/ofensores/casos")
def ofensores_casos(key: str, escopo: str = "", user=Depends(require_user)):
    return Response(json.dumps(_casos_do_advogado(key, _sfx(user, escopo)), separators=(",", ":")).encode(), media_type="application/json",
                    headers={"Cache-Control": "private, no-cache"})


@app.get("/api/ofensores/casos.csv")
def ofensores_casos_csv(key: str, escopo: str = "", user=Depends(require_user)):
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["CNJ", "Distribuído em", "UF", "Irregularidades", "Divergência e-law × JAPI", "Advogado no e-law", "Link na plataforma"])
    for x in _casos_do_advogado(key, _sfx(user, escopo)):
        w.writerow([x["cnj"], x["d"] or "", x["uf"] or "", " | ".join(x["irr"]),
                    _DIV.get(x.get("dv"), ""), x.get("ea") or "",
                    f"https://www.app.getenter.ai/cases/{x['cnj']}?customer=nio&tab=irregularity-audit"])
    nome = re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")[:40] or "advogado"
    return Response(("\ufeff" + buf.getvalue()).encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="casos-{nome}.csv"'})


def _eh_enter(user):
    """Quem pode subir/remover dossiês: e-mails dos domínios em ENTER_EMAIL_DOMAINS (vírgula). Sem a variável, vale getenter.ai (o ambiente do Enter Apps não repassa as variáveis do Railway)."""
    if user == "dev":
        return True
    doms = [d.strip().lower().lstrip("@") for d in (os.environ.get("ENTER_EMAIL_DOMAINS") or "getenter.ai").split(",") if d.strip()]
    return any(user.endswith("@" + d) for d in doms)


def _exigir_enter(user):
    if not _eh_enter(user):
        raise HTTPException(403, "só usuários da Enter podem alterar dossiês")


MAX_PDF = 80 * 1024 * 1024


@app.put("/api/ofensores/dossies")
async def subir_dossie(request: Request, oab: str, uf: str = "", arquivo: str = "dossie.pdf", tipo: str = "nova", nota: str = "",
                       nome: str = "", user=Depends(require_user)):
    """Corpo = bytes do PDF. Para um advogado ainda fora da lista, informe nome (ele entra como documentado)."""
    _exigir_enter(user)
    num = re.sub(r"\D", "", oab).lstrip("0")
    uf = re.sub(r"[^A-Za-z]", "", uf).upper()[:2]
    if not num:
        raise HTTPException(400, "OAB inválida")
    data = await request.body()
    if not data[:5] == b"%PDF-":
        raise HTTPException(400, "o arquivo precisa ser um PDF")
    if len(data) > MAX_PDF:
        raise HTTPException(413, "arquivo acima de 80 MB")
    chave = f"oab:{num}-{uf}" if uf else f"oab:{num}"
    rotulo = "Versão nova" if tipo == "nova" else "Versão antiga"
    nota_final = (rotulo + (" · " + nota.strip() if nota.strip() else ""))[:300]
    nome_arq = re.sub(r"[^A-Za-z0-9._ -]", "_", os.path.basename(arquivo))[:150] or "dossie.pdf"
    if not nome_arq.lower().endswith(".pdf"):
        nome_arq += ".pdf"
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("select 1 from ofensores_oficializados where lawyer_key=%s", (chave,))
        if cur.fetchone():
            cur.execute("update ofensores_oficializados set documentado=true where lawyer_key=%s", (chave,))
        else:
            # dossiê disponível = oficializado: o advogado (candidato da carteira ou novo) passa a documentado
            cur.execute("select nome, oabs from ofensores_advogados where lawyer_key=%s", (chave,))
            cand = cur.fetchone()
            nome_adv = (nome.strip() or (cand[0] if cand else "")).strip()
            if not nome_adv:
                raise HTTPException(400, "advogado fora da carteira: informe o nome")
            oabs = cand[1] if cand and cand[1] else [{"number": oab.strip(), "uf": uf or None}]
            cur.execute("insert into ofensores_oficializados (lawyer_key,nome,oabs,documentado) values (%s,%s,%s,true)",
                        (chave, nome_adv[:200], json.dumps(oabs)))
        cur.execute("select coalesce(max(versao),0)+1 from ofensores_dossies where lawyer_key=%s", (chave,))
        versao = cur.fetchone()[0]
        cur.execute("""insert into ofensores_dossies (lawyer_key,versao,nota,arquivo_nome,arquivo_tamanho,arquivo,criado_por)
                       values (%s,%s,%s,%s,%s,%s,%s) returning id""", (chave, versao, nota_final, nome_arq, len(data), data, user))
        novo = cur.fetchone()[0]
    return {"id": novo, "versao": versao, "lawyer_key": chave}


@app.delete("/api/ofensores/dossies/{dossie_id}")
def remover_dossie(dossie_id: int, user=Depends(require_user)):
    _exigir_enter(user)
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("delete from ofensores_dossies where id=%s", (dossie_id,))
        if not cur.rowcount:
            raise HTTPException(404, "dossiê não encontrado")
    return {"ok": True}


@app.get("/api/ofensores/dossies/{dossie_id}")
def baixar_dossie(dossie_id: int, inline: int = 0, user=Depends(require_user)):
    """inline=1 devolve o PDF para ser exibido embutido na página; sem ele, baixa o arquivo."""
    with pool.connection() as c, c.cursor() as cur:
        cur.execute("select arquivo_nome, arquivo from ofensores_dossies where id=%s", (dossie_id,))
        r = cur.fetchone()
    if not r:
        raise HTTPException(404, "dossiê não encontrado")
    nome = r[0].replace('"', "")
    eh_pdf = nome.lower().endswith(".pdf")
    if inline and eh_pdf:
        return Response(bytes(r[1]), media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="{nome}"', "Cache-Control": "private, no-cache"})
    return Response(bytes(r[1]), media_type="application/pdf" if eh_pdf else "application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})
