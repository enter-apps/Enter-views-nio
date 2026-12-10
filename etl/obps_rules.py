"""Regras puras do custo por região (OBPS = Obrigações de Pagar). Sem banco.
Custo = `Total Geral` (já atualizado: principal, juros, correção, honorários, multas) por obrigação, somado por processo.
Garantia (depósito para recurso) não é custo definitivo: fica fora do custo e aparece à parte. Acordo é separado de condenação.
Localização: 1) município do CEP (entradas_snapshot) 2) comarca do processo, normalizada para município do RJ 3) sem localização."""
import json, os, re, unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MUN_RJ = json.load(open(os.path.join(HERE, "rj_municipios.json"), encoding="utf-8"))   # ibge -> nome (da Anatel)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


NOME2IBGE = {norm(n): c for c, n in MUN_RJ.items()}
# grafias que a Anatel e o eLaw escrevem diferente
NOME2IBGE.update({norm("Parati"): NOME2IBGE.get(norm("Paraty"), ""), norm("Trajano de Morais"): NOME2IBGE.get(norm("Trajano de Moraes"), "")})
# regionais/foros da capital e de São Gonçalo aparecem como "comarca" no eLaw
_RIO, _SG = NOME2IBGE.get(norm("Rio de Janeiro"), ""), NOME2IBGE.get(norm("São Gonçalo"), "")
for _n in ("Capital", "Barra da Tijuca", "Bangu", "Campo Grande", "Jacarepaguá", "Meier", "Méier", "Regional da Pavuna", "Santa Cruz", "Leopoldina"):
    NOME2IBGE[norm(_n)] = _RIO
NOME2IBGE[norm("Alcântara")] = _SG
NOME2IBGE = {k: v for k, v in NOME2IBGE.items() if v}

GRUPO = {"Condenação": "condenacao", "Condenação + Multa": "condenacao", "Multa": "condenacao", "Complemento": "condenacao",
         "Custas": "condenacao", "Incontroverso": "condenacao", "Acordo": "acordo", "Garantia": "garantia"}


def grupo(tipo_pagamento):
    return GRUPO.get((tipo_pagamento or "").strip(), "condenacao")


def ibge_da_comarca(uf, comarca):
    """Comarca do RJ → código IBGE do município com o mesmo nome; '' se não casar (ex.: comarca regional ou fora do RJ)."""
    if (uf or "").strip().upper() != "RJ":
        return ""
    return NOME2IBGE.get(norm(comarca), "")


def localiza(cep_ibge, uf, comarca):
    """Devolve (cod_ibge, origem): cep | comarca | sem_localizacao."""
    if cep_ibge:
        return cep_ibge, "cep"
    ib = ibge_da_comarca(uf, comarca)
    return (ib, "comarca") if ib else ("", "sem_localizacao")


def duas_oticas(cep_ibge, uf, comarca):
    """As duas óticas ficam separadas, nunca misturadas num só número:
    cep     = onde o cliente mora (só casos da base Enter com CEP válido);
    comarca = onde o processo tramita (todos os casos do RJ cuja comarca vira município).
    Cada ótica tem a própria cobertura; '' = não localizado naquela ótica."""
    return {"ibge_cep": cep_ibge or "", "ibge_comarca": ibge_da_comarca(uf, comarca)}


def agrega_por_processo(obrigacoes):
    """obrigacoes: dicts {cnj, uf, comarca, tipo_pagamento, total_geral, status_obrigacao}. Soma por processo e grupo."""
    por = defaultdict(lambda: {"condenacao": 0.0, "acordo": 0.0, "garantia": 0.0, "em_aberto": 0.0, "n_obrigacoes": 0})
    info = {}
    for o in obrigacoes:
        c = o["cnj"]
        p = por[c]
        v = float(o["total_geral"] or 0)
        p[grupo(o["tipo_pagamento"])] += v
        p["n_obrigacoes"] += 1
        if (o.get("status_obrigacao") or "") != "Encerrada" and grupo(o["tipo_pagamento"]) != "garantia":
            p["em_aberto"] += v
        info.setdefault(c, (o.get("uf"), o.get("comarca")))
    return {c: {**p, "uf": info[c][0], "comarca": info[c][1]} for c, p in por.items()}
