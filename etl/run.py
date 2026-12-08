"""ETL incremental: lê a origem (somente leitura) e atualiza entradas_snapshot só no que mudou.
Uso: python -m etl.run [--force]   (agendar via cron logo após cada carga da base_elaw_nio)"""
import pathlib, sys, traceback
import psycopg
from . import config, sources, transform as T, cep as cepmod

COLS = ["id_processo","cnj","data_entrada","data_distribuicao","data_citacao","celula","status","tipo_encerramento",
        "orgao","uf","uf_cep","cep_status","data_fato_gerador","juiz","comarca","municipio_ibge","municipio","regiao","cep","produto","objeto","sub_objeto",
        "tipo_de_acao","rito","valor_causa","valor_pago","adverso_escritorio","elegivel","risco_subsidios","risco_autor",
        "risco","causa_real","tem_extracao","ped_mask","ass_mask","tem_alegacao","alegacao_mask","sob_mask","risco_trecho","tem_dossie_fc","row_hash"]


def build_rows(base, subs, enderecos, ceps, peticoes=None, subobjetos=None, globais=None, dossies=None):
    dossies = dossies or set()
    peticoes = peticoes or {}
    globais = globais or {}
    subobjetos = subobjetos or {}
    juiz_canon = T.canon_juizes(b.get("juiz") for b in base)
    rows = []
    for b in base:
        pid, cnj = b["id_processo"], b["numero_processo"]
        s = subs.get(pid, [])
        al = T.alegacoes_subobjetos(subobjetos.get(cnj))   # None = sem extração utilizável
        autor = al[2] if al else None
        rs = T.subsidios_alegam_risco(s)
        cep = T.extrai_cep(enderecos.get(cnj))
        ibge, mun, uf_cep = ceps.get(cep, (None, None, None)) if cep else (None, None, None)
        uf = b.get("estado")
        cep_status = "sem_documento" if cnj not in enderecos else ("ok" if cep else "sem_cep")
        r = dict(
            id_processo=pid, cnj=cnj, data_entrada=b["data_aceite_recusa"], data_distribuicao=b["data_distribuicao"],
            data_citacao=b["data_citacao"], celula=b["advogado_responsavel"], status=b["status"],
            tipo_encerramento=b.get("tipo_encerramento"), orgao=b["orgao"], uf=uf, uf_cep=uf_cep, cep_status=cep_status, data_fato_gerador=b.get("data_fato_gerador"), juiz=juiz_canon.get(b.get("juiz")), comarca=b["comarca"],
            municipio_ibge=ibge, municipio=mun, regiao=T.regiao_de(uf), cep=cep, produto=b["produto"],
            objeto=b["objeto"], sub_objeto=b["sub_objeto"], tipo_de_acao=b["tipo_de_acao"], rito=b["rito"],
            valor_causa=T.parse_valor(b["valor_causa"]), valor_pago=T.parse_valor(b["valor_pago"]) if b.get("valor_pago") not in (None, "") else None, adverso_escritorio=b["advogado_adverso"],
            elegivel=T.eh_elegivel(b.get("tipo_encerramento"), b["orgao"]),
            risco_subsidios=rs, risco_autor=autor,   # autor alega = subobjeto area-de-risco (nio_subobjetos)
            risco=T.risco_codigo(rs, bool(autor)), causa_real=T.causa_atual(s),
            tem_extracao=cnj in peticoes or cnj in globais,
            ped_mask=T.mascara(peticoes.get(cnj), config.PEDIDOS_BIT) | T.mascara(globais.get(cnj), config.PEDIDOS_GLOBAL_BIT),
            ass_mask=T.mascara(peticoes.get(cnj), config.ASSUNTOS_BIT),
            tem_alegacao=al is not None, alegacao_mask=al[0] if al else 0, sob_mask=al[1] if al else 0,
            risco_trecho=T.trecho_risco(subobjetos.get(cnj)) if autor else None,
            tem_dossie_fc=cnj in dossies,
        )
        r["row_hash"] = T.row_hash(r)
        rows.append(r)
    return rows


