import io, zipfile
import pytest
from etl import anatel, anatel_rules as R

BL_H = "Ano;Mês;Grupo Econômico;Empresa;CNPJ;Porte da Prestadora;UF;Município;Código IBGE Município;Faixa de Velocidade;Tecnologia;Meio de Acesso;Acessos"
TF_H = "Ano;Mês;Grupo Econômico;Empresa;CNPJ;Porte da Prestadora;UF;Município;Código IBGE Município;Tipo do Acesso;Acessos"
NIO, VIVO, EXCL = "53420564000140", "02558157000162", "03498897000113"


def zip_de(path, membros):
    with zipfile.ZipFile(path, "w") as z:
        for nome, linhas in membros.items():
            z.writestr(nome, "\r\n".join(linhas) + "\r\n")
    return str(path)


def bl_row(ym, cnpj, uf, ibge, mun, tec, meio, ac, emp="OI"):
    a, m = ym.split("-")
    return f"{a};{int(m)};G;{emp};{cnpj};Grande;{uf};{mun};{ibge};1Mbps;{tec};{meio};{ac}"


def tf_row(ym, cnpj, uf, ibge, mun, tipo, ac, emp="OI"):
    a, m = ym.split("-")
    return f"{a};{int(m)};G;{emp};{cnpj};Grande;{uf};{mun};{ibge};{tipo};{ac}"


@pytest.fixture
def zips(tmp_path):
    bl = zip_de(tmp_path / "bl.zip", {
        "Acessos_Banda_Larga_Fixa_2021.csv": [BL_H,
            bl_row("2021-03", NIO, "RJ", "3304557", "Rio de Janeiro", "ADSL2", "Fibra", 10),     # fibra vence ADSL
            bl_row("2021-03", NIO, "RJ", "3304557", "Rio de Janeiro", "ADSL2", "Cabo Metálico", 5),  # cobre
            bl_row("2021-03", NIO, "RJ", "3304557", "Rio de Janeiro", "Ethernet", "Cabo Metálico", 3),  # outros (não é por meio)
            bl_row("2021-03", NIO, "SP", "3550308", "São Paulo", "FTTH", "Fibra", 999),           # outra UF: fora
            bl_row("2021-03", EXCL, "RJ", "3304557", "Rio de Janeiro", "FTTH", "Fibra", 7, emp="VIVO")],
        "Acessos_Banda_Larga_Fixa_2021_Colunas.csv": ["lixo"],                                    # membro *_Colunas ignorado
        "Acessos_Banda_Larga_Fixa_Total.csv": ["lixo"],
    })
    tf = zip_de(tmp_path / "tf.zip", {
        "Acessos_Telefonia_Fixa_Concessionarias.csv": [TF_H,
            tf_row("2008-12", NIO, "RJ", "3301702", "Duque de Caxias", "Individual em Serviço", 100),
            tf_row("2008-12", NIO, "RJ", "3301702", "Duque de Caxias", "Em Serviço", 150),        # sobreposta: descarta
            tf_row("2008-12", NIO, "RJ", "3301702", "Duque de Caxias", "Instalado", 170),
            tf_row("2021-03", NIO, "RJ", "3301702", "Duque de Caxias", "", 20)],                  # coluna vazia: mantém
        "Acessos_Telefonia_Fixa_Autorizadas.csv": [TF_H,
            tf_row("2008-12", VIVO, "RJ", "", "", "", 55, emp="VIVO")],                           # sem município (R5)
    })
    return bl, tf


def test_buckets_e_tipo_acesso():
    assert R.bucket_internet("ADSL2", "Fibra") == "fibra"
    assert R.bucket_internet("ADSL2", "Cabo Metálico") == "cobre"
    assert R.bucket_internet("Ethernet", "Cabo Metálico") == "outros"
    assert R.stfc_conta("") and R.stfc_conta(None) and R.stfc_conta("Individual em Serviço")
    assert not R.stfc_conta("Em Serviço") and not R.stfc_conta("TUP")
    assert R.classificacao("3301702") == "Baixada" and R.classificacao("3304557") == "Fora da Baixada" and R.classificacao("") == "Sem município"


