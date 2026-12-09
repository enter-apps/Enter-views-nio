"""Teia 2 (Mercado telecom): regras puras. Advogados da parte autora ligados às operadoras (réu), com a Nio no centro.
Adaptado do pipeline de litigância de massa de outra indústria (bancos): ligação advogado ↔ instituição, peso = processos distintos
(count distinct case_number), identidade do advogado pela OAB (+UF), nomes tratados por etl/nomes_advogados.py.
Só advogados que já aparecem na Nio entram (o foco é a Nio; a rede mostra onde eles também atuam)."""
import math
import re
from datetime import date
from . import nomes_advogados as nomes
from .ofensores_rules import oab_key, name_key

OPERADORAS = ["nio", "claro", "vivo", "tim"]
ROTULOS = dict(nio="Nio", claro="Claro", vivo="Vivo", tim="TIM")
# Padrões do nome do réu em monitoring.case_party (POSIX, sem distinção de caixa), validados contra os nomes reais (09/12/2026):
# "CLARO S A/S.A/S/A/SA", "TELEFONICA BRASIL S.A (VIVO)", "TIM S/A / TIM CELULAR S.A.", "CLIENT CO SERVICOS DE REDE NORDESTE S.A." (Nio).
PADROES = dict(
    claro=r"^claro s[ ./]*a([^a-z]|$)",
    vivo=r"^telef[oô]nica brasil",
    tim=r"^tim (s[ ./]*a([^a-z]|$)|celular|brasil|sul)",
    nio=r"^client co servicos de rede",
)
LADOS_AUTOR = ("AUTOR", "REQUERENTE", "EXEQUENTE", "APELANTE", "AGRAVANTE", "RECORRENTE", "EMBARGANTE", "PROMOVENTE", "RECLAMANTE", "DEMANDANTE")
CFG = dict(janela_meses=12, min_casos_mercado=10)


def operadora_do_nome(nome):
    n = (nome or "").strip()
    for op in ("nio", "claro", "vivo", "tim"):
        if re.search(PADROES[op], n, re.I):
            return op
    return None


def meses_da_janela(hoje: date, n=None):
    """Meses (AAAA-MM) da janela móvel, do mais antigo ao corrente."""
    n = n or CFG["janela_meses"]
    y, m = hoje.year, hoje.month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def limites_do_mes(mes):
    y, m = int(mes[:4]), int(mes[5:])
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y:04d}-{m:02d}-01", f"{ny:04d}-{nm:02d}-01"


def chave_advogado(oab, uf, cpf, nome, nio_por_numero):
    """Chave igual à da Visão 1 (oab:<número>-<UF>); sem UF, usa a única UF conhecida na Nio para esse número."""
    num = oab_key(oab)
    uf = (uf or "").strip().upper() or None
    if num:
        if uf:
            return f"oab:{num}-{uf}"
        cands = nio_por_numero.get(num, [])
        return cands[0] if len(cands) == 1 else f"oab:{num}"
    cpf_d = re.sub(r"\D", "", cpf or "").lstrip("0")
    if cpf_d:
        return f"cpf:{cpf_d}"
    nk = name_key(nome)
    return f"n:{nk}" if nk else None


def somar_mercado(linhas, nio_keys):
    """linhas: [{op, nome, oab, uf, cpf, casos}] (casos já distintos dentro do mês). Devolve {chave: {op: casos}}, só para advogados
    da Nio (chave presente em nio_keys) e fora da lista de exclusão. Um caso cai em um único mês (data de distribuição)."""
    nio_por_numero = {}
    for k in nio_keys:
        m = re.match(r"oab:(\d+)(?:-[A-Z]{2})?$", k)
        if m:
            nio_por_numero.setdefault(m.group(1), []).append(k)
    out = {}
    for r in linhas:
        nome = nomes.limpar_nome(r.get("nome"))[0]
        if nomes.excluido(nome) or nomes.sem_advogado(nome) and not oab_key(r.get("oab")):
            continue
        k = chave_advogado(r.get("oab"), r.get("uf"), r.get("cpf"), nome, nio_por_numero)
        if k not in nio_keys:
            continue
        d = out.setdefault(k, {})
        d[r["op"]] = d.get(r["op"], 0) + int(r["casos"])
    return out


