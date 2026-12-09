"""ETL da Teia 2 (Mercado telecom): python -m etl.teia [--force]. Busca, por operadora (Claro, Vivo, TIM) e mês, os casos dos advogados da
Nio no monitoring, guarda em teia_chunks (só o que falta, com orçamento de tempo por rodada) e monta o grafo em teia_grafo.
A Nio vem da própria base (ofensores_*), não do monitoring. Uma rodada que não termina continua na próxima: nada é refeito."""
import json, os, sys, time
from datetime import date
import psycopg
from . import config, common, sources
from .teia_rules import (CFG, OPERADORAS, PADROES, meses_da_janela, limites_do_mes, somar_mercado, montar_grafo)

SQL = open(os.path.join(os.path.dirname(__file__), "sql", "teia-mercado.sql"), encoding="utf-8").read()
MERCADO = [o for o in OPERADORAS if o != "nio"]
BUDGET_S = int(os.environ.get("TEIA_BUDGET_S", "480"))
MIN_DIAS = 7          # bisseção para aqui; abaixo disso a janela falhou de vez (fica sem o período e aparece no progresso)
ATUALIZA_MESES = 2    # os 2 últimos meses são refeitos a cada rodada diária (distribuições novas); os mais antigos ficam


def _consulta(cur, op, ini, fim, oabs, tentativas=3):
    for i in range(tentativas):
        try:
            cur.execute(SQL, dict(padrao=PADROES[op], inicio=ini, fim=fim, oabs=list(oabs)))
            cols = [d.name for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]
        except (psycopg.errors.QueryCanceled, psycopg.errors.SerializationFailure, psycopg.errors.OperationalError):
            cur.connection.rollback()
            if i == tentativas - 1:
                raise
            time.sleep(5 * (i + 1))


