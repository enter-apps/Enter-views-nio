"""Regras de Advogados ofensores, portadas do task-manager (packages/domain/src/offending-lawyer: oab.ts, indicators.ts,
rules.ts, case-facts.ts, strategy.ts). Mesmas regras e mesmos limites padrão; só muda a linguagem."""
import re
import unicodedata
from datetime import date, timedelta

# Limites padrão (DEFAULT_INDICATION_RULES do task-manager).
RULES = dict(enterCases90dMin=90, nioCases90dMin=15, casesPerAuthorMin=2, growth30dPct=30, growth30dMinCases=5,
             irregularitiesMin=2, fractioningMinCases=3, outsideUfMinCases=2, peakGrowthPct=100, peakMinCases=5,
             processes90dHighlightPct=30)
BRAZIL_UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
ELAW_CLOSED = {"Encerrado", "AEncerrar"}


def oab_key(raw):
    d = re.sub(r"\D", "", raw or "").lstrip("0")
    return d or None


def name_key(raw):
    s = unicodedata.normalize("NFD", raw or "")
    s = re.sub(r"[̀-ͯ]", "", s).lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return None if s in ("", "nao ha", "nao informado") else s


def names_compatible(a, b):
    ka, kb = name_key(a), name_key(b)
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    pa, pb = ka.split(" "), kb.split(" ")
    return len(pa) > 1 and len(pb) > 1 and pa[0] == pb[0] and pa[-1] == pb[-1]


def _uf(raw):
    u = (raw or "").strip().upper()
    return u if u in BRAZIL_UFS else None


def _suplementar(o):
    return bool(re.search(r"[a-z]", o["number"], re.I))


def primary_oab(oabs):
    valid = [o for o in oabs if oab_key(o["number"])]
    for o in valid:
        if not _suplementar(o) and _uf(o.get("uf")):
            return o
    for o in valid:
        if not _suplementar(o):
            return o
    return valid[0] if valid else None


def lawyer_key_of(f):
    o = primary_oab(f["oabs"])
    num = oab_key(o["number"]) if o else None
    uf = _uf(o.get("uf")) if o else None
    if num and uf:
        return f"oab:{num}-{uf}"
    if num:
        return f"oab:{num}"
    nk = name_key(f.get("name"))
    return f"n:{nk}" if nk else None


def group_case_lawyers(facts):
    """facts: dicts {cnj, source('japi'|'elaw'), name, oabs, distributed_on, uf, comarca}. Devolve {chave: [fatos]}."""
    groups = {}
    by_number = {}
    for f in facts:
        if f["source"] != "japi":
            continue
        k = lawyer_key_of(f)
        if not k:
            continue
        groups.setdefault(k, []).append(f)
        for o in f["oabs"]:
            n = oab_key(o["number"])
            if n:
                by_number.setdefault(n, {})[k] = f.get("name")
    for f in facts:
        if f["source"] == "japi":
            continue
        own = lawyer_key_of(f)
        if not own:
            continue
        p = primary_oab(f["oabs"])
        num = oab_key(p["number"]) if p else None
        cands = [k for k, nm in by_number.get(num, {}).items() if names_compatible(f.get("name"), nm)] if num else []
        groups.setdefault(cands[0] if len(cands) == 1 else own, []).append(f)
    return groups


def cases_of_lawyer(facts):
    by = {}
    for f in sorted(facts, key=lambda x: 0 if x["source"] == "japi" else 1):
        cur = by.get(f["cnj"], {"cnj": f["cnj"], "d": None, "uf": None, "comarca": None})
        by[f["cnj"]] = {"cnj": f["cnj"], "d": cur["d"] or f.get("distributed_on"), "uf": cur["uf"] or _uf(f.get("uf")),
                        "comarca": cur["comarca"] or f.get("comarca")}
    return list(by.values())


def change_pct(cur, prev):
    return None if prev <= 0 else round((cur - prev) / prev * 100)


def _growth_passes(last, prev, pct, min_cases):
    if last < min_cases:
        return False
    g = change_pct(last, prev)
    return last > 0 if g is None else g >= pct