def _h(s):
    h = 2166136261
    for ch in str(s):
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def _log_size(v, lo, hi, a, b):
    if hi <= lo:
        return round((a + b) / 2, 2)
    r = (math.log1p(v) - math.log1p(lo)) / (math.log1p(hi) - math.log1p(lo))
    return round(a + max(0.0, min(1.0, r)) * (b - a), 2)


# Posições normalizadas (0-1): Nio no centro, as outras três em triângulo ao redor.
POS_OP = dict(nio=(0.5, 0.52), claro=(0.5, 0.12), vivo=(0.88, 0.80), tim=(0.12, 0.80))
GOLDEN = math.pi * (3 - math.sqrt(5))


def montar_grafo(nio_lawyers, mercado, hoje: date, cfg=CFG, progresso=None):
    """nio_lawyers: [{key, nome, oab, uf, casos_nio, tipo}] (casos_nio = casos da Nio na mesma janela). mercado: {chave: {op: casos}}."""
    nos, arestas = [], []
    tot = {op: 0 for op in OPERADORAS}
    cnt = {op: 0 for op in OPERADORAS}
    lawyers = []
    for l in nio_lawyers:
        casos = {"nio": int(l.get("casos_nio") or 0)}
        for op, n in (mercado.get(l["key"]) or {}).items():
            if op != "nio" and n >= cfg["min_casos_mercado"]:
                casos[op] = n
        if casos["nio"] <= 0:
            continue
        lawyers.append((l, casos))
    for l, casos in lawyers:
        for op, n in casos.items():
            tot[op] += n
            cnt[op] += 1
    maxc = max([sum(c.values()) for _, c in lawyers] or [1])
    minc = min([sum(c.values()) for _, c in lawyers] or [0])
    for idx, (l, casos) in enumerate(sorted(lawyers, key=lambda x: (-sum(x[1].values()), x[0]["key"]))):
        outros = {op: n for op, n in casos.items() if op != "nio"}
        tw = sum(outros.values())
        share = tw / (tw + casos["nio"]) if tw else 0.0
        cx = sum(POS_OP[op][0] * n for op, n in outros.items()) / tw if tw else POS_OP["nio"][0]
        cy = sum(POS_OP[op][1] * n for op, n in outros.items()) / tw if tw else POS_OP["nio"][1]
        t = share * 0.82
        bx = POS_OP["nio"][0] + (cx - POS_OP["nio"][0]) * t
        by = POS_OP["nio"][1] + (cy - POS_OP["nio"][1]) * t
        ang = (_h(l["key"]) % 360) * math.pi / 180 + idx * GOLDEN
        rad = 0.05 + 0.10 * ((_h(l["key"] + "r") % 1000) / 1000) ** 0.7 + (0.06 if not outros else 0.0)
        px = min(0.97, max(0.03, bx + math.cos(ang) * rad))
        py = min(0.95, max(0.05, by + math.sin(ang) * rad * 1.25))
        nos.append(dict(id=f"adv:{l['key']}", tipo="advogado", key=l["key"], nome=l.get("nome"), oab=l.get("oab"), uf=l.get("uf"),
                        perfil=l.get("tipo") or "outro", casos=casos, operadoras=sorted(casos, key=lambda o: -casos[o]),
                        px=round(px, 5), py=round(py, 5), size=_log_size(sum(casos.values()), minc, maxc, 4, 11)))
        for op, n in casos.items():
            arestas.append(dict(s=f"adv:{l['key']}", t=f"op:{op}", w=n))
    mx = max(tot.values() or [1]) or 1
    for op in OPERADORAS:
        nos.append(dict(id=f"op:{op}", tipo="operadora", op=op, nome=ROTULOS[op], casos=tot[op], advogados=cnt[op],
                        px=POS_OP[op][0], py=POS_OP[op][1], size=_log_size(tot[op], 0, mx, 20, 30)))
    meses = meses_da_janela(hoje, cfg["janela_meses"])
    return dict(janela=dict(inicio=limites_do_mes(meses[0])[0], fim=hoje.isoformat(), meses=len(meses)), nos=nos, arestas=arestas,
                limiar=dict(min_casos_mercado=cfg["min_casos_mercado"]), progresso=progresso or {})
