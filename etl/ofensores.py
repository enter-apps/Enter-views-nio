"""ETL de Advogados ofensores: replica as consultas e as regras do task-manager (features/advogados-ofensores).
Lê a réplica (somente leitura): base_elaw_nio (e-law), JAPI (advogados × casos, valor/autores/desfecho) e o volume do
advogado na base da Enter; aplica as regras de ofensores_rules e grava o snapshot (advogados com indício + série mensal).
Os oficializados e os dossiês são carga manual (ofensores_oficializados / ofensores_dossies). Uso: python -m etl.ofensores"""
import json, os, re, sys, time
import psycopg
from datetime import date
from . import config, common, sources, nomes_advogados as nomes
from .ofensores_rules import (casos_por_resultado, oab_key, lawyer_key_of, primary_oab, group_case_lawyers, cases_of_lawyer, lawyer_signals,
                              is_active_case, monthly_series, RULES, dismissal_trend, concentration, coauthor_ties, _uf)

NETWORK_MAX_NODES = 300  # como o task-manager (LAWYER_NETWORK_MAX_NODES)
SQL_DIR = os.path.join(os.path.dirname(__file__), "sql")


def _sql(name):
    s = open(os.path.join(SQL_DIR, name), encoding="utf-8").read()
    return s.replace("$1::uuid", "%(realm)s::uuid").replace("%", "%%").replace("%%(realm)s", "%(realm)s")


def _rows(cur, name, params=None, tentativas=4):
    """A réplica cancela consultas longas por conflito com a recuperação: desfaz a transação e tenta de novo (espera crescente)."""
    for i in range(tentativas):
        try:
            cur.execute(_sql(name), params)
            break
        except (psycopg.errors.SerializationFailure, psycopg.errors.QueryCanceled, psycopg.errors.OperationalError):
            if i == tentativas - 1:
                raise
            cur.connection.rollback()
            time.sleep(5 * (i + 1))
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def fetch_enter_volume(cur, pairs):
    """Volume do advogado em todos os clientes da Enter (lotes de 10; a réplica às vezes cancela: tenta de novo, depois segue sem)."""
    out, sql = {}, open(os.path.join(SQL_DIR, "ofensores-volume-enter.sql"), encoding="utf-8").read()
    sql = sql.replace("$1::text[]", "%(n)s::text[]").replace("$2::text[]", "%(u)s::text[]").replace("%", "%%")
    sql = sql.replace("%%(n)s", "%(n)s").replace("%%(u)s", "%(u)s")
    for i in range(0, len(pairs), 10):
        lote = pairs[i:i + 10]
        for tentativa in range(3):
            try:
                cur.execute(sql, {"n": [p[0] for p in lote], "u": [p[1] for p in lote]})
                for r in cur.fetchall():
                    out[(r[0], r[1])] = dict(total=r[2], d90=r[3], d30=r[4], d30_prev=r[5], clientes=r[6])
                break
            except Exception as e:  # conflito com recovery na réplica
                cur.connection.rollback()
                print(f"ofensores: lote {i // 10} tentativa {tentativa + 1} falhou: {str(e)[:80]}")
    return out


def data_valida(iso, today):
    """Data de distribuição do e-law só vale se não for futura; senão fica vazia e vale a da JAPI (que já tem prioridade)."""
    return iso if iso and iso <= today.isoformat() else None