def lawyer_signals(cases, facts, oab_ufs, today: date, enter90=None, rules=RULES):
    """cases: cases_of_lawyer; facts: {cnj: {claim, authors}}; devolve kpis, irregularidades, razões e possível."""
    iso = lambda d: d.isoformat()
    d30, d60, d90, d180 = (iso(today - timedelta(days=n)) for n in (30, 60, 90, 180))
    t = iso(today)
    last90 = prev90 = last30 = prev30 = 0
    vl, vp = [0, 0.0], [0, 0.0]
    by_author, with_author = {}, 0
    ufs = {u.upper() for u in oab_ufs}
    outside, outside_ufs = 0, set()
    for c in cases:
        f = facts.get(c["cnj"]) or {}
        authors = set(f.get("authors") or [])
        if authors:
            with_author += 1
        for a in authors:
            by_author[a] = by_author.get(a, 0) + 1
        if ufs and c["uf"] and c["uf"] not in ufs:
            outside += 1
            outside_ufs.add(c["uf"])
        d = c["d"]
        if not d or d > t:
            continue
        claim = f.get("claim")
        if d > d90:
            last90 += 1
            if claim is not None:
                vl[0] += 1; vl[1] += claim
        elif d > d180:
            prev90 += 1
            if claim is not None:
                vp[0] += 1; vp[1] += claim
        if d > d30:
            last30 += 1
        elif d > d60:
            prev30 += 1
    avg_l = vl[1] / vl[0] if vl[0] else None
    avg_p = vp[1] / vp[0] if vp[0] else None
    dist = len(by_author)
    per_author = round(with_author / dist * 10) / 10 if dist else None
    kpis = dict(processes=dict(last90d=last90, prev90d=prev90, changePct=change_pct(last90, prev90)),
                avgClaim=dict(last90d=avg_l, prev90d=avg_p, changePct=change_pct(avg_l, avg_p) if avg_l is not None and avg_p is not None else None),
                sumClaim=dict(last90d=vl[1], prev90d=vp[1], changePct=change_pct(vl[1], vp[1])),
                casesPerAuthor=per_author, distinctAuthors=dist, authorsWithMultiple=sum(1 for n in by_author.values() if n > 1),
                last30d=last30, prev30d=prev30, growth30dPct=change_pct(last30, prev30))
    irr = []
    fr = [a for a, n in by_author.items() if n >= rules["fractioningMinCases"]]
    if fr:
        s = set(fr)
        irr.append(dict(kind="fractioning", cases=sum(1 for c in cases if s & set((facts.get(c["cnj"]) or {}).get("authors") or [])), detail=len(fr)))
    if outside >= rules["outsideUfMinCases"]:
        irr.append(dict(kind="outside_uf", cases=outside, detail=len(outside_ufs)))
    if _growth_passes(last30, prev30, rules["peakGrowthPct"], rules["peakMinCases"]):
        irr.append(dict(kind="peak", cases=last30, detail=kpis["growth30dPct"]))
    order = ["fractioning", "outside_uf", "peak"]
    irr.sort(key=lambda x: (-x["cases"], order.index(x["kind"])))
    reasons = []
    # volume: acima de 90 na Enter OU acima de 15 na Nio, nos 90 dias. Casos por autor é só indicador (não é regra).
    if enter90 is not None and enter90 > rules["enterCases90dMin"]:
        reasons.append("enter_volume")
    if last90 > rules["nioCases90dMin"]:
        reasons.append("nio_volume")
    if _growth_passes(last30, prev30, rules["growth30dPct"], rules["growth30dMinCases"]):
        reasons.append("growth_30d")
    if len(irr) >= rules["irregularitiesMin"]:
        reasons.append("irregularities")
    return dict(kpis=kpis, irregularidades=irr, reasons=reasons, possible=bool(reasons))


def is_active_case(elaw_status, final_outcome=None):
    s = (elaw_status or "").strip()
    if s:
        return s not in ELAW_CLOSED
    return not final_outcome


