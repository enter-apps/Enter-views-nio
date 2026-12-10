"""Regras puras da carga mensal da Anatel (acessos STFC + banda larga fixa, UF=RJ). Sem banco, sem rede.

Regras (ver docs/anatel.md):
 R1 acesso é estoque (nunca somar meses); R2 operadora = lista de CNPJs; R3 STFC só "Individual em Serviço" quando
 `Tipo do Acesso` vem preenchido; R4 internet: fibra > cobre > outros; R5 telefonia sem município (2007-2013) vira
 cod_ibge="" / "Sem município" (nunca usar pandas groupby: descarta chave nula); R6 Baixada por código IBGE.
Só biblioteca padrão."""
import io, json, os, re, zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "anatel_operadoras.json"), encoding="utf-8"))
GOLD = json.load(open(os.path.join(HERE, "anatel_golden.json"), encoding="utf-8"))
CNPJ2OP = {c: op for op, v in CFG["operadoras"].items() for c in v["cnpjs"]}
BAIXADA = set(CFG["baixada_fluminense_ibge"])
COBRE = set(CFG["cobre_tecnologias"])
EXCLUIDOS = set(CFG.get("cnpjs_excluidos_de_proposito", []))
BL_MEMBER = re.compile(r"^Acessos_Banda_Larga_Fixa_(\d{4}(?:-\d{4})?)\.csv$")        # exclui *_Colunas, *_Total, Densidade*
TF_MEMBER = re.compile(r"^Acessos_Telefonia_Fixa_(Autorizadas|Concessionarias)\.csv$")
REQ_BL = {"Ano", "Mês", "Grupo Econômico", "Empresa", "CNPJ", "UF", "Município", "Código IBGE Município", "Tecnologia", "Meio de Acesso", "Acessos"}
REQ_TF = {"Ano", "Mês", "Grupo Econômico", "Empresa", "CNPJ", "UF", "Município", "Código IBGE Município", "Acessos"}
SEM_MUN = "(sem município informado)"
ROTULOS = ("OI", "VIVO", "TIM", "CLARO", "GVT", "NIO")
UF = "RJ"


def ano_mes(ano, mes):
    return f"{int(ano):04d}-{int(mes):02d}"


def bucket_internet(tecnologia, meio):
    """R4: a fibra vence (inclui ADSL/Ethernet transportados em fibra); depois cobre por tecnologia; o resto é 'outros'."""
    if meio == CFG["fibra_meio_de_acesso"]:
        return "fibra"
    return "cobre" if tecnologia in COBRE else "outros"


def stfc_conta(tipo_acesso):
    """R3: se Tipo do Acesso vier preenchido, só 'Individual em Serviço' conta (as demais categorias se sobrepõem)."""
    ta = (tipo_acesso or "").strip()
    return (not ta) or ta == CFG["stfc_tipo_acesso_valido"]


def classificacao(cod_ibge):
    if cod_ibge == "":
        return "Sem município"
    return "Baixada" if cod_ibge in BAIXADA else "Fora da Baixada"


def linhas_uf(zf, member, required, uf=UF):
    """Gera (dict, n_linha) só das linhas da UF. Pré-filtro por substring antes do split (velocidade)."""
    with zf.open(member) as raw:
        txt = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        header = txt.readline().rstrip("\r\n").split(";")
        faltam = required - set(header)
        if faltam:
            raise RuntimeError(f"{member}: colunas ausentes {sorted(faltam)} (layout da Anatel mudou; revisar a ETL)")
        i_uf = header.index("UF")
        sub = f";{uf};"
        n = 0
        for line in txt:
            n += 1
            if sub not in line:
                continue
            v = line.rstrip("\r\n").split(";")
            if len(v) != len(header) or v[i_uf] != uf:
                continue
            yield dict(zip(header, v)), n