def build(elaw, japi, japi_casos, volume_fn, today):
    autor = {r["cnj"]: r.get("autor") for r in elaw}
    sem_adv = {r["cnj"] for r in elaw if nomes.sem_advogado(r["advogado_adverso"])}  # e-law "NÃO HÁ"/vazio: vale mesmo se a JAPI trouxer nome
    facts_elaw = []
    for r in elaw:
        nome, oab_txt = nomes.limpar_nome(r["advogado_adverso"])
        if nomes.sem_advogado(nome) or nomes.excluido(nome) or nomes.mesmo_que_autor(nome, autor.get(r["cnj"])):
            continue
        oab = r["oab_advogado_adverso"] if oab_key(r["oab_advogado_adverso"]) else oab_txt
        facts_elaw.append(dict(cnj=r["cnj"], source="elaw", name=nome, distributed_on=data_valida(r["data_distribuicao"], today), uf=r["estado"],
                               comarca=r["comarca"], oabs=([{"number": oab, "uf": None}] if oab_key(oab) else [])))
    facts_japi = []
    for r in japi:
        nome = nomes.limpar_nome(r["advogado"])[0]
        if r["cnj"] in sem_adv and nomes.excluido(nome):
            continue  # e-law diz NÃO HÁ e a JAPI trouxe advogado da Nio/escritórios: mantém NÃO HÁ
        if nomes.excluido(nome) or nomes.mesmo_que_autor(nome, autor.get(r["cnj"])):
            continue
        facts_japi.append(dict(cnj=r["cnj"], source="japi", name=nome, distributed_on=r["data_distribuicao"], uf=r["estado"],
                               comarca=r["comarca"], oabs=json.loads(r["oabs"] or "[]")))
    groups = group_case_lawyers(facts_japi + facts_elaw)
    case_facts = {r["cnj"]: dict(claim=float(r["valor_causa"]) if r["valor_causa"] not in (None, "") else None,
                                 authors=json.loads(r["autores"] or "[]"), final=r["resultado_final"]) for r in japi_casos}
    status = {r["cnj"]: r["status"] for r in elaw}
    lawyers = {}
    for k, fs in groups.items():
        oabs, seen = [], set()
        for f in fs:
            for o in f["oabs"]:
                kk = (oab_key(o["number"]), _uf(o.get("uf")))
                if kk[0] and kk not in seen:
                    seen.add(kk); oabs.append({"number": o["number"], "uf": o.get("uf")})
        name = next((f["name"] for f in fs if f["source"] == "japi" and f.get("name")), None) or next((f["name"] for f in fs if f.get("name")), None)
        cases = cases_of_lawyer(fs)
        lawyers[k] = dict(key=k, name=name, oabs=oabs, cases=cases, primary=primary_oab(oabs))
    # volume na Enter só para quem tem caso nos últimos 90 dias e OAB com UF (como o loader do task-manager)
    d90 = date.fromordinal(today.toordinal() - 90).isoformat()
    pairs = sorted({(oab_key(l["primary"]["number"]), _uf(l["primary"].get("uf"))) for l in lawyers.values()
                    if l["primary"] and _uf(l["primary"].get("uf")) and oab_key(l["primary"]["number"])
                    and any(c["d"] and c["d"] > d90 for c in l["cases"])})
    vol = volume_fn(pairs) if pairs else {}
    result, ref = [], {}
    for k, l in lawyers.items():
        p = l["primary"]
        v = vol.get((oab_key(p["number"]), _uf(p.get("uf")))) if p else None
        ufs = [o.get("uf") for o in l["oabs"] if o.get("uf")]
        sig = lawyer_signals(l["cases"], case_facts, ufs, today, enter90=v["d90"] if v else None)
        ativos = sum(1 for c in l["cases"] if is_active_case(status.get(c["cnj"]), (case_facts.get(c["cnj"]) or {}).get("final")))
        # razões na virada do mês (mesmas regras, data de referência = dia 1): quem é possível hoje e não era é "recente"
        sig0 = lawyer_signals(l["cases"], case_facts, ufs, today.replace(day=1), enter90=v["d90"] if v else None)
        row = dict(lawyer_key=k, nome=l["name"], oabs=l["oabs"], oab_principal=oab_key(p["number"]) if p else None,
                   uf=_uf(p.get("uf")) if p else None, casos_total=len(l["cases"]), casos_ativos=ativos,
                   enter_casos_90d=v["d90"] if v else None, enter_clientes=v["clientes"] if v else None,
                   reasons_mes=sig0["reasons"], **sig)
        result.append(row)
        ref[k] = l
    return result, ref


