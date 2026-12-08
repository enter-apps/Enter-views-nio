"""ETL de Acordos: lê a exportação versionada da Central de Acordos (schema ai_deployment) e grava, sem PII,
acordos_casos_snapshot e acordos_eventos_snapshot. Uso: python -m etl.acordos [--force]
A origem (cron-exportacao-snapshots) renova a cada 15 min; aqui só processamos se a captura mudou."""
import sys
from . import config, common, sources
from .acordos_rules import caso_row, evento_row, enriquece_caso

CASOS_COLS = ["acordo_id","cnj","cnj_digitos","escritorio","fase","fase_ordem","rito","uf","assunto","origem","entrada_em",
              "atualizado_em","encerrado_em","desfecho","motivo_recusa","tentativas","proposta_1","proposta_ultima",
              "contra_ultima","valor_final","alcada_efetiva","alcada_aprovada","audiencia_em","arquivado","excluido",
              "submetido_em","apto_em","tem_proposta","sem_acao_registrada","row_hash"]
EV_COLS = ["evento_id","acordo_id","ts","evento","de_fase","para_fase","tipo","valor","resultado","desfecho","motivo","tentativa_n"]


def main(force=False):
    app = common.app_conn()
    run_id = common.start(app, "acordos")
    try:
        with sources.connect() as src, src.cursor() as cur:
            version = sources.acordos_version(cur)
            if not force and common.last_version(app, "acordos") == version:
                common.skip(app, run_id, version); print("acordos: sem captura nova"); return
            casos_raw = sources.fetch_acordos_casos(cur)
            eventos_raw = sources.fetch_acordos_eventos(cur)
        if not casos_raw:
            raise RuntimeError("Central devolveu 0 casos: carga abortada para não apagar o snapshot")
        eventos = [evento_row(e) for e in eventos_raw]
        por_caso = {}
        for e in eventos:
            por_caso.setdefault(e["acordo_id"], []).append(e)
        casos = []
        for raw in casos_raw:
            c = caso_row(raw)
            c.update(enriquece_caso(por_caso.get(c["acordo_id"], []), c))
            c["row_hash"] = common.row_hash(c)
            casos.append(c)
        with app.cursor() as c:
            m1, d1 = common.upsert(c, "acordos_casos_snapshot", "acordo_id", CASOS_COLS, casos)
            # eventos são imutáveis: insere os novos e não reescreve os antigos
            c.execute("select evento_id from acordos_eventos_snapshot")
            have = {r[0] for r in c.fetchall()}
            novos = [e for e in eventos if e["evento_id"] not in have]
            ph = ",".join(["%s"] * len(EV_COLS))
            c.executemany(f"insert into acordos_eventos_snapshot ({','.join(EV_COLS)}) values ({ph}) on conflict do nothing",
                          [[e[k] for k in EV_COLS] for e in novos])
        common.ok(app, run_id, version, len(casos) + len(eventos), m1 + len(novos), d1)
        print(f"acordos ok: {len(casos)} casos ({m1} alterados), {len(novos)} eventos novos")
    except Exception:
        common.fail(app, run_id); raise


if __name__ == "__main__":
    main(force="--force" in sys.argv)