def ler_zips(bl_zip, tf_zip):
    """Lê os dois zips em streaming. Devolve (fato, meta, mun, membros):
    fato[(ym, ibge, cnpj, servico, bucket)] = acessos; meta[cnpj] = (empresa, grupo); mun[ibge] = nome; membros = auditoria por arquivo."""
    fato, meta, mun, membros = defaultdict(int), {}, {}, {}
    with zipfile.ZipFile(bl_zip) as zf:
        for m in sorted(x for x in zf.namelist() if BL_MEMBER.match(x)):
            n_tot = n_rj = soma = 0
            for r, n in linhas_uf(zf, m, REQ_BL):
                ac = int(r["Acessos"])
                b = bucket_internet(r["Tecnologia"], r["Meio de Acesso"])
                fato[(ano_mes(r["Ano"], r["Mês"]), r["Código IBGE Município"], r["CNPJ"], "banda_larga", b)] += ac
                meta[r["CNPJ"]] = (r["Empresa"], r["Grupo Econômico"])
                mun[r["Código IBGE Município"]] = r["Município"]
                soma += ac; n_rj += 1; n_tot = n
            membros[m] = {"linhas_rj": n_rj, "soma_acessos_rj": soma}
    with zipfile.ZipFile(tf_zip) as zf:
        for m in sorted(x for x in zf.namelist() if TF_MEMBER.match(x)):
            n_rj = soma = desc = desc_ac = 0
            for r, n in linhas_uf(zf, m, REQ_TF):
                ac = int(r["Acessos"]); n_rj += 1
                if not stfc_conta(r.get("Tipo do Acesso")):
                    desc += 1; desc_ac += ac
                    continue
                soma += ac
                fato[(ano_mes(r["Ano"], r["Mês"]), r["Código IBGE Município"], r["CNPJ"], "stfc", "stfc")] += ac
                meta[r["CNPJ"]] = (r["Empresa"], r["Grupo Econômico"])
                mun[r["Código IBGE Município"]] = r["Município"]
            membros[m] = {"linhas_rj": n_rj, "soma_acessos_considerada": soma,
                          "linhas_descartadas_tipo_acesso": desc, "acessos_descartados_tipo_acesso": desc_ac}
    return fato, meta, mun, membros


def por_operadora(fato, mun):
    """Visão por (operadora, mês, município). Ausência de serviço = 0; a linha só existe se houver registro em algum."""
    op = defaultdict(lambda: {"stfc": 0, "cobre": 0, "fibra": 0, "outros": 0})
    for (ym, ib, cn, sv, bk), ac in fato.items():
        if cn in CNPJ2OP:
            op[(CNPJ2OP[cn], ym, ib)][bk] += ac
    out = []
    for (o, ym, ib), d in sorted(op.items()):
        it = d["cobre"] + d["fibra"] + d["outros"]
        out.append({"operadora": o, "ano_mes": ym, "cod_ibge": ib,
                    "municipio": SEM_MUN if ib == "" else mun[ib], "classificacao": classificacao(ib),
                    "acessos_total": d["stfc"] + it, "telefonia_fixa": d["stfc"], "internet_fixa": it,
                    "internet_cobre": d["cobre"], "internet_fibra": d["fibra"], "internet_outros": d["outros"]})
    return out


def cnpjs_fora_do_mapa(fato, meta):
    """CNPJs com rótulo de operadora que não estão no mapa nem na lista de excluídos de propósito (R2: decisão humana)."""
    return sorted({cn for (_, _, cn, _, _) in fato
                   if cn not in CNPJ2OP and cn not in EXCLUIDOS and meta[cn][0] in ROTULOS})


def _prox(m):
    y, mm = map(int, m.split("-"))
    return f"{y + mm // 12}-{mm % 12 + 1:02d}"