def monthly_series(cases, lawyers, today: date, months=12):
    """cases: [{cnj, d, keys}]; lawyers: {chave: {possible_now, accepted_on}}. Um ponto por mês (caso conta 1x, na categoria mais forte)."""
    def prev(m):
        y, mo = map(int, m.split("-"))
        return f"{y-1}-12" if mo == 1 else f"{y}-{mo-1:02d}"
    ms = [today.isoformat()[:7]]
    while len(ms) < months:
        ms.insert(0, prev(ms[0]))
    pts = {m: dict(month=m, documentado=0, possivel=0, demais=0, total=0, advogados_documentados=0) for m in ms}
    adv_mes = {m: set() for m in ms}  # advogados distintos com processo distribuído no mês
    last = lambda m: (date(int(m[:4]) + (int(m[5:]) == 12), int(m[5:]) % 12 + 1, 1) - timedelta(days=1)).isoformat()
    seen = set()
    for c in cases:
        d = c["d"]
        if not d or d > today.isoformat() or c["cnj"] in seen:
            continue
        p = pts.get(d[:7])
        if not p:
            continue
        seen.add(c["cnj"])
        end = last(p["month"])
        adv_mes[p["month"]].update(k for k in c["keys"] if k in lawyers)
        ls = [lawyers[k] for k in c["keys"] if k in lawyers]
        if any(l["accepted_on"] and l["accepted_on"] <= end for l in ls):
            p["documentado"] += 1
        elif any(l["possible_now"] or l["accepted_on"] or l.get("documented") for l in ls):
            p["possivel"] += 1
        else:
            p["demais"] += 1
        p["total"] += 1
    acc = [l["accepted_on"] for l in lawyers.values() if l["accepted_on"]]
    for p in pts.values():
        end = last(p["month"])
        p["advogados_documentados"] = sum(1 for a in acc if a <= end)
        # advogados do mês, cada um na categoria mais forte (mesma regra dos processos)
        a = dict(documentado=0, possivel=0, demais=0)
        for k in adv_mes[p["month"]]:
            l = lawyers[k]
            if l["accepted_on"] and l["accepted_on"] <= end:
                a["documentado"] += 1
            elif l["possible_now"] or l["accepted_on"] or l.get("documented"):
                a["possivel"] += 1
            else:
                a["demais"] += 1
        a["total"] = a["documentado"] + a["possivel"] + a["demais"]
        p["advogados"] = a
    return [pts[m] for m in ms]


# ── Desfechos em 1ª instância (cópia de dismissalTrend e da concentração do task-manager) ──
DISMISSAL = ("improcedente", "extincao_sem_resolucao")


def _add_days(iso, n):
    return (date.fromisoformat(iso) + timedelta(days=n)).isoformat()


def dismissal_trend(facts, today, points=52, window=90):
    """facts: [{outcome, decided_on}] (só 1ª instância). Um ponto por semana, 52 semanas; cada um olha os 90 dias anteriores.
    Base = casos com sentença e data de decisão (nunca os ativos); decisão futura ou sem data não entra."""
    t = today.isoformat() if hasattr(today, "isoformat") else today
    decided = [f for f in facts if f.get("decided_on") and f.get("outcome") and f["decided_on"] <= t]
    out = []
    for i in range(points):
        on = _add_days(t, -7 * (points - 1 - i))
        frm = _add_days(on, -window)
        win = [f for f in decided if frm < f["decided_on"] <= on]
        d = sum(1 for f in win if f["outcome"] == "improcedente")
        e = sum(1 for f in win if f["outcome"] == "extincao_sem_resolucao")
        n = len(win)
        out.append(dict(on=on, decided=n, dismissed=d, extinguished=e,
                        dismissed_pct=round(d / n * 1000) / 10 if n else None,
                        extinguished_pct=round(e / n * 1000) / 10 if n else None))
    return out


