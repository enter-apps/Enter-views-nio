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
