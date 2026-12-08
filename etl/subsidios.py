"""ETL de Subsídios: subsidios_snapshot, subsidios_casos_snapshot (SLA/jornada) e tarefas_snapshot (prazos).
Uso: python -m etl.subsidios [--force]   (cron logo após a carga da nio_subsidios / base_elaw_nio)"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from . import config, common, sources
from .subsidios_rules import linha_subsidio, resumo_caso, so_digitos, TIPO_TAREFA, STATUS_TAREFA_ABERTA

SUBS_COLS = ["id_subsidio","id_processo","cnj","tipo","status","disponibilizado","cadastro_em","nova_solicitacao_em",
             "disponibilizado_em","encerrado_em","operador","celula","causa_real","objeto","subobjeto","status_norm","conclusao","escritorio","row_hash"]
CASOS_COLS = ["id_processo","cnj","categoria","n_principal","n_complementar","pendente","pendente_tipo","pendente_desde",
              "operador","principal_cadastro_em","principal_disponibilizado_em","dias_principal_du",
              "dias_escritorio_du","dias_operador_du","principal_status","compl_status","n_compl_validos","compl_primeira_em","compl_disponibilizado_em",
              "conclusao","causa_real","escritorio","sp_disp","sp_pend","sp_ind","sp_canc","sc_disp","sc_pend","sc_ind","sc_canc","row_hash"]
TAREFAS_COLS = ["task_id","cnj","cnj_digitos","id_processo","tipo","status","prazo","row_hash"]
TZ = ZoneInfo("America/Sao_Paulo")


def build(base, subs_raw, tarefas_raw):
    """base: [(id_processo, cnj)]; subs_raw: linhas de nio_subsidios; tarefas_raw: [(task_id, cnj, slug, status, deadline)]"""
    cnj_de = dict(base)
    por_proc = {}
    for r in subs_raw:
        s = linha_subsidio(r)
        s["cnj"] = cnj_de.get(s["id_processo"])
        por_proc.setdefault(s["id_processo"], []).append(s)
    subs_rows, casos_rows = [], []
    for pid, cnj in base:
        ss = por_proc.get(pid, [])
        for s in ss:
            subs_rows.append({**s, "row_hash": common.row_hash(s)})
        c = {"id_processo": pid, "cnj": cnj, **resumo_caso(ss)}
        c["dias_escritorio_du"] = list(c["dias_escritorio_du"]); c["dias_operador_du"] = list(c["dias_operador_du"])
        casos_rows.append({**c, "row_hash": common.row_hash(c)})
    id_de = {so_digitos(c): p for p, c in base}
    tarefas_rows = []
    for tid, cnj, slug, status, deadline in tarefas_raw:
        if slug not in TIPO_TAREFA or status not in STATUS_TAREFA_ABERTA or deadline is None:
            continue
        dig = so_digitos(cnj)
        if dig not in id_de:      # só processos da carteira (3 células)
            continue
        t = dict(task_id=str(tid), cnj=cnj, cnj_digitos=dig, id_processo=id_de[dig], tipo=TIPO_TAREFA[slug],
                 status=status, prazo=deadline.astimezone(TZ).date())
        tarefas_rows.append({**t, "row_hash": common.row_hash(t)})
    return subs_rows, casos_rows, tarefas_rows


def _json(rows):
    import json
    for r in rows:
        for k in ("dias_escritorio_du", "dias_operador_du"):
            if k in r and not isinstance(r[k], str):
                r[k] = json.dumps(r[k])
    return rows


def main(force=False):
    app = common.app_conn()
    run_id = common.start(app, "subsidios")
    try:
        with sources.connect() as src, src.cursor() as cur:
            version = sources.subsidios_version(cur)
            if not force and common.last_version(app, "subsidios") == version:
                common.skip(app, run_id, version); print("subsídios: sem carga nova"); return
            base = sources.fetch_base_ids(cur)
            subs_raw = sources.fetch_subsidios_full(cur, [p for p, _ in base])
            tarefas_raw = sources.fetch_tarefas_abertas(cur)
        if not base:
            raise RuntimeError("Origem devolveu 0 processos: carga abortada")
        subs, casos, tarefas = build(base, subs_raw, tarefas_raw)
        _json(casos)
        with app.cursor() as c:
            m1, d1 = common.upsert(c, "subsidios_snapshot", "id_subsidio", SUBS_COLS, subs)
            m2, d2 = common.upsert(c, "subsidios_casos_snapshot", "id_processo", CASOS_COLS, casos)
            m3, d3 = common.upsert(c, "tarefas_snapshot", "task_id", TAREFAS_COLS, tarefas)
        common.ok(app, run_id, version, len(subs) + len(casos) + len(tarefas), m1 + m2 + m3, d1 + d2 + d3)
        print(f"subsídios ok: {len(subs)} subsídios, {len(casos)} casos, {len(tarefas)} tarefas ({m1+m2+m3} alterados, {d1+d2+d3} removidos)")
    except Exception:
        common.fail(app, run_id); raise


if __name__ == "__main__":
    main(force="--force" in sys.argv)