def divergencias(elaw, japi):
    """Casos em que o advogado do e-law e o da JAPI não batem (a JAPI prevalece; o escritório deve ajustar o cadastro no e-law).
    Devolve {cnj: (nome_no_elaw, tipo)}. Tipos: 'sem_no_elaw' (e-law vazio/"NÃO HÁ"), 'nome_diferente' (outra pessoa) e
    'oab_diferente' (nome parecido, mas a OAB do e-law não é nenhuma das OABs da JAPI).
    Pela OAB: se o número do e-law é de um dos advogados da JAPI no caso, é a mesma pessoa, mesmo com o nome escrito diferente;
    se o nome é só parecido (não idêntico) e as duas OABs existem e não batem, é divergência (cobre "Bruno"/"Bruna Silva").
    Sem OAB num dos lados, vale a comparação branda do nome."""
    autor = {r["cnj"]: r.get("autor") for r in elaw}
    japi_adv = {}
    for r in japi:
        n = nomes.limpar_nome(r["advogado"])[0]
        if n and not nomes.excluido(n) and not nomes.mesmo_que_autor(n, autor.get(r["cnj"])):
            oabs = {oab_key(o.get("number")) for o in json.loads(r.get("oabs") or "[]")} - {None}
            japi_adv.setdefault(r["cnj"], []).append((n, oabs))
    out = {}
    for r in elaw:
        js = japi_adv.get(r["cnj"])
        if not js:
            continue
        if nomes.sem_advogado(r["advogado_adverso"]):
            out[r["cnj"]] = ("", "sem_no_elaw")
            continue
        igual, oab_dif = False, False
        for parte in re.split(r"[;/,|]", r["advogado_adverso"] or ""):
            n, oab_txt = nomes.limpar_nome(parte)
            if not n:
                continue
            eo = oab_key(r.get("oab_advogado_adverso")) or oab_key(oab_txt)
            for jn, jo in js:
                if nomes.normalizar(n) == nomes.normalizar(jn) or (eo and eo in jo):
                    igual = True
                elif nomes.nomes_parecidos(n, jn):
                    if eo and jo:
                        oab_dif = True
                    else:
                        igual = True
        if igual:
            continue
        nome = nomes.limpar_nome((r["advogado_adverso"] or ""))[0]
        out[r["cnj"]] = (nome, "oab_diferente" if oab_dif else "nome_diferente")
    return out


def build_extras(ref, elaw, japi_casos, today):
    """Desfecho em 1ª instância (JAPI): concentração do volume (10 maiores em casos ativos) e média móvel de improcedência/extinção
    (Nio inteira e por advogado). Só o realizado: sem desfecho ou sem data de decisão, o caso não entra."""
    status = {r["cnj"]: r["status"] for r in elaw}
    out = {r["cnj"]: ((r.get("resultado_primeira_instancia") or None), r.get("data_decisao"), r.get("resultado_final")) for r in japi_casos}
    first = lambda cnj: (out.get(cnj) or (None, None, None))[0]
    all_cnjs = set(status) | set(out)
    active = {c for c in all_cnjs if is_active_case(status.get(c), (out.get(c) or (None, None, None))[2])}
    conc = concentration(ref, active, first)
    facts = lambda cnjs: [dict(outcome=first(c), decided_on=(out.get(c) or (None, None, None))[1]) for c in cnjs]
    nio = dismissal_trend(facts(all_cnjs), today)
    per = {k: dismissal_trend(facts([c["cnj"] for c in l["cases"]]), today) for k, l in ref.items()}
    # rede: advogados com caso nos últimos 90 dias (os 300 maiores); ligações com 3+ processos em comum entre eles
    d90 = date.fromordinal(today.toordinal() - 90).isoformat()
    c90 = {k: len({c["cnj"] for c in l["cases"] if c["d"] and c["d"] > d90}) for k, l in ref.items()}
    ativos = sorted((k for k in ref if c90[k] > 0), key=lambda k: (-c90[k], k))
    shown = set(ativos[:NETWORK_MAX_NODES])
    p0 = lambda l: next(iter(l["oabs"]), None)
    nodes = [dict(key=k, name=ref[k]["name"], oab=(p0(ref[k]) or {}).get("number"), uf=(p0(ref[k]) or {}).get("uf"), cases90d=c90[k]) for k in ativos[:NETWORK_MAX_NODES]]
    edges = [e for e in coauthor_ties(ref) if e["a"] in shown and e["b"] in shown]
    rede = dict(nodes=nodes, edges=edges, hidden=max(0, len(ativos) - NETWORK_MAX_NODES))
    return conc, nio, per, rede


