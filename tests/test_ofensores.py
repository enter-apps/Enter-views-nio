from datetime import date
from etl.ofensores_rules import (oab_key, name_key, names_compatible, lawyer_key_of, group_case_lawyers, cases_of_lawyer,
                                 lawyer_signals, is_active_case, monthly_series)
from etl.ofensores import build

T = date(2026, 12, 8)


def test_oab_e_nome():
    assert oab_key("76.557") == "76557" and oab_key("0000") is None and oab_key("00123") == "123"
    assert name_key("NÃO HÁ") is None and name_key("José  da Sílva") == "jose da silva"
    assert names_compatible("Maria A Souza", "maria souza") and not names_compatible("Maria Souza", "Ana Souza")


def test_chave_do_advogado():
    f = lambda oabs, name="Fulano Tal": dict(oabs=oabs, name=name)
    assert lawyer_key_of(f([{"number": "76557", "uf": "pa"}])) == "oab:76557-PA"
    assert lawyer_key_of(f([{"number": "76557", "uf": None}])) == "oab:76557"
    assert lawyer_key_of(f([], "Fulano Tal")) == "n:fulano tal"
    assert lawyer_key_of(f([{"number": "37146A", "uf": "PA"}, {"number": "99", "uf": "SP"}])) == "oab:99-SP"  # suplementar perde


def test_elaw_junta_ao_japi_por_oab_e_nome():
    japi = dict(cnj="1", source="japi", name="Fulano de Tal", oabs=[{"number": "76557", "uf": "PA"}], distributed_on="2026-11-01", uf="PA")
    elaw = dict(cnj="2", source="elaw", name="Fulano Tal", oabs=[{"number": "76.557", "uf": None}], distributed_on="2026-11-02", uf="PA")
    outro = dict(cnj="3", source="elaw", name="Beltrano", oabs=[{"number": "76.557", "uf": None}], distributed_on="2026-11-02", uf="PA")
    g = group_case_lawyers([japi, elaw, outro])
    assert sorted(c["cnj"] for c in g["oab:76557-PA"]) == ["1", "2"] and "oab:76557" in g


def test_caso_unico_por_cnj():
    fs = [dict(cnj="1", source="elaw", distributed_on="2026-11-02", uf="SP", comarca="X"),
          dict(cnj="1", source="japi", distributed_on="2026-11-01", uf="PA", comarca=None)]
    assert cases_of_lawyer(fs) == [dict(cnj="1", d="2026-11-01", uf="PA", comarca="X")]


def test_indicios_e_limites():
    cases = [dict(cnj=str(i), d=f"2026-11-{1 + i % 25:02d}", uf="PA", comarca=None) for i in range(16)]
    facts = {c["cnj"]: dict(claim=1000.0, authors=[f"a{i}"]) for i, c in enumerate([*cases])}
    s = lawyer_signals(cases, facts, ["PA"], T)
    assert s["reasons"] == ["nio_volume"] and s["possible"]          # acima de 15 em 90d; 30d recentes não crescem 30%
    assert lawyer_signals(cases[:15], facts, ["PA"], T)["reasons"] == []   # exatamente 15 não dispara
    recentes = [dict(cnj=f"r{i}", d="2026-12-01", uf="PA", comarca=None) for i in range(5)]
    assert lawyer_signals(recentes, {}, ["PA"], T)["reasons"] == ["growth_30d"]   # sem base anterior: basta o mínimo de 5
    assert "enter_volume" in lawyer_signals(cases[:3], facts, ["PA"], T, enter90=91)["reasons"]
    assert not lawyer_signals(cases[:2], facts, ["PA"], T, enter90=90)["possible"]


def test_fracionamento_e_fora_da_uf():
    cases = [dict(cnj=str(i), d="2026-05-01", uf="SP", comarca=None) for i in range(3)]
    facts = {c["cnj"]: dict(claim=None, authors=["mesmo"]) for c in cases}
    s = lawyer_signals(cases, facts, ["PA"], T)
    assert {i["kind"] for i in s["irregularidades"]} == {"fractioning", "outside_uf"} and "irregularities" in s["reasons"]


def test_caso_ativo():
    assert is_active_case("Ativo") and not is_active_case("Encerrado") and not is_active_case("AEncerrar")
    assert is_active_case(None, None) and not is_active_case("", "procedente")


