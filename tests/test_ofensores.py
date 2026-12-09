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


# ── Tratamento de nomes (nomes_advogados) ──
def test_nomes_limpeza_e_exclusao():
    from etl import nomes_advogados as n
    assert n.limpar_nome("WILMA DE FREITAS MANHAES - OAB RJ118737 - CPF: 036.580.017-12 (ADVOGADO)") == ("WILMA DE FREITAS MANHAES", "118737")
    assert n.limpar_nome("IGOR GIL GASPAR registrado(a) civilmente como IGOR GIL GASPAR - OAB RJ159362 - CPF: 1 (ADVOGADO)")[0] == "IGOR GIL GASPAR"
    assert n.normalizar("STEFAN\tBARCELOS\tIANOV") == "stefan barcelos ianov"
    # lista: nome completo (com ou sem acento/caixa), nunca por sobrenome
    assert n.excluido("LUÍSA PEDROSA MORAES") and n.excluido("ISABELLA TEIXEIRA ARAUJO COSTA") and n.excluido("Isabella Teixeira")
    for nome in ("GIANMARCO COSTABEBER", "Eny Bittencourt", "Roberto Dorea Pessoa", "Denner B. Mascarenhas Barbosa", "DENNER DE BARROS E MASCARENHAS BARBOSA", "Bruna Tavares", "Serur Advogados", "Tito Gabriel"):
        assert n.excluido(nome), nome
    assert not n.excluido("Stefan Barcelos Ianov") and not n.excluido("Marcella Pedrosa da Cunha") and not n.excluido("Valesca Souza Vilas Boas Tudella")
    # os ofensores dos dossiês nunca entram na lista
    for nome in ("Guilherme Correia Evaristo", "Tânia Cristina Xisto Timóteo", "TANIA CRISTINA XISTO TIMOTEO", "Adonias Pereira Barros Junior"):
        assert not n.excluido(nome)


def test_nomes_sem_advogado_e_proprio_autor():
    from etl import nomes_advogados as n
    for v in ("NÃO HÁ", "não há", "NAO HA ADVOGADO", "SEM ADVOGADO", "", None, "0000"):
        assert n.sem_advogado(v)
    assert not n.sem_advogado("Maria Silva")
    assert n.mesmo_que_autor("JOÃO DA SILVA - OAB RJ1 (ADVOGADO)", "joao da silva")
    assert not n.mesmo_que_autor("João da Silva", "Maria Souza")


def test_data_distribuicao_futura_do_elaw_e_descartada_e_a_japi_prevalece():
    from datetime import date
    from etl.ofensores import data_valida
    from etl.ofensores_rules import cases_of_lawyer
    hoje = date(2026, 12, 9)
    assert data_valida("2026-12-23", hoje) is None and data_valida("2026-12-09", hoje) == "2026-12-09" and data_valida(None, hoje) is None
    fs = [dict(cnj="1", source="elaw", distributed_on=data_valida("2026-12-23", hoje), uf=None, comarca=None),
          dict(cnj="1", source="japi", distributed_on="2025-03-10", uf="RJ", comarca=None)]
    assert cases_of_lawyer(fs)[0]["d"] == "2025-03-10"
    # JAPI tem prioridade mesmo quando o e-law traz uma data válida diferente
    fs = [dict(cnj="1", source="elaw", distributed_on="2025-05-01", uf=None, comarca=None),
          dict(cnj="1", source="japi", distributed_on="2025-03-10", uf=None, comarca=None)]
    assert cases_of_lawyer(fs)[0]["d"] == "2025-03-10"


# ── Teia 2 (mercado telecom) ──
def test_teia_operadoras_pelos_nomes_reais():
    from etl.teia_rules import operadora_do_nome as o
    for n in ("CLARO S A", "CLARO S.A.", "CLARO S/A", "Claro SA", "CLARO S. A."):
        assert o(n) == "claro"
    for n in ("TELEFONICA BRASIL S.A.", "TELEFÔNICA BRASIL S.A", "TELEFONICA BRASIL S/A VIVO"):
        assert o(n) == "vivo"
    for n in ("TIM S A", "TIM S/A", "TIM CELULAR S.A.", "TIM S/A - SUCESSORA POR INCORPORACAO DA TIM CELULAR S/A", "TIM BRASIL SERVICOS E PARTICIPACOES S.A"):
        assert o(n) == "tim"
    for n in ("CLIENT CO SERVICOS DE REDE NORDESTE S.A.", "CLIENT CO SERVICOS DE REDE NOERDESTE S.A"):
        assert o(n) == "nio"
    for n in ("CLAROS COMERCIO LTDA", "TIM SANTOS", "OI S.A. - EM RECUPERACAO JUDICIAL", "ABC6 CONSTRUCAO", ""):
        assert o(n) is None


def test_teia_janela_e_limites_do_mes():
    from datetime import date
    from etl.teia_rules import meses_da_janela, limites_do_mes
    m = meses_da_janela(date(2026, 12, 9))
    assert len(m) == 12 and m[0] == "2026-01" and m[-1] == "2026-12"
    assert meses_da_janela(date(2026, 2, 3), 3) == ["2025-12", "2026-01", "2026-02"]
    assert limites_do_mes("2026-12") == ("2026-12-01", "2027-01-01")