def so_elaw(elaw, japi, japi_casos):
    """Escopo e-law: só os casos da JAPI cujo CNJ está na base do e-law. Devolve (japi, japi_casos, cnjs_só_da_japi)."""
    no_elaw = {r["cnj"] for r in elaw}
    solo = {r["cnj"] for r in japi} - no_elaw
    return [r for r in japi if r["cnj"] in no_elaw], [r for r in japi_casos if r["cnj"] in no_elaw], solo


def calcular(cur, app, elaw, japi, japi_casos, irr_rows, today, volume_fn):
    """Calcula o snapshot de um escopo (e-law: só casos que estão no e-law; todos: JAPI inteira) sem gravar nada."""
    result, ref = build(elaw, japi, japi_casos, volume_fn, today)
    # irregularidades exibidas por advogado = achados do Superhuman nos processos dele (casos distintos por regra)
    por_cnj = {}
    for r_ in irr_rows:
        por_cnj.setdefault(r_["cnj"], set()).add(r_["regra"])
    for r_ in result:
        cont = {}
        for cs in ref[r_["lawyer_key"]]["cases"]:
            for regra in por_cnj.get(cs["cnj"], ()):
                cont.setdefault(regra, set()).add(cs["cnj"])
        antigas = r_["irregularidades"]
        r_["irregularidades"] = sorted((dict(kind="superhuman", label=k_, cases=len(v_)) for k_, v_ in cont.items()),
                                       key=lambda x: (-x["cases"], x["label"]))
        # 2 tipos de irregularidade (regras antigas + Superhuman, tipos distintos) já é alerta, por advogado
        reasons = [x for x in r_["reasons"] if x != "irregularities"]
        if len(antigas) + len(r_["irregularidades"]) >= RULES["irregularitiesMin"]:
            reasons.append("irregularities")
        r_["reasons"], r_["possible"] = reasons, bool(reasons)
        antes = [x for x in r_["reasons_mes"] if x != "irregularities"] + (["irregularities"] if "irregularities" in reasons else [])  # irregularidades não têm data: valem nos dois momentos
        r_["recente"] = bool(reasons) and not antes
    conc, nio_tend, tend_adv, rede = build_extras(ref, elaw, japi_casos, today)
    d90, d180 = (date.fromordinal(today.toordinal() - n).isoformat() for n in (90, 180))
    dist = {}
    for l in ref.values():
        for cs in l["cases"]:
            dist.setdefault(cs["cnj"], cs["d"])
    conc["totais"] = dict(carteira=len(result), possiveis=sum(1 for r in result if r["possible"]),
                          processos_90d=sum(1 for d in dist.values() if d and d > d90),
                          processos_90d_ant=sum(1 for d in dist.values() if d and d180 < d <= d90))
    with app.cursor() as c:
        c.execute("select lawyer_key, coalesce(aceito_em, direto_em), documentado from ofensores_oficializados")
        rows_of = c.fetchall()
        aceitos = {k: (a.isoformat() if a else None) for k, a, _ in rows_of}
        docs = {k for k, _, d in rows_of if d}
    # oficializados e quem se liga a eles entram na teia mesmo fora dos 300 de maior volume (com as ligações)
    ties_all = coauthor_ties(ref)
    nos = {n["key"] for n in rede["nodes"]}
    extra = {k for k in docs if k in ref} | {x for e in ties_all for x, y in ((e["a"], e["b"]), (e["b"], e["a"])) if y in docs and x in ref}
    d90s = date.fromordinal(date.today().toordinal() - 90).isoformat()
    for k in sorted(extra - nos):
        l = ref[k]
        o0 = next(iter(l["oabs"]), None) or {}
        rede["nodes"].append(dict(key=k, name=l["name"], oab=o0.get("number"), uf=o0.get("uf"),
                                  cases90d=len({c["cnj"] for c in l["cases"] if c["d"] and c["d"] > d90s})))
    nos = {n["key"] for n in rede["nodes"]}
    rede["edges"] = [e for e in ties_all if e["a"] in nos and e["b"] in nos]
    meta = {r["lawyer_key"]: dict(possible_now=r["possible"], accepted_on=aceitos.get(r["lawyer_key"]), documented=r["lawyer_key"] in docs) for r in result}
    for k, a in aceitos.items():
        meta.setdefault(k, dict(possible_now=False, accepted_on=a, documented=k in docs))
    cases = {}
    for k, l in ref.items():
        for cs in l["cases"]:
            cases.setdefault(cs["cnj"], dict(cnj=cs["cnj"], d=cs["d"], keys=[]))["keys"].append(k)
    serie = monthly_series(list(cases.values()), meta, today)
    keep = [r for r in result if r["possible"] or r["lawyer_key"] in aceitos]
    return dict(result=result, ref=ref, conc=conc, nio_tend=nio_tend, tend_adv=tend_adv, rede=rede, serie=serie, keep=keep,
                aceitos=aceitos, docs=docs, por_cnj=por_cnj, japi_casos=japi_casos, div=divergencias(elaw, japi))