def main(force=False):
    app = psycopg.connect(config.DATABASE_URL)
    with app.cursor() as c:   # migração idempotente: o ETL nunca depende de o web ter subido antes
        c.execute(pathlib.Path(__file__).parent.parent.joinpath("db", "schema.sql").read_text())
    app.commit()
    with app.cursor() as c:
        c.execute("insert into etl_runs (job) values ('entradas') returning id"); run_id = c.fetchone()[0]
    app.commit()
    try:
        with sources.connect() as src, src.cursor() as cur:
            optional = sources.validate_schema(cur)
            version = f"{sources.source_version(cur)}|{config.CODE_VERSION}|{','.join(sorted(optional))}"
            with app.cursor() as c:
                c.execute("select source_data_input from etl_runs where status='ok' and job='entradas' order by id desc limit 1")
                last = c.fetchone()
            if not force and last and last[0] == version:
                with app.cursor() as c:
                    c.execute("update etl_runs set status='skipped', finished_at=now(), source_data_input=%s where id=%s", (version, run_id))
                app.commit(); print("sem carga nova, nada a fazer"); return
            base = sources.fetch_base(cur, optional)
            ids = [b["id_processo"] for b in base]
            subs = sources.fetch_subsidios(cur, ids)
            cnjs = [b["numero_processo"] for b in base]
            ender = sources.fetch_enderecos(cur, cnjs)
            peticoes = sources.fetch_peticoes(cur, cnjs)
            subobj = sources.fetch_subobjetos(cur, cnjs)
            globais = sources.fetch_pedidos_globais(cur, cnjs)
            dossies = sources.fetch_dossies_fc(cur, cnjs)
        ceps = cepmod.resolve(app, {T.extrai_cep(e) for e in ender.values()})
        rows = build_rows(base, subs, ender, ceps, peticoes, subobj, globais, dossies)
        if not rows:
            raise RuntimeError("Origem devolveu 0 processos: carga abortada para não apagar o snapshot")
        with app.cursor() as c:
            c.execute("select id_processo, row_hash from entradas_snapshot")
            atual = dict(c.fetchall())
            # trava: a origem pode estar no meio de uma recarga; uma queda grande não é carga, é leitura parcial
            if not force and atual and len(rows) < 0.8 * len(atual):
                raise RuntimeError(f"Origem devolveu {len(rows)} processos contra {len(atual)} no snapshot (queda > 20%): "
                                   "provável recarga em andamento. Nada foi alterado; rode com --force se a queda for real.")
            novos = {r["id_processo"] for r in rows}
            mudou = [r for r in rows if atual.get(r["id_processo"]) != r["row_hash"]]
            apagar = [i for i in atual if i not in novos]
            ph = ",".join(["%s"] * len(COLS))
            upd = ",".join(f"{k}=excluded.{k}" for k in COLS if k != "id_processo")
            c.executemany(f"insert into entradas_snapshot ({','.join(COLS)}) values ({ph}) "
                          f"on conflict (id_processo) do update set {upd}, carga_em=now()",
                          [[r[k] for k in COLS] for r in mudou])
            if apagar:
                c.execute("delete from entradas_snapshot where id_processo = any(%s)", (apagar,))
            c.execute("""update etl_runs set status='ok', finished_at=now(), source_data_input=%s,
                         rows_total=%s, rows_changed=%s, rows_deleted=%s where id=%s""",
                      (version, len(rows), len(mudou), len(apagar), run_id))
        app.commit()
        print(f"ok: {len(rows)} processos, {len(mudou)} alterados, {len(apagar)} removidos")
    except Exception:
        app.rollback()
        with app.cursor() as c:
            c.execute("update etl_runs set status='failed', finished_at=now(), error=%s where id=%s", (traceback.format_exc()[-2000:], run_id))
        app.commit(); raise


if __name__ == "__main__":
    main(force="--force" in sys.argv)
