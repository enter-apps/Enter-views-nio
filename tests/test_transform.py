from etl import transform as T
from etl.run import build_rows


def test_elegibilidade():
    assert T.eh_elegivel(None, "JEC SAO PAULO")                       # ativo sem tipo: fica
    assert T.eh_elegivel("PROCEDENTE", "JEC X")
    assert not T.eh_elegivel("FALHA NO MOMENTO DO CADASTRO", "JEC X")
    assert not T.eh_elegivel("Processo transformado em recurso", "JEC X")
    assert not T.eh_elegivel(None, "Procon de Fortaleza")             # qualquer órgão que contenha PROCON
    assert not T.eh_elegivel("PROCEDENTE", "PROCON-SP")


def test_risco():
    assert [T.risco_codigo(a, b) for a, b in [(0, 0), (1, 0), (0, 1), (1, 1)]] == ["n", "s", "a", "b"]


def test_causa_mais_recente_e_risco():
    subs = [("ENDEREÇO FORA DA ÁREA DE COBERTURA", "01/02/2026"),
            ("IMPOSSIBILIDADE TÉCNICA EM ÁREA DE RISCO", "15/03/2026"), (None, "20/03/2026")]
    assert T.causa_atual(subs) == "IMPOSSIBILIDADE TÉCNICA EM ÁREA DE RISCO"
    assert T.subsidios_alegam_risco(subs)
    assert not T.subsidios_alegam_risco([("ENDEREÇO FORA DA ÁREA DE COBERTURA", "x")])


def test_cep_e_valor_e_regiao():
    assert T.extrai_cep("Rua A, 10, Centro, Recife - PE, CEP 50030-230") == "50030230"
    assert T.extrai_cep("sem cep") is None
    assert T.parse_valor("R$ 1.234,56") == 1234.56 and T.parse_valor("") is None
    assert T.regiao_de("PE") == "Nordeste" and T.regiao_de("SP") == "Sudeste"


def test_build_rows_e_hash_estavel():
    base = [dict(id_processo=1, numero_processo="0001", status="Ativo", advogado_responsavel="ENTER MALTA",
                 orgao="JEC", estado="CE", comarca="Fortaleza", data_aceite_recusa=None, data_distribuicao=None,
                 data_citacao=None, produto="p", objeto="o", sub_objeto="s", tipo_de_acao="t", rito="r",
                 valor_causa="1000", advogado_adverso="X")]
    subs = {1: [("COBRANÇA DE PERMANÊNCIA EM ÁREA DE RISCO", "01/01/2026")]}
    r1 = build_rows(base, subs, {"0001": "CEP 60000-000"}, {"60000000": ("2304400", "Fortaleza", "CE")})
    r2 = build_rows(base, subs, {"0001": "CEP 60000-000"}, {"60000000": ("2304400", "Fortaleza", "CE")})
    assert r1[0]["risco"] == "s" and r1[0]["municipio"] == "Fortaleza" and r1[0]["regiao"] == "Nordeste"
    assert r1[0]["row_hash"] == r2[0]["row_hash"]
    # dossiê de Fogo Cruzado: flag só para o CNJ que tem o documento, e entra no hash
    r3 = build_rows(base, subs, {"0001": "CEP 60000-000"}, {"60000000": ("2304400", "Fortaleza", "CE")}, dossies={"0001"})
    assert r1[0]["tem_dossie_fc"] is False and r3[0]["tem_dossie_fc"] is True and r3[0]["row_hash"] != r1[0]["row_hash"]


def test_juizes_unificados():
    m = T.canon_juizes(["PATRICIA COGLIATTI DE CARVALHO", "Patricia Cogliatti de Carvalho", "Patrícia Cogliatti de Carvalho",
                        "LUIZ ALFREDO CARVALHO JUNIOR", None, "  "])
    assert len({m["PATRICIA COGLIATTI DE CARVALHO"], m["Patricia Cogliatti de Carvalho"], m["Patrícia Cogliatti de Carvalho"]}) == 1
    assert m["PATRICIA COGLIATTI DE CARVALHO"] == "Patrícia Cogliatti de Carvalho"
    assert m["LUIZ ALFREDO CARVALHO JUNIOR"] == "Luiz Alfredo Carvalho Junior"
    assert T.titulo_nome("MARIA DAS GRAÇAS E SILVA-LIMA") == "Maria das Graças e Silva-Lima"


def test_mascaras_da_peticao():
    from etl import config
    c = {"obf_cancelamento_de_contrato": True, "obf_nao_negativar": "true", "IndebitoemDobro": False,
         "assunto_interrupcao": True, "assunto_sd": "sim", "assunto_negativacao": None}
    assert T.mascara(c, config.PEDIDOS_BIT) == (1 << 0) | (1 << 10)
    assert T.mascara(c, config.ASSUNTOS_BIT) == (1 << 0) | (1 << 7)
    assert T.mascara(None, config.PEDIDOS_BIT) == 0
    c2 = {"obf_cancelamento_de_fatura": {"value": True, "source": {"page_index": 0}}, "obf_cancelamento_de_contrato": {"value": False, "source": {}}}
    assert T.mascara(c2, config.PEDIDOS_BIT) == 2