def validar(rows, fato, meta, membros, hashes=None, gold=GOLD):
    """Devolve [(nivel, teste, detalhe)] com nivel OK|WARN|FAIL. Qualquer FAIL bloqueia a carga (mantém a versão anterior)."""
    res = []
    rep = lambda lvl, nome, ok, det="": res.append(("OK" if ok else lvl, nome, det))
    meses = sorted({r["ano_mes"] for r in rows})
    rep("FAIL", "há dados", bool(rows))
    if not rows:
        return res
    ultimo = meses[-1]
    keys = [(r["operadora"], r["ano_mes"], r["cod_ibge"]) for r in rows]
    rep("FAIL", "chave única (operadora, mês, município)", len(keys) == len(set(keys)))
    rep("FAIL", "4 operadoras presentes", {r["operadora"] for r in rows} == set(CFG["operadoras"]))
    rep("FAIL", "classificação válida", {r["classificacao"] for r in rows} <= {"Baixada", "Fora da Baixada", "Sem município"})
    rep("FAIL", "códigos IBGE do RJ (33xxxxx) ou vazio",
        all(r["cod_ibge"] == "" or (r["cod_ibge"].startswith("33") and len(r["cod_ibge"]) == 7) for r in rows))
    rep("FAIL", "13 municípios da Baixada presentes",
        {r["cod_ibge"] for r in rows if r["classificacao"] == "Baixada"} == BAIXADA)
    n_mun = len({r["cod_ibge"] for r in rows if r["cod_ibge"]})
    rep("WARN", "92 municípios do RJ", n_mun == 92, str(n_mun))
    rep("FAIL", "total = telefonia + internet", all(r["acessos_total"] == r["telefonia_fixa"] + r["internet_fixa"] for r in rows))
    rep("FAIL", "internet = cobre + fibra + outros",
        all(r["internet_fixa"] == r["internet_cobre"] + r["internet_fibra"] + r["internet_outros"] for r in rows))
    rep("FAIL", "sem valores negativos", all(min(r["telefonia_fixa"], r["internet_cobre"], r["internet_fibra"], r["internet_outros"]) >= 0 for r in rows))
    # conciliação: soma da fato = soma auditada por arquivo-fonte
    bl = sum(v["soma_acessos_rj"] for k, v in membros.items() if "Banda_Larga" in k)
    tf = sum(v["soma_acessos_considerada"] for k, v in membros.items() if "Telefonia" in k)
    fb = sum(a for (_, _, _, s, _), a in fato.items() if s == "banda_larga")
    ft = sum(a for (_, _, _, s, _), a in fato.items() if s == "stfc")
    rep("FAIL", "soma da fato = soma dos arquivos (banda larga)", bl == fb, f"{bl} vs {fb}")
    rep("FAIL", "soma da fato = soma dos arquivos (STFC após filtro Tipo do Acesso)", tf == ft, f"{tf} vs {ft}")
    rep("FAIL", "layout dos membros esperado (>=12 BL + 2 STFC)",
        sum("Banda_Larga" in k for k in membros) >= 12 and sum("Telefonia" in k for k in membros) == 2)
    # cobertura temporal
    buracos, m = [], "2011-01"
    while m <= ultimo:
        if m not in meses:
            buracos.append(m)
        m = _prox(m)
    rep("FAIL", "meses contíguos de 2011-01 até o último", not buracos, str(buracos[:5]))
    rep("WARN", "último mês >= esperado pelo golden", ultimo >= gold["snapshot"]["ultimo_mes"], ultimo)
    bl_ant = {r["ano_mes"] for r in rows if r["internet_fixa"] > 0 and r["ano_mes"] < "2011-01"}
    rep("WARN", "banda larga 2007-2010 é trimestral", all(x[5:] in ("03", "06", "09", "12") for x in bl_ant))
    # regressão contra o golden (se o zip é idêntico, qualquer diferença é FAIL; senão a Anatel pode ter revisado o histórico)
    agg = defaultdict(lambda: defaultdict(int))
    for r in rows:
        k = f'{r["operadora"]}|{r["ano_mes"]}'
        if r["classificacao"] == "Sem município":
            agg[k]["telefonia_sem_municipio"] += r["telefonia_fixa"]; continue
        for c in ("telefonia_fixa", "internet_fixa", "internet_cobre", "internet_fibra", "internet_outros"):
            agg[k][c] += r[c]
        if r["classificacao"] == "Baixada":
            agg[k]["total_baixada"] += r["acessos_total"]
    mesmo = bool(hashes) and hashes.get("bl") == gold["snapshot"]["bl_zip_sha256"] and hashes.get("tf") == gold["snapshot"]["tf_zip_sha256"]
    for k, esp in gold["valores"].items():
        for c, v in esp.items():
            got = agg[k][c]
            if got == v:
                continue
            rel = abs(got - v) / v if v else 1
            rep("FAIL" if (mesmo or rel > 0.005) else "WARN", f"golden {k} {c}", False,
                f"esperado {v} obtido {got} ({rel:.2%}); {'mesmo zip' if mesmo else 'zip diferente: histórico pode ter sido revisado'}")
    # plausibilidade mês a mês
    serie = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r["classificacao"] != "Sem município":
            serie[r["operadora"]][r["ano_mes"]] += r["internet_fixa"]
    for op, s in serie.items():
        ms = [x for x in sorted(s) if x >= "2011-01"]
        salto = [(a, b) for a, b in zip(ms, ms[1:]) if s[a] and abs(s[b] - s[a]) / s[a] > 0.20]
        rep("WARN", f"{op}: internet sem salto > 20% entre meses consecutivos", not salto, str(salto[:4]))
    novos = cnpjs_fora_do_mapa(fato, meta)
    recentes = [c for c in novos if any(cn == c and ym >= meses[-3] for (ym, _, cn, _, _) in fato)]
    rep("WARN", "nenhum CNPJ novo com rótulo de operadora nos 3 últimos meses", not recentes, str(recentes))
    return res


def falhas(res):
    return [r for r in res if r[0] == "FAIL"]
