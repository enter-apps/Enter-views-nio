from datetime import date, datetime, timezone
from etl import dates, subsidios, acordos_rules as A
from etl.subsidios_rules import categoria, resumo_caso, linha_subsidio, so_digitos


def sub(tipo, cad, disp=None, nova=None, ok=None, op="Ana"):
    return linha_subsidio(dict(id_subsidio=1, id_processo=1, tipo_subsidio=tipo, status_subsidio="x",
                               subsidio_disponibilizado="Sim" if (ok if ok is not None else disp) else "Não",
                               data_de_cadastro=cad, data_nova_solicitacao=nova, data_de_disponibilizacao_do_subsidio=disp,
                               data_encerramento=None, responsavel_djur=op, celula="c", causa_real=None, objeto="o", subobjeto="s"))


def test_dias_uteis_e_feriados():
    assert dates.dias_uteis(date(2026, 12, 4), date(2026, 12, 7)) == 1         # sex -> seg
    assert dates.dias_uteis(date(2026, 12, 23), date(2026, 12, 28)) == 2       # 24, 28 (25 é feriado)
    assert dates.dias_uteis(date(2026, 12, 7), date(2026, 12, 4)) == -1
    assert dates.parse_ts("07/12/2026 10:00:00") == datetime(2026, 12, 7, 10) == dates.parse_ts("2026-12-07 10:00:00")
    assert dates.parse_ts("") is None and dates.parse_ts("lixo") is None


def test_categoria():
    assert [categoria(a, b) for a, b in [(0, 0), (1, 0), (1, 1), (1, 3)]] == ["sem_registro", "so_principal", "1_complementar", "2mais_complementares"]


def test_resumo_so_principal_pendente():
    r = resumo_caso([sub("Principal", "2026-12-01 10:00:00")])
    assert r["categoria"] == "so_principal" and r["pendente"] and r["pendente_tipo"] == "Principal"
    assert r["dias_principal_du"] is None


def test_resumo_complementar_separa_escritorio_e_operador():
    ss = [sub("Principal", "2026-11-02 09:00:00", disp="2026-11-09 09:00:00"),            # 5 du até disponibilizar
          sub("Complementar", "2026-11-16 09:00:00", nova="2026-11-16 09:00:00", disp="2026-11-18 09:00:00")]
    r = resumo_caso(ss)
    assert r["categoria"] == "1_complementar" and not r["pendente"]
    assert r["dias_principal_du"] == 5
    assert r["dias_escritorio_du"] == [5]       # 09/11 -> 16/11
    assert r["dias_operador_du"] == [2]         # 16/11 -> 18/11


def test_build_tarefas_so_carteira_e_data_local():
    base = [(1, "0001234-56.2026.8.16.0001")]
    deadline = datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc)                     # 09/12 23h em Brasília
    tarefas = [("t1", "0001234-56.2026.8.16.0001", "review_contestacao", "ready_to_start", deadline),
               ("t2", "9999999-99.2026.8.16.0001", "review_contestacao", "ready_to_start", deadline),   # fora da carteira
               ("t3", "0001234-56.2026.8.16.0001", "outro", "ready_to_start", deadline),                # tipo ignorado
               ("t4", "0001234-56.2026.8.16.0001", "preparar_audiencia", "completed", deadline),          # concluída com prazo futuro entra
               ("t5", "0001234-56.2026.8.16.0001", "preparar_audiencia", "cancelled", deadline)]         # status fora da lista
    subs, casos, tars = subsidios.build(base, [], tarefas)
    assert len(casos) == 1 and casos[0]["categoria"] == "sem_registro"
    assert [(t["task_id"], t["tipo"], t["prazo"]) for t in tars] == [("t1", "contestacao", date(2026, 12, 9)),
                                                                          ("t4", "audiencia", date(2026, 12, 9))]


def test_hash_estavel():
    base = [(1, "0001234-56.2026.8.16.0001")]
    a = subsidios.build(base, [], []); b = subsidios.build(base, [], [])
    assert a[1][0]["row_hash"] == b[1][0]["row_hash"]


def test_acordos_caso_e_submissao():
    raw = dict(id="10", numero_processo="0001234-56.2026.8.16.0001", cnj_normalizado="00012345620268160001", escritorio_key="malta",
               fase="Em negociação", uf="PR", tentativas="2", proposta_1="500", valor_final=None, desfecho="aceite",
               encerrado_em="2026-11-12T14:29:34+00:00", data_audiencia="2026-12-10", arquivado=False, excluido_em=None)
    c = A.caso_row(raw)
    assert c["fase_ordem"] == 4 and c["proposta_1"] == 500.0 and c["audiencia_em"] == date(2026, 12, 10) and not c["excluido"]
    ev = [A.evento_row(dict(id="1", acordo_id="10", ts="2026-10-08T10:00:00+00:00", evento="criado", para="Revisão de elegibilidade")),
          A.evento_row(dict(id="2", acordo_id="10", ts="2026-10-09T10:00:00+00:00", evento="task_concluida", para="Apto para acordo", tipo="elegibilidade")),
          A.evento_row(dict(id="3", acordo_id="10", ts="2026-10-12T10:00:00+00:00", evento="task_concluida", para="Apto para acordo", tipo="elegibilidade"))]
    r0 = A.enriquece_caso(ev, c)
    assert r0["apto_em"].day == 9 and r0["submetido_em"] is None      # só elegibilidade: ainda não submetido
    ev.append(A.evento_row(dict(id="4", acordo_id="10", ts="2026-10-15T10:00:00+00:00", evento="update", para="Em contato", tipo="tentativa")))
    r1 = A.enriquece_caso(ev, c)
    assert r1["submetido_em"].day == 15 and r1["tem_proposta"] is True and r1["sem_acao_registrada"] is False
    vazio = dict(fase="Encerrado sem acordo", tentativas=0, motivo_recusa=None)
    assert A.enriquece_caso([], vazio)["sem_acao_registrada"] is True
    assert A.enriquece_caso([])["submetido_em"] is None


def test_resumo_data_do_complementar_e_status_por_tipo():
    ss = [sub("Principal", "2026-11-02 09:00:00", disp="2026-11-09 09:00:00"),
          sub("Complementar", "2026-11-16 09:00:00", nova="2026-11-16 09:00:00", disp="2026-11-18 09:00:00"),
          sub("Complementar", "2026-11-20 09:00:00", nova="2026-11-20 09:00:00")]
    r = resumo_caso(ss)
    assert r["compl_disponibilizado_em"] == datetime(2026, 11, 18, 9)
    assert r["sp_disp"] == 0 and r["sp_pend"] == 1 or r["sp_disp"] + r["sp_pend"] + r["sp_ind"] + r["sp_canc"] == 1   # status_norm vem do texto do status
    assert sum(r[f"sc_{k}"] for k in ("disp", "pend", "ind", "canc")) == 2


def test_trecho_risco_da_peticao():
    from etl import transform as T
    ok = {"estritamente_peticao_inicial": True, "trecho_risco": "  O autor   mora em\narea de risco.  "}
    assert T.trecho_risco(ok) == "O autor mora em area de risco."
    assert T.trecho_risco({**ok, "estritamente_peticao_inicial": False}) is None   # autos misturados: sem trecho
    assert T.trecho_risco({"estritamente_peticao_inicial": True, "trecho_risco": ""}) is None
    assert T.trecho_risco(None) is None
    longo = {"estritamente_peticao_inicial": True, "trecho_risco": "palavra " * 400}
    assert len(T.trecho_risco(longo)) <= 1201 and T.trecho_risco(longo).endswith("…")
