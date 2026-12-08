"""Regras puras (sem I/O) do snapshot de Entradas. Cobertas por tests/."""
import hashlib, json, re, unicodedata
from . import config

REGIAO_UF = {
    **dict.fromkeys(["AC","AM","AP","PA","RO","RR","TO"], "Norte"),
    **dict.fromkeys(["AL","BA","CE","MA","PB","PE","PI","RN","SE"], "Nordeste"),
    **dict.fromkeys(["DF","GO","MT","MS"], "Centro-Oeste"),
    **dict.fromkeys(["ES","MG","RJ","SP"], "Sudeste"),
    **dict.fromkeys(["PR","RS","SC"], "Sul"),
}
# Fallback: UF pelo 1º dígito do CEP (aproximação, usada só se a API não resolver)
UF_POR_PREFIXO = {"0": "SP", "1": "SP", "2": "RJ", "3": "MG", "4": "BA", "5": "PE",
                  "6": "CE", "7": "DF", "8": "PR", "9": "RS"}


def norm(s):
    """Maiúsculas, sem acento e espaços colapsados."""
    if s is None:
        return ""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


_PART = {"de", "da", "do", "das", "dos", "e"}


def titulo_nome(nome):
    """Capitaliza nome de pessoa: 'LUIZ ALFREDO DE CARVALHO' -> 'Luiz Alfredo de Carvalho'."""
    palavras = re.sub(r"\s+", " ", str(nome)).strip().lower().split(" ")
    return " ".join(w if (i and w in _PART) else "-".join(x.capitalize() for x in w.split("-")) for i, w in enumerate(palavras))


def canon_juizes(nomes):
    """Mapa nome original -> nome canônico. Agrupa por forma sem acento/caixa/espaço; entre as variantes escolhe a que
    tem mais acentos (e, no empate, a mais frequente) e a escreve em Title Case. Assim 'PATRICIA ...' e 'Patrícia ...' viram um só."""
    from collections import Counter
    cont = Counter(n for n in nomes if n and str(n).strip())
    grupos = {}
    for n, c in cont.items():
        grupos.setdefault(norm(n), []).append((n, c))
    out = {}
    for variantes in grupos.values():
        acentos = lambda n: sum(1 for ch in unicodedata.normalize("NFD", n) if unicodedata.category(ch) == "Mn")
        melhor = max(variantes, key=lambda v: (acentos(v[0]), v[1]))[0]
        canon = titulo_nome(melhor)
        for n, _ in variantes:
            out[n] = canon
    return out


def _verdadeiro(v):
    if isinstance(v, dict):          # formato do extrator: {"value": ..., "source": {...}}
        v = v.get("value")
    if isinstance(v, (int, float)) and not isinstance(v, bool):   # campos de valor (dano_material_simples, em R$): > 0 = há pedido
        return v > 0
    return v is True or (isinstance(v, str) and v.strip().lower() in ("true", "sim", "1"))


def mascara(conteudo, campos):
    """campos: {bit: nome do campo}. Liga o bit quando o campo do extrator é verdadeiro."""
    m = 0
    for bit, campo in campos.items():
        if campo and _verdadeiro((conteudo or {}).get(campo)):
            m |= 1 << bit
    return m


def _valor(v):
    return v.get("value") if isinstance(v, dict) else v


def alegacoes_subobjetos(conteudo):
    """Do extrator nio_subobjetos: (alegacao_mask, sob_mask, area_risco). None se o documento não é só a petição inicial
    (autos misturados: capa, andamentos) ou se não há extração: aí a coluna fica sem informação, nunca com 0 falso."""
    if not conteudo or conteudo.get("estritamente_peticao_inicial") is not True:
        return None
    alg = 0
    for a in conteudo.get("alegacao") or []:
        alg |= config.ALEGACAO_BIT.get(_valor(a) if not isinstance(a, str) else a, 0)
    sob, ix = 0, {v: i for i, v in enumerate(config.SUBOBJETOS)}
    for s in conteudo.get("subobjetos") or []:
        k = _valor(s.get("valor")) if isinstance(s, dict) else s
        if k in ix:
            sob |= 1 << ix[k]
    return alg, sob, bool(sob >> ix[config.SUBOBJETO_RISCO] & 1)


def trecho_risco(conteudo, limite=1200):
    """Trecho da petição inicial sobre área de risco (subobjeto area-de-risco do nio_subobjetos), com espaços normalizados.
    None se o documento não é só a petição ou se o extrator não trouxe trecho para esse subobjeto."""
    if not conteudo or conteudo.get("estritamente_peticao_inicial") is not True:
        return None
    t = " ".join(str(conteudo.get("trecho_risco") or "").split())
    if not t:
        return None
    return t if len(t) <= limite else t[:limite].rsplit(" ", 1)[0] + "…"


def eh_elegivel(tipo_encerramento, orgao):
    """Remove só: tipo FALHA/RECURSO ou órgão contendo PROCON. Status atual vale."""
    if norm(tipo_encerramento) in config.TIPOS_NAO_ELEGIVEIS:
        return False
    if config.ORGAO_NAO_ELEGIVEL_CONTEM in norm(orgao):
        return False
    return True


def risco_codigo(subsidios, autor):
    """n=sem risco, s=só subsídios, a=só autor, b=ambos."""
    if subsidios and autor:
        return "b"
    if subsidios:
        return "s"
    if autor:
        return "a"
    return "n"


def causa_atual(subs):
    """subs: lista de (causa_real, data_disponibilizacao 'dd/mm/yyyy' ou ISO). Pega a mais recente."""
    def key(item):
        d = (item[1] or "").strip()
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", d)
        if m:
            return f"{m[3]}-{m[2]}-{m[1]}"
        return d[:10]
    validos = [s for s in subs if s[0]]
    return max(validos, key=key)[0] if validos else None


def subsidios_alegam_risco(subs):
    return any(norm(c) in config.CAUSAS_RISCO for c, _ in subs if c)


CEP_RE = re.compile(r"\b(\d{5})-?(\d{3})\b")


def extrai_cep(endereco_completo):
    m = CEP_RE.search(endereco_completo or "")
    return m[1] + m[2] if m else None


def parse_valor(v):
    if v is None or str(v).strip() == "":
        return None
    s = re.sub(r"[^\d,.\-]", "", str(v))
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def regiao_de(uf):
    return REGIAO_UF.get((uf or "").upper())


def row_hash(row: dict) -> str:
    row = {k: v for k, v in row.items() if k not in ("carga_em", "row_hash")}
    return hashlib.sha1(json.dumps(row, sort_keys=True, default=str).encode()).hexdigest()
