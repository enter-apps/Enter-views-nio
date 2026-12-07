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
