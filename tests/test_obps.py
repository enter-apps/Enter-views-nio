from etl import obps_rules as R


def ob(cnj, tipo, v, st="Encerrada", uf="RJ", com="DUQUE DE CAXIAS"):
    return dict(cnj=cnj, uf=uf, comarca=com, tipo_pagamento=tipo, total_geral=v, status_obrigacao=st)


def test_agrega_por_processo_separa_garantia_e_acordo():
    p = R.agrega_por_processo([ob("1", "Condenação", 100), ob("1", "Multa", 10), ob("1", "Garantia", 500),
                               ob("2", "Acordo", 50, st="Aguardando Cumprimento")])
    assert (p["1"]["condenacao"], p["1"]["garantia"], p["1"]["acordo"], p["1"]["n_obrigacoes"]) == (110, 500, 0, 3)
    assert p["2"]["acordo"] == 50 and p["2"]["em_aberto"] == 50 and p["1"]["em_aberto"] == 0   # garantia nunca é "em aberto" de custo


def test_localizacao_cep_comarca_e_sem():
    assert R.localiza("3301702", "RJ", "NITERÓI") == ("3301702", "cep")                   # CEP vence
    assert R.localiza(None, "RJ", " São João de Meriti ") == ("3305109", "comarca")        # acento/caixa/espaço
    assert R.localiza(None, "RJ", "Bangu")[1] == "comarca" and R.localiza(None, "RJ", "Bangu")[0] == "3304557"   # regional da capital
    assert R.localiza(None, "BA", "SALVADOR") == ("", "sem_localizacao")                   # fora do RJ
    assert R.localiza(None, "RJ", "COMARCA INEXISTENTE") == ("", "sem_localizacao")


def test_cobertura_comarca_rj_na_amostra_real_conhecida():
    assert len(R.MUN_RJ) == 92
    assert R.ibge_da_comarca("RJ", "Nova Iguaçu") == "3303500" and R.ibge_da_comarca("RJ", "Nilópolis") == "3303203"