def gravar(app, sfx, d, fora=None):
    """Grava o snapshot de um escopo nas tabelas ofensores_*{sfx} ('' = escopo e-law, '_todos' = JAPI inteira)."""
    result, ref, keep, aceitos, por_cnj, div = d["result"], d["ref"], d["keep"], d["aceitos"], d["por_cnj"], d["div"]
    fora = fora or {}
    with app.cursor() as c:
        c.execute(f"delete from ofensores_advogados{sfx}")
        c.executemany(f"""insert into ofensores_advogados{sfx} (lawyer_key,nome,oabs,oab_principal,uf,casos_total,casos_ativos,enter_casos_90d,
                         enter_clientes,kpis,irregularidades,motivos,possivel,tendencia,casos_fora_elaw,recente) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                      [(r["lawyer_key"], r["nome"], json.dumps(r["oabs"]), r["oab_principal"], r["uf"], r["casos_total"], r["casos_ativos"],
                        r["enter_casos_90d"], r["enter_clientes"], json.dumps(r["kpis"]), json.dumps(r["irregularidades"]),
                        json.dumps(r["reasons"]), r["possible"], json.dumps(d["tend_adv"].get(r["lawyer_key"])), fora.get(r["lawyer_key"], 0), r["recente"]) for r in keep])
        c.execute(f"delete from ofensores_concentracao{sfx}")
        c.execute(f"insert into ofensores_concentracao{sfx} (id, dados, tendencia_nio, rede) values (1, %s, %s, %s)",
                  (json.dumps(d["conc"]), json.dumps(d["nio_tend"]), json.dumps(d["rede"])))
        c.execute(f"delete from ofensores_casos_desfecho{sfx}")
        c.executemany(f"""insert into ofensores_casos_desfecho{sfx} (cnj,lawyer_keys,resultado,decidido_em,valor,trecho,tipo_decisao) values (%s,%s,%s,%s,%s,%s,%s)""",
                      [(x["cnj"], json.dumps(x["keys"]), x["outcome"], x["decided_on"], x["claim"], x["excerpt"], x["kind"])
                       for x in casos_por_resultado(ref, {r["lawyer_key"] for r in keep} | set(aceitos), d["japi_casos"])])
        c.execute(f"delete from ofensores_casos_advogado{sfx}")
        c.executemany(f"insert into ofensores_casos_advogado{sfx} (lawyer_key,cnj,distribuido_em,uf,irregularidades,elaw_advogado,divergencia) values (%s,%s,%s,%s,%s,%s,%s) on conflict do nothing",
                      [(k, cs["cnj"], cs["d"] or None, cs.get("uf"), json.dumps(sorted(por_cnj.get(cs["cnj"], ()))),
                        (div.get(cs["cnj"]) or (None, None))[0], (div.get(cs["cnj"]) or (None, None))[1])
                       for k in ({r["lawyer_key"] for r in keep} | set(aceitos)) if k in ref for cs in ref[k]["cases"]])
        c.execute(f"delete from ofensores_serie_mensal{sfx}")
        c.executemany(f"insert into ofensores_serie_mensal{sfx} (mes,documentado,possivel,demais,total,advogados_documentados,advogados) values (%s,%s,%s,%s,%s,%s,%s)",
                      [(p["month"], p["documentado"], p["possivel"], p["demais"], p["total"], p["advogados_documentados"], json.dumps(p["advogados"])) for p in d["serie"]])


def main(force=False):
    app = common.app_conn()
    run_id = common.start(app, "ofensores")
    try:
        today = date.today()
        realm = {"realm": config.JAPI_NIO_REALM_ID}
        with sources.connect() as src, src.cursor() as cur:
            cur.execute("select max(data_input) from ai_deployment.base_elaw_nio")
            # r7 = série de advogados por mês; r9 = exclusões da defesa + divergência e-law × JAPI; r12 = anel "recente"; r11 = escopo e-law (casos só da JAPI ficam fora; a Enter liga de volta)
            version = f"{cur.fetchone()[0]}|{today.isoformat()}|r12"
            if not force and common.last_version(app, "ofensores") == version:
                common.skip(app, run_id, version); print("ofensores: sem carga nova"); return
            elaw = _rows(cur, "ofensores-casos.sql")
            japi = _rows(cur, "ofensores-japi.sql", realm)
            japi_casos = _rows(cur, "ofensores-japi-casos.sql", realm)
            irr_rows = _rows(cur, "ofensores-irregularidades.sql")
            if not elaw and not japi:
                raise RuntimeError("Origem devolveu 0 casos: carga abortada para não apagar o snapshot")
            memo = {}
            def volume(pairs):  # os dois escopos pedem quase os mesmos pares: consulta só os que faltam
                falta = [p for p in pairs if p not in memo]
                if falta:
                    memo.update(fetch_enter_volume(cur, falta))
                return {p: memo[p] for p in pairs if p in memo}
            japi_e, japi_casos_e, solo = so_elaw(elaw, japi, japi_casos)
            print(f"ofensores: {len(solo)} casos só na JAPI (fora do escopo e-law)", flush=True)
            esc = calcular(cur, app, elaw, japi_e, japi_casos_e, irr_rows, today, volume)
            tod = calcular(cur, app, elaw, japi, japi_casos, irr_rows, today, volume)
        # por advogado: quantos casos o escopo e-law deixou de contar (diferença para o escopo 'todos')
        tot = {r["lawyer_key"]: r["casos_total"] for r in tod["result"]}
        fora = {r["lawyer_key"]: max(0, tot.get(r["lawyer_key"], 0) - r["casos_total"]) for r in esc["result"]}
        esc["conc"]["fora_elaw"] = tod["conc"]["fora_elaw"] = dict(casos=len(solo), advogados=sum(1 for v in fora.values() if v > 0))
        gravar(app, "", esc, fora)
        gravar(app, "_todos", tod)
        result, keep = esc["result"], esc["keep"]
        _t = {}
        for _, tp in esc["div"].values():
            _t[tp] = _t.get(tp, 0) + 1
        print(f"ofensores: divergências e-law × JAPI: {len(esc['div'])} {_t}", flush=True)
        common.ok(app, run_id, version, len(result), len(keep), 0)
        print(f"ofensores ok: {len(result)} advogados (escopo e-law; {len(tod['result'])} em todos), {len(keep)} com indício/oficializados")
    except Exception:
        common.fail(app, run_id); raise


if __name__ == "__main__":
    main(force="--force" in sys.argv)