def test_serie_mensal_conta_caso_uma_vez():
    cases = [dict(cnj="1", d="2026-11-05", keys=["a"]), dict(cnj="1", d="2026-11-05", keys=["b"]), dict(cnj="2", d="2026-11-06", keys=["b"]),
             dict(cnj="3", d="2026-11-07", keys=["c"])]
    lw = {"a": dict(possible_now=False, accepted_on="2026-10-01"), "b": dict(possible_now=True, accepted_on=None), "c": dict(possible_now=False, accepted_on=None)}
    s = monthly_series(cases, lw, T)
    nov = next(p for p in s if p["month"] == "2026-11")
    assert len(s) == 12 and (nov["documentado"], nov["possivel"], nov["demais"], nov["total"]) == (1, 1, 1, 3) and nov["advogados_documentados"] == 1


def test_serie_mensal_documentado_sem_data():
    """Sem datas na carga, o documentado não é posicionado no tempo: entra como possível e a linha de documentados fica zerada."""
    cases = [dict(cnj="1", d="2026-11-05", keys=["a"]), dict(cnj="2", d="2026-11-06", keys=["c"])]
    lw = {"a": dict(possible_now=False, accepted_on=None, documented=True), "c": dict(possible_now=False, accepted_on=None, documented=False)}
    nov = next(p for p in monthly_series(cases, lw, T) if p["month"] == "2026-11")
    assert (nov["documentado"], nov["possivel"], nov["demais"]) == (0, 1, 1) and nov["advogados_documentados"] == 0


def test_build_ponta_a_ponta_sem_volume():
    elaw = [dict(cnj=f"c{i}", oab_advogado_adverso="76.557", advogado_adverso="Fulano de Tal", data_distribuicao=f"2026-11-{1 + i % 25:02d}",
                 estado="PA", comarca="X", status="Ativo" if i % 2 else "Encerrado") for i in range(20)]
    japi = [dict(cnj=f"c{i}", advogado_id="1", advogado="Fulano de Tal", oabs='[{"number":"76557","uf":"PA"}]',
                 data_distribuicao=f"2026-11-{1 + i % 25:02d}", estado="PA", comarca="X") for i in range(20)]
    jc = [dict(cnj=f"c{i}", valor_causa="10000", autores='["a"]', resultado_final=None) for i in range(20)]
    rows, _ = build(elaw, japi, jc, lambda p: {}, T)
    assert len(rows) == 1 and rows[0]["lawyer_key"] == "oab:76557-PA" and rows[0]["casos_total"] == 20 and rows[0]["casos_ativos"] == 10 and rows[0]["possible"]


def test_dismissal_trend_so_realizado():
    from datetime import date
    from etl.ofensores_rules import dismissal_trend
    hoje = date(2026, 12, 8)
    fs = [dict(outcome="improcedente", decided_on="2026-12-01"), dict(outcome="extincao_sem_resolucao", decided_on="2026-11-20"),
          dict(outcome="improcedente", decided_on="2026-12-20"),  # futuro: não entra
          dict(outcome=None, decided_on="2026-12-02"),            # sem sentença: não entra
          dict(outcome="improcedente", decided_on=None)]          # sem data: não entra
    t = dismissal_trend(fs, hoje)
    assert len(t) == 52 and t[-1]["on"] == "2026-12-08"
    assert t[-1]["decided"] == 2 and t[-1]["dismissed"] == 1 and t[-1]["extinguished"] == 1
    assert t[-1]["dismissed_pct"] == 50.0
    assert t[0]["decided"] == 0 and t[0]["dismissed_pct"] is None  # sem base: sem percentual, nada estimado


def test_concentracao_top_ativos_e_acumulado():
    from etl.ofensores_rules import concentration
    L = {"a": dict(name="A", oabs=[], cases=[dict(cnj="1"), dict(cnj="2"), dict(cnj="9")]),
         "b": dict(name="B", oabs=[], cases=[dict(cnj="2"), dict(cnj="3")])}
    out = {"9": "improcedente", "3": "extincao_sem_resolucao"}
    c = concentration(L, {"1", "2", "3", "4"}, lambda x: out.get(x))
    assert [r["lawyer_key"] for r in c["rows"]] == ["a", "b"]
    a, b = c["rows"]
    assert (a["ativos"], a["encerrados"]) == (2, 1) and a["improcedentes"] == 1 and a["improcedentes_pct"] == 100.0
    assert b["casos_acum"] == 3 and c["ativos_nio"] == 4 and c["pct"] == 75.0  # coautoria (caso 2) conta uma vez