def buscar_periodo(cur, op, ini, fim, oabs, prazo):
    """Devolve [(ini, fim, linhas)] cobrindo [ini, fim); bisseciona quando a janela estoura, até MIN_DIAS. Respeita o prazo (epoch)."""
    try:
        return [(ini, fim, _consulta(cur, op, ini, fim, oabs))]
    except (psycopg.errors.QueryCanceled, psycopg.errors.SerializationFailure, psycopg.errors.OperationalError):
        d0, d1 = date.fromisoformat(ini), date.fromisoformat(fim)
        dias = (d1 - d0).days
        if dias <= MIN_DIAS or time.time() > prazo:
            return []
        meio = date.fromordinal(d0.toordinal() + dias // 2).isoformat()
        return buscar_periodo(cur, op, ini, meio, oabs, prazo) + buscar_periodo(cur, op, meio, fim, oabs, prazo)


def ler_nio(app, hoje):
    """Advogados da Nio que entram na teia (os da aba Ofensores: possíveis, documentados e oficializados) e seus casos na janela."""
    meses = meses_da_janela(hoje)
    inicio = limites_do_mes(meses[0])[0]
    with app.cursor() as c:
        c.execute("select lawyer_key, documentado from ofensores_oficializados")
        docs = {k: d for k, d in c.fetchall()}
        c.execute("""select a.lawyer_key, a.nome, a.oab_principal, a.uf, a.possivel,
                            (select count(*) from ofensores_casos_advogado x where x.lawyer_key = a.lawyer_key and x.distribuido_em >= %s)
                     from ofensores_advogados a""", (inicio,))
        rows = c.fetchall()
    out = []
    for k, nome, oab, uf, possivel, n in rows:
        tipo = "documentado" if docs.get(k) else ("possivel" if possivel else "oficializado" if k in docs else "outro")
        out.append(dict(key=k, nome=nome, oab=oab, uf=uf, casos_nio=int(n), tipo=tipo))
    return out


def carregar_chunks(app, inicio):
    with app.cursor() as c:
        c.execute("select op, inicio, fim, cobertos, linhas, gerado_em from teia_chunks where fim > %s", (inicio,))
        return {(op, i.isoformat(), f.isoformat()): dict(cobertos=set(cob), linhas=lin, gerado_em=g) for op, i, f, cob, lin, g in c.fetchall()}


def salvar_chunk(app, op, ini, fim, cobertos, linhas):
    with app.cursor() as c:
        c.execute("""insert into teia_chunks (op, inicio, fim, cobertos, linhas, gerado_em) values (%s,%s,%s,%s,%s,now())
                     on conflict (op, inicio, fim) do update set cobertos = excluded.cobertos, linhas = excluded.linhas, gerado_em = now()""",
                  (op, ini, fim, sorted(cobertos), json.dumps(linhas, default=str)))
    app.commit()


def tolerancia(oabs):
    """Quantas OABs podem faltar num período sem refazê-lo agora. A lista de ofensores muda a cada carga; sem isso,
    uma OAB nova invalidaria os 36 períodos (cada um custa minutos) e o preenchimento nunca terminaria."""
    return max(3, int(len(oabs) * 0.03))


def planejar(hoje, oabs, chunks, atualiza=ATUALIZA_MESES, tol=None):
    """Fila de (op, mês, OABs a consultar). Prioridade 0: período sem dados ou desatualizado; 1: faltam mais OABs que a
    tolerância; 2: faltam poucas OABs (só quando o resto está pronto). Dentro de cada prioridade, mais recentes primeiro."""
    tol = tolerancia(oabs) if tol is None else tol
    meses = meses_da_janela(hoje)
    fila = []
    for idx, mes in enumerate(reversed(meses)):
        ini, fim = limites_do_mes(mes)
        for op in MERCADO:
            ch = chunks.get((op, ini, fim))
            falta = set(oabs) - (ch["cobertos"] if ch else set())
            velho = (not ch) or (time.time() - ch["gerado_em"].timestamp()) >= 20 * 3600
            if idx < atualiza and velho:
                fila.append((0, len(fila), op, ini, fim, set(oabs), ch))
            elif not ch:
                fila.append((0, len(fila), op, ini, fim, set(oabs), ch))
            elif falta:
                fila.append((1 if len(falta) > tol else 2, len(fila), op, ini, fim, falta, ch))
    fila.sort(key=lambda x: (x[0], x[1]))
    return [(op, ini, fim, falta, ch) for _, _, op, ini, fim, falta, ch in fila]


def progresso(hoje, oabs, chunks, tol=None):
    tol = tolerancia(oabs) if tol is None else tol
    meses = meses_da_janela(hoje)
    total, feitos = len(meses) * len(MERCADO), 0
    for mes in meses:
        ini, fim = limites_do_mes(mes)
        for op in MERCADO:
            ch = chunks.get((op, ini, fim))
            if ch and len(set(oabs) - ch["cobertos"]) <= tol:
                feitos += 1
    return dict(periodos=total, completos=feitos, completo=feitos == total)


def main(force=False):
    app = common.app_conn()
    with app.cursor() as c:
        c.execute(open(os.path.join(os.path.dirname(__file__), "..", "db", "schema.sql"), encoding="utf-8").read())
    app.commit()
    run_id = common.start(app, "teia")
    try:
        hoje = date.today()
        nio = ler_nio(app, hoje)
        if not nio:
            raise RuntimeError("Sem advogados da aba Ofensores: rode a ETL de ofensores antes")
        oabs = sorted({k.split(":")[1].split("-")[0] for l in nio for k in [l["key"]] if k.startswith("oab:")})
        inicio = limites_do_mes(meses_da_janela(hoje)[0])[0]
        chunks = carregar_chunks(app, inicio)
        prazo = time.time() + BUDGET_S
        feitos = 0
        with sources.connect() as src, src.cursor() as cur:
            for op, ini, fim, faltam, ch in planejar(hoje, oabs, chunks):
                if time.time() > prazo:
                    break
                partes = buscar_periodo(cur, op, ini, fim, faltam, prazo)
                if not partes:
                    continue
                if len(partes) == 1 and partes[0][0] == ini and partes[0][1] == fim:
                    linhas = partes[0][2]
                    base = [] if (ch is None or faltam == set(oabs)) else ch["linhas"]
                    salvar_chunk(app, op, ini, fim, (ch["cobertos"] if ch and base else set()) | faltam, base + linhas)
                    with app.cursor() as c:   # o mês inteiro voltou a caber: os pedaços de uma bisseção anterior sairiam em dobro
                        c.execute("delete from teia_chunks where op=%s and inicio>=%s and fim<=%s and not (inicio=%s and fim=%s)", (op, ini, fim, ini, fim))
                    app.commit()
                else:   # janela bisseccionada: guarda cada pedaço como um período próprio (a soma por mês continua correta)
                    for pi, pf, linhas in partes:
                        salvar_chunk(app, op, pi, pf, set(faltam), linhas)
                feitos += 1
        chunks = carregar_chunks(app, inicio)
        linhas = [dict(l, op=op) for (op, _, _), ch in chunks.items() for l in ch["linhas"]]
        mercado = somar_mercado(linhas, {l["key"] for l in nio})
        grafo = montar_grafo(nio, mercado, hoje, progresso=progresso(hoje, oabs, chunks))
        with app.cursor() as c:
            c.execute("""insert into teia_grafo (id, grafo, gerado_em) values (1, %s, now())
                         on conflict (id) do update set grafo = excluded.grafo, gerado_em = now()""", (json.dumps(grafo),))
        common.ok(app, run_id, f"teia|{hoje.isoformat()}", len(grafo["nos"]), feitos, 0)
        print(f"teia ok: {len(grafo['nos'])} nós, {len(grafo['arestas'])} arestas, {feitos} períodos buscados, progresso {grafo['progresso']}")
    except Exception:
        common.fail(app, run_id); raise


if __name__ == "__main__":
    main(force="--force" in sys.argv)