def test_teia_soma_mercado_so_dos_advogados_da_nio_e_sem_excluidos():
    from etl.teia_rules import somar_mercado
    nio = {"oab:11108-AM", "oab:36237-GO"}
    linhas = [
        dict(op="claro", nome="OTTON ARAÚJO BARRETO", oab="11108", uf=None, cpf="94446539272", casos=7),   # sem UF: casa com a única UF da Nio
        dict(op="claro", nome="Otton Araujo Barreto", oab="11108", uf="AM", cpf=None, casos=3),
        dict(op="vivo", nome="Otton Araujo Barreto", oab="11108", uf="AM", cpf=None, casos=4),
        dict(op="tim", nome="FREDERICO RICHELLY DE ALMEIDA", oab="36237", uf="GO", cpf=None, casos=12),
        dict(op="claro", nome="Advogado Fora da Nio", oab="999", uf="SP", cpf=None, casos=500),             # não é da Nio: fora
        dict(op="claro", nome="Maria Eduarda Amaral", oab="11108", uf="AM", cpf=None, casos=50),            # excluída (representa a Nio)
    ]
    r = somar_mercado(linhas, nio)
    assert r["oab:11108-AM"] == {"claro": 10, "vivo": 4} and r["oab:36237-GO"] == {"tim": 12} and len(r) == 2


def test_teia_grafo_nio_no_centro_e_limiar_do_mercado():
    from datetime import date
    from etl.teia_rules import montar_grafo
    nio = [dict(key="oab:1-RJ", nome="A", oab="1", uf="RJ", casos_nio=20, tipo="possivel"),
           dict(key="oab:2-SP", nome="B", oab="2", uf="SP", casos_nio=5, tipo="documentado"),
           dict(key="oab:3-MG", nome="C", oab="3", uf="MG", casos_nio=0, tipo="outro")]   # sem caso na janela: fora
    g = montar_grafo(nio, {"oab:1-RJ": {"claro": 30, "vivo": 9}, "oab:2-SP": {"tim": 10}}, date(2026, 12, 9))
    ids = {n["id"] for n in g["nos"]}
    assert ids == {"op:nio", "op:claro", "op:vivo", "op:tim", "adv:oab:1-RJ", "adv:oab:2-SP"}
    a1 = next(n for n in g["nos"] if n["key"] == "oab:1-RJ")
    assert a1["casos"] == {"nio": 20, "claro": 30} and a1["operadoras"][0] == "claro"      # vivo 9 < limiar 10: sem aresta
    assert {(e["s"], e["t"]) for e in g["arestas"] if e["s"] == "adv:oab:2-SP"} == {("adv:oab:2-SP", "op:nio"), ("adv:oab:2-SP", "op:tim")}
    nio_op = next(n for n in g["nos"] if n["id"] == "op:nio")
    assert (nio_op["px"], nio_op["py"]) == (0.5, 0.52) and nio_op["advogados"] == 2
    assert all(0.0 <= n["px"] <= 1.0 and 0.0 <= n["py"] <= 1.0 for n in g["nos"])
    assert montar_grafo(nio, {"oab:1-RJ": {"claro": 30}}, date(2026, 12, 9)) == montar_grafo(nio, {"oab:1-RJ": {"claro": 30}}, date(2026, 12, 9))  # determinístico


def test_teia_planejamento_incremental():
    import time
    from datetime import date, datetime, timezone
    from etl import teia
    agora = datetime.now(timezone.utc)
    ch = {("claro", "2026-12-01", "2027-01-01"): dict(cobertos={"1", "2"}, linhas=[], gerado_em=agora),            # atualizado hoje
          ("vivo", "2026-05-01", "2026-06-01"): dict(cobertos={"1", "2"}, linhas=[], gerado_em=datetime(2026, 6, 2, tzinfo=timezone.utc)),
          ("tim", "2026-05-01", "2026-06-01"): dict(cobertos={"1"}, linhas=[], gerado_em=datetime(2026, 6, 2, tzinfo=timezone.utc))}
    fila = teia.planejar(date(2026, 12, 9), ["1", "2"], ch, tol=0)
    chaves = {(o, i): f for o, i, _, f, _ in fila}
    assert ("claro", "2026-12-01") not in chaves                       # já feito hoje
    assert chaves[("claro", "2026-11-01")] == {"1", "2"}                # mês recente: refaz
    assert ("vivo", "2026-05-01") not in chaves                         # mês antigo completo: não refaz
    assert chaves[("tim", "2026-05-01")] == {"2"}                       # só a OAB nova
    assert fila[0][1] == "2026-12-01" or fila[0][1] == "2026-11-01"      # mais recentes primeiro
    assert teia.progresso(date(2026, 12, 9), ["1", "2"], ch, tol=0) == dict(periodos=36, completos=2, completo=False)
    # com tolerância, uma OAB faltando não invalida o período (a lista de ofensores muda a cada carga)
    assert teia.progresso(date(2026, 12, 9), ["1", "2"], ch)["completos"] == 3
    f2 = teia.planejar(date(2026, 12, 9), ["1", "2"], ch)
    ordem = [(o, i) for o, i, _, _, _ in f2]
    assert ordem.index(("tim", "2026-05-01")) > ordem.index(("claro", "2026-01-01"))  # delta pequeno fica no fim da fila