def test_ler_zips_e_visao_por_operadora(zips):
    fato, meta, mun, membros = R.ler_zips(*zips)
    assert set(membros) == {"Acessos_Banda_Larga_Fixa_2021.csv", "Acessos_Telefonia_Fixa_Autorizadas.csv", "Acessos_Telefonia_Fixa_Concessionarias.csv"}
    assert membros["Acessos_Banda_Larga_Fixa_2021.csv"]["linhas_rj"] == 4            # SP fora
    assert membros["Acessos_Telefonia_Fixa_Concessionarias.csv"]["linhas_descartadas_tipo_acesso"] == 2
    rows = {(r["operadora"], r["ano_mes"], r["cod_ibge"]): r for r in R.por_operadora(fato, mun)}
    rio = rows[("Nio", "2021-03", "3304557")]
    assert (rio["internet_fibra"], rio["internet_cobre"], rio["internet_outros"], rio["acessos_total"]) == (10, 5, 3, 18)
    dc = rows[("Nio", "2008-12", "3301702")]
    assert dc["telefonia_fixa"] == 100 and dc["classificacao"] == "Baixada"           # só "Individual em Serviço"
    assert rows[("Nio", "2021-03", "3301702")]["telefonia_fixa"] == 20
    sem = rows[("Vivo", "2008-12", "")]
    assert sem["classificacao"] == "Sem município" and sem["telefonia_fixa"] == 55    # R5: não some
    assert not any(k[0] == "Vivo" and k[2] == "3304557" for k in rows)                  # CNPJ excluído de propósito fora
    assert R.cnpjs_fora_do_mapa(fato, meta) == []                                       # excluído de propósito não alerta


def test_cnpj_novo_com_rotulo_gera_alerta(tmp_path):
    bl = zip_de(tmp_path / "b.zip", {"Acessos_Banda_Larga_Fixa_2025.csv": [BL_H, bl_row("2025-04", "11111111000111", "RJ", "3304557", "Rio de Janeiro", "FTTH", "Fibra", 1, emp="OI")]})
    tf = zip_de(tmp_path / "t.zip", {"Acessos_Telefonia_Fixa_Autorizadas.csv": [TF_H], "Acessos_Telefonia_Fixa_Concessionarias.csv": [TF_H]})
    fato, meta, mun, _ = R.ler_zips(bl, tf)
    assert R.cnpjs_fora_do_mapa(fato, meta) == ["11111111000111"]


def test_layout_mudou_aborta(tmp_path):
    bl = zip_de(tmp_path / "b.zip", {"Acessos_Banda_Larga_Fixa_2025.csv": [BL_H.replace("Tecnologia", "Tech")]})
    tf = zip_de(tmp_path / "t.zip", {"Acessos_Telefonia_Fixa_Autorizadas.csv": [TF_H]})
    with pytest.raises(RuntimeError, match="colunas ausentes"):
        R.ler_zips(bl, tf)


def test_validacao_bloqueia_dados_incompletos(zips):
    rows, fato, meta, membros, res = anatel.processa(*zips, {"bl": "x", "tf": "y"})
    assert R.falhas(res)                       # amostra mínima não tem 13 cidades da Baixada, 4 operadoras, meses contíguos...


def test_grava_faz_full_reload_numa_transacao():
    chamadas = []

    class Cp:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def write_row(s, r): chamadas.append(("row", r))

    class Cur:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def execute(s, sql, params=None): chamadas.append(("sql", sql.split()[0] + " " + sql.split()[1], params))
        def copy(s, sql): chamadas.append(("copy", sql)); return Cp()

    class Con:
        def cursor(s): return Cur()
        def commit(s): chamadas.append(("commit",))

    row = dict(operadora="Nio", ano_mes="2026-10", cod_ibge="3304557", municipio="Rio", classificacao="Fora da Baixada",
               acessos_total=3, telefonia_fixa=1, internet_fixa=2, internet_cobre=0, internet_fibra=2, internet_outros=0)
    info = {"bl": {"bytes": 1}, "tf": {"bytes": 2}, "hash": {"bl": "a", "tf": "b"}, "fora": [], "res": [("OK", "x", "")], "membros": {}}
    anatel.grava(Con(), 7, [row], info)
    tipos = [c[0] for c in chamadas]
    assert tipos[0] == "sql" and chamadas[0][1] == "delete from"           # apaga e recarrega...
    assert tipos[-1] == "commit" and tipos.count("commit") == 1            # ...tudo antes de UM commit
    assert ("row", ["Nio", "2026-10", "3304557", "Rio", "Fora da Baixada", 3, 1, 2, 0, 2, 0]) in chamadas