def test_build_rows_com_peticao():
    base = [dict(id_processo=1, numero_processo="0001", status="Ativo", advogado_responsavel="ENTER MALTA", orgao="JEC",
                 estado="CE", comarca="Fortaleza", data_aceite_recusa=None, data_distribuicao=None, data_citacao=None,
                 produto="p", objeto="o", sub_objeto="s", tipo_de_acao="t", rito="r", valor_causa="1000",
                 advogado_adverso="X", juiz="JOAO DA SILVA")]
    pet = {"0001": {"obf_cancelamento_de_fatura": True, "assunto_instabilidade": True}}
    r = build_rows(base, {}, {}, {}, pet)[0]
    assert r["tem_extracao"] and r["ped_mask"] == 2 and r["ass_mask"] == 2 and r["juiz"] == "Joao da Silva"
    assert build_rows(base, {}, {}, {})[0]["tem_extracao"] is False


def test_alegacoes_subobjetos():
    from etl.transform import alegacoes_subobjetos
    ok = {"estritamente_peticao_inicial": True, "alegacao": ["interrupcao-instabilidade", "restricao-de-credito-negativacao-telecom"],
          "subobjetos": ["area-de-risco", "ausencia-de-sinal", "slug-desconhecido"]}
    alg, sob, risco = alegacoes_subobjetos(ok)
    assert alg == 1 | 4 and sob == (1 << 1) | (1 << 3) and risco is True
    assert alegacoes_subobjetos({**ok, "subobjetos": ["fraude"]})[2] is False
    assert alegacoes_subobjetos({**ok, "estritamente_peticao_inicial": False}) is None   # autos misturados: sem informação
    assert alegacoes_subobjetos(None) is None


def test_build_rows_com_subobjetos_e_risco_autor():
    base = [dict(id_processo=1, numero_processo="0001", status="Ativo", advogado_responsavel="ENTER MALTA", orgao="JEC",
                 estado="CE", comarca="Fortaleza", data_aceite_recusa=None, data_distribuicao=None, data_citacao=None,
                 produto="p", objeto="o", sub_objeto="s", tipo_de_acao="t", rito="r", valor_causa="1000", advogado_adverso="X")]
    so = {"0001": {"estritamente_peticao_inicial": True, "alegacao": ["nao-reconhecimento-fraude-telecom"], "subobjetos": ["area-de-risco"]}}
    r = build_rows(base, {}, {}, {}, None, so)[0]
    assert r["tem_alegacao"] and r["alegacao_mask"] == 32 and r["risco_autor"] is True and r["risco"] == "a"
    sem = build_rows(base, {}, {}, {})[0]
    assert sem["tem_alegacao"] is False and sem["risco_autor"] is None and sem["risco"] == "n"
    subs = {1: [("COBRANÇA DE PERMANÊNCIA EM ÁREA DE RISCO", "01/01/2026")]}
    assert build_rows(base, subs, {}, {}, None, so)[0]["risco"] == "b"


def test_dano_material_e_valor_em_reais():
    from etl.transform import mascara
    campos = {14: "dano_material_simples"}
    assert mascara({"dano_material_simples": 0}, campos) == 0
    assert mascara({"dano_material_simples": 89.9}, campos) == 1 << 14
    assert mascara({"dano_material_simples": None}, campos) == 0


def test_pedidos_do_extrator_global():
    base = [dict(id_processo=1, numero_processo="0001", status="Ativo", advogado_responsavel="ENTER MALTA", orgao="JEC",
                 estado="CE", comarca="Fortaleza", data_aceite_recusa=None, data_distribuicao=None, data_citacao=None,
                 produto="p", objeto="o", sub_objeto="s", tipo_de_acao="t", rito="r", valor_causa="1000", advogado_adverso="X")]
    glob = {"0001": {"danos_morais": True, "tutela_urgencia": False, "inversao_onus_prova": True, "justica_gratuita": True, "dispensa_audiencia": None}}
    r = build_rows(base, {}, {}, {}, {"0001": {"obf_cancelamento_de_fatura": True}}, None, glob)[0]
    assert r["ped_mask"] == (1 << 1) | (1 << 13) | (1 << 16) | (1 << 17) and r["tem_extracao"]
    so_global = build_rows(base, {}, {}, {}, None, None, glob)[0]
    assert so_global["tem_extracao"] and so_global["ped_mask"] == (1 << 13) | (1 << 16) | (1 << 17)


def test_trava_de_queda_existe_no_etl():
    import inspect, etl.run as r
    src = inspect.getsource(r.main)
    assert "0.8 * len(atual)" in src and "not force" in src