def test_divergencias_elaw_x_japi():
    from etl.ofensores import divergencias
    elaw = [dict(cnj="1", advogado_adverso="NÃO HÁ", autor="Fulano"), dict(cnj="2", advogado_adverso="Maria Souza", autor="X"),
            dict(cnj="3", advogado_adverso="Joao Lima", autor="X"), dict(cnj="4", advogado_adverso="NÃO HÁ", autor="X"),
            dict(cnj="5", advogado_adverso="Ana Paula", autor="X")]
    japi = [dict(cnj="1", advogado="Pedro Alves"), dict(cnj="2", advogado="Carlos Dias"), dict(cnj="3", advogado="João Lima"),
            dict(cnj="4", advogado="Gianmarco Costabeber")]
    d = divergencias(elaw, japi)
    assert d["1"] == ("", "sem_no_elaw") and d["2"] == ("Maria Souza", "nome_diferente")
    assert "3" not in d  # mesmo advogado (acento)
    assert "4" not in d  # JAPI trouxe nome excluído: fica NÃO HÁ, sem divergência a corrigir
    assert "5" not in d  # JAPI sem advogado


def test_divergencias_usa_a_oab_para_desempatar():
    from etl.ofensores import divergencias
    j = lambda cnj, nome, oab: dict(cnj=cnj, advogado=nome, oabs='[{"number":"%s","uf":"SP"}]' % oab)
    e = lambda cnj, nome, oab: dict(cnj=cnj, advogado_adverso=nome, oab_advogado_adverso=oab, autor="X")
    d = divergencias([e("1", "Joana Pereira Lima", "12.345"), e("2", "Bruno Silva", "111"), e("3", "Bruna Silva", ""),
                      e("4", "Carlos Souza", "999"), e("5", "Ana Maria Costa", "777")],
                     [j("1", "J. Lima", "12345"), j("2", "Bruna Silva", "222"), j("3", "Bruno Silva", "333"),
                      j("4", "Pedro Alves", "123"), j("5", "Ana Maria Costa", "888")])
    assert "1" not in d                      # mesma OAB: mesma pessoa, apesar do nome
    assert d["2"][1] == "oab_diferente"      # nome parecido, OABs diferentes
    assert "3" not in d                      # sem OAB no e-law: vale o nome parecido
    assert d["4"][1] == "nome_diferente"
    assert "5" not in d                      # nome idêntico


def test_nomes_parecidos_suaviza_abreviacao_e_digitacao():
    from etl.nomes_advogados import nomes_parecidos as p
    assert p("MARCELO GIOVANI BATISTA MAIA", "Marcelo Giovani B. Maia")
    assert p("ALINE HEIDERICH BASTOS", "Aline Bastos")
    assert p("AMANDA GONÇALVES BACON", "Amanda Gonçalves Baccon")
    assert p("NARCOS FLAVIO DE OLIVEIRA", "Marcos Flávio de Oliveira")
    assert p("Geraldo Calasans da Silva Júnior", "Geraldo Calasans Jr.")
    assert p("LUÍS FERNANDO ALMEIDA COUTO", "Luís Couto")
    assert not p("NATHALIA CAROLYNA RANGEL BATISTA", "Nathalia Carolyna Soares Pereira")
    assert not p("ERIKA CAVALCANTE GAMA", "Marco Augusto de Argenton e Queiroz")
    assert not p("Maria Silva", "Mario Souza") and not p("João", "João Silva")


def test_escopo_elaw_tira_casos_so_da_japi():
    from etl.ofensores import so_elaw
    elaw = [{"cnj": "A"}, {"cnj": "B"}]
    japi = [{"cnj": "A"}, {"cnj": "A"}, {"cnj": "C"}]
    casos = [{"cnj": "A"}, {"cnj": "C"}]
    j, c, solo = so_elaw(elaw, japi, casos)
    assert [r["cnj"] for r in j] == ["A", "A"] and [r["cnj"] for r in c] == ["A"] and solo == {"C"}


def test_recente_regras_na_virada_do_mes():
    from etl.ofensores_rules import lawyer_signals
    hoje = date(2026, 12, 9)
    # 20 casos distribuídos de 1 a 9/12: acima do mínimo de volume hoje, mas nenhum existia no dia 1 (só conta o que já foi distribuído)
    cases = [{"cnj": f"c{i}", "d": f"2026-12-0{1 + i % 9}", "uf": "SP"} for i in range(20)]
    assert lawyer_signals(cases, {}, ["SP"], hoje)["reasons"]
    assert lawyer_signals(cases, {}, ["SP"], date(2026, 12, 1))["reasons"] == []