def test_coauthor_ties_min3_e_forte():
    from etl.ofensores_rules import coauthor_ties
    L = {"a": dict(cases=[dict(cnj=str(i)) for i in range(5)]), "b": dict(cases=[dict(cnj=str(i)) for i in range(5)] + [dict(cnj="x")]),
         "c": dict(cases=[dict(cnj="0"), dict(cnj="1")] + [dict(cnj="z%d" % i) for i in range(20)])}
    e = coauthor_ties(L)
    assert [(x["a"], x["b"], x["shared"], x["strong"]) for x in e] == [("a", "b", 5, True)]  # a-c só têm 2 em comum


def test_casos_por_resultado_so_realizado():
    from etl.ofensores_rules import casos_por_resultado
    ref = {"a": dict(cases=[dict(cnj="1"), dict(cnj="2"), dict(cnj="3")]), "b": dict(cases=[dict(cnj="1"), dict(cnj="9")])}
    jc = [dict(cnj="1", resultado_primeira_instancia="extincao_sem_resolucao", data_decisao="2026-09-29", valor_causa="10678.30", tipo_decisao="sentenca", trecho=" JULGO EXTINTO "),
          dict(cnj="2", resultado_primeira_instancia="procedente", data_decisao="2026-10-01", valor_causa=None, tipo_decisao="sentenca", trecho="não deve sair"),
          dict(cnj="3", resultado_primeira_instancia=None, data_decisao=None, valor_causa="5", tipo_decisao=None, trecho=None)]
    rows = casos_por_resultado(ref, {"a", "b"}, jc)
    assert [r["cnj"] for r in rows] == ["2", "1"]  # decisão mais recente primeiro; sem desfecho (3) e fora dos japi (9) não entram
    um = next(r for r in rows if r["cnj"] == "1")
    assert um["keys"] == ["a", "b"] and um["claim"] == 10678.30 and um["excerpt"] == "JULGO EXTINTO"
    assert next(r for r in rows if r["cnj"] == "2")["excerpt"] is None  # trecho só para improcedente/extinção


def test_concentracao_vai_ate_50_pct_do_volume():
    from etl.ofensores_rules import concentration
    L = {f"l{i:02d}": dict(name=f"L{i}", oabs=[], cases=[dict(cnj=f"{i}-{j}") for j in range(3)]) for i in range(30)}
    act = {c["cnj"] for l in L.values() for c in l["cases"]}
    c = concentration(L, act, lambda x: None, limit=10)
    assert len(c["rows"]) == 15 and c["rows"][-1]["pct_acum"] >= 50 > c["rows"][-2]["pct_acum"]


def test_casos_por_autor_e_so_indicador():
    cases = [dict(cnj=str(i), d="2026-05-01", uf="PA", comarca=None) for i in range(2)]
    facts = {c["cnj"]: dict(claim=None, authors=["mesmo"]) for c in cases}
    s = lawyer_signals(cases, facts, ["PA"], T)
    assert s["kpis"]["casesPerAuthor"] == 2.0 and "cases_per_author" not in s["reasons"] and not s["possible"]


def test_serie_mensal_conta_advogados_distintos():
    from etl.ofensores_rules import monthly_series
    cases = [dict(cnj="1", d="2026-11-05", keys=["a"]), dict(cnj="2", d="2026-11-10", keys=["a", "b"]), dict(cnj="3", d="2026-11-12", keys=["c"])]
    lw = {"a": dict(possible_now=True, accepted_on=None), "b": dict(possible_now=False, accepted_on=None), "c": dict(possible_now=False, accepted_on=None)}
    nov = next(p for p in monthly_series(cases, lw, T) if p["month"] == "2026-11")
    assert nov["advogados"] == dict(documentado=0, possivel=1, demais=2, total=3) and nov["total"] == 3