def concentration(lawyers, active_cnjs, outcome_of, limit=10, target_pct=50.0):
    """lawyers: {chave: {name, oabs, cases:[{cnj}]}}; active_cnjs: set; outcome_of(cnj) -> 1ª instância ou None.
    Os advogados com mais casos ativos na Nio; % sobre os ativos da Nio e acumulado (coautoria não conta duas vezes)."""
    pct = lambda n, tot: round(n / tot * 1000) / 10 if tot else 0
    ranked = []
    for k, l in lawyers.items():
        ac = [c["cnj"] for c in l["cases"] if c["cnj"] in active_cnjs]
        if ac:
            ranked.append((k, l, ac))
    ranked.sort(key=lambda x: (-len(x[2]), x[0]))
    union, rows = set(), []
    for k, l, ac in ranked:
        if len(rows) >= limit and active_cnjs and len(union) / len(active_cnjs) * 100 >= target_pct:
            break
        union.update(ac)
        outs = [o for o in (outcome_of(c["cnj"]) for c in l["cases"]) if o]
        e = sum(1 for o in outs if o == "extincao_sem_resolucao")
        d = sum(1 for o in outs if o == "improcedente")
        rows.append(dict(lawyer_key=k, nome=l.get("name"), oabs=l.get("oabs") or [], ativos=len(ac), encerrados=len(l["cases"]) - len(ac),
                         pct=pct(len(ac), len(active_cnjs)), pct_acum=pct(len(union), len(active_cnjs)), casos_acum=len(union),
                         com_sentenca=len(outs), extintos=e, improcedentes=d,
                         extintos_pct=pct(e, len(outs)) if outs else None, improcedentes_pct=pct(d, len(outs)) if outs else None))
    return dict(rows=rows, ativos_ofensores=len(union), ativos_nio=len(active_cnjs), pct=pct(len(union), len(active_cnjs)) if active_cnjs else None)


# ── Rede de coautoria (coauthorship.ts): pares com 3+ processos em comum; forte = 5+ e 20%+ dos casos de cada um ──
COAUTHOR_MIN_SHARED, COAUTHOR_STRONG_SHARED, COAUTHOR_STRONG_SHARE = 3, 5, 0.2


def coauthor_ties(lawyers, min_shared=COAUTHOR_MIN_SHARED):
    """lawyers: {chave: {cases:[{cnj}]}}. Devolve [{a,b,shared,strong}] ordenado por processos em comum."""
    keys_by_cnj, cases_of = {}, {}
    for k, l in lawyers.items():
        cnjs = {c["cnj"] for c in l["cases"]}
        cases_of[k] = len(cnjs)
        for c in cnjs:
            keys_by_cnj.setdefault(c, set()).add(k)
    shared = {}
    for ks in keys_by_cnj.values():
        if len(ks) < 2:
            continue
        lst = sorted(ks)
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                shared[(lst[i], lst[j])] = shared.get((lst[i], lst[j]), 0) + 1
    out = []
    for (a, b), n in shared.items():
        if n < min_shared:
            continue
        strong = n >= COAUTHOR_STRONG_SHARED and n >= COAUTHOR_STRONG_SHARE * cases_of[a] and n >= COAUTHOR_STRONG_SHARE * cases_of[b]
        out.append(dict(a=a, b=b, shared=n, strong=strong))
    out.sort(key=lambda e: (-e["shared"], e["a"], e["b"]))
    return out


# ── Casos por resultado da sentença (tabela "Casos improcedentes e extintos" do task-manager, ampliada) ──
OUTCOMES = ("procedente", "parcialmente_procedente", "improcedente", "extincao_sem_resolucao", "homologacao_de_acordo")


def casos_por_resultado(ref, keys, japi_casos):
    """Um item por CNJ com desfecho em 1ª instância, dos advogados em `keys`. Só o realizado. O trecho da decisão só vem na extração
    para improcedente e extinção (como no task-manager); nos demais resultados fica nulo."""
    jc = {r["cnj"]: r for r in japi_casos}
    by_cnj = {}
    for k in keys:
        for cs in (ref.get(k) or {}).get("cases", []):
            by_cnj.setdefault(cs["cnj"], []).append(k)
    rows = []
    for cnj, ks in by_cnj.items():
        j = jc.get(cnj)
        o = ((j or {}).get("resultado_primeira_instancia") or "").strip().lower()
        if o not in OUTCOMES:
            continue
        v = j.get("valor_causa")
        rows.append(dict(cnj=cnj, keys=sorted(set(ks)), outcome=o, decided_on=j.get("data_decisao") or None,
                         claim=float(v) if v not in (None, "") else None, kind=j.get("tipo_decisao") or None,
                         excerpt=((j.get("trecho") or "").strip() or None) if o in DISMISSAL else None))
    rows.sort(key=lambda r: (r["decided_on"] is None, "" if r["decided_on"] is None else _neg(r["decided_on"]), r["cnj"]))
    return rows


def _neg(iso):
    return "".join(str(9 - int(c)) if c.isdigit() else c for c in iso)  # data decrescente com sort ascendente
