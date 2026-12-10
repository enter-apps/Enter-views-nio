"""ETL mensal da Anatel: acessos de telefonia fixa (STFC) e banda larga fixa (SCM) do RJ por operadora/município/mês.
A Anatel republica os dois .zip uma vez por mês (sem API; o histórico pode ser revisado), então:
  1. HEAD nos dois zips; se Last-Modified/ETag não mudaram desde a última carga ok, pula (sem baixar ~1,2 GB);
  2. baixa para pasta temporária (SHA-256 no caminho), lê em streaming só UF=RJ (nunca extrai os ~9 GB);
  3. valida (etl/anatel_rules.validar): qualquer FAIL bloqueia e a versão anterior continua no ar;
  4. recarrega a tabela inteira em UMA transação (histórico revisado = full reload, sem incremental).
Uso:  python -m etl.anatel [--force]            (cron mensal)
      python -m etl.anatel --bl bl.zip --tf tf.zip [--dry]   (zips locais; --dry valida e não grava)"""
import argparse, hashlib, json, os, shutil, sys, tempfile, urllib.request
from . import common
from . import anatel_rules as R

URL = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/{}.zip"
NOMES = {"bl": "acessos_banda_larga_fixa", "tf": "acessos_telefonia_fixa"}
UA = {"User-Agent": "Mozilla/5.0"}
COLS = ["operadora", "ano_mes", "cod_ibge", "municipio", "classificacao", "acessos_total", "telefonia_fixa",
        "internet_fixa", "internet_cobre", "internet_fibra", "internet_outros"]


def head(kind):
    req = urllib.request.Request(URL.format(NOMES[kind]), method="HEAD", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return {"last_modified": r.headers.get("Last-Modified"), "etag": r.headers.get("ETag"),
                "bytes": int(r.headers.get("Content-Length") or 0)}


def versao(h):
    return "|".join(f"{k}={h[k]['last_modified']}#{h[k]['etag']}" for k in ("bl", "tf"))


def baixa(kind, dest):
    """Streaming para disco calculando o SHA-256 junto. Falha se o tamanho não bater com o Content-Length."""
    req = urllib.request.Request(URL.format(NOMES[kind]), headers=UA)
    h, n = hashlib.sha256(), 0
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
        esperado = int(r.headers.get("Content-Length") or 0)
        while b := r.read(1 << 20):
            f.write(b); h.update(b); n += len(b)
    if esperado and n != esperado:
        raise RuntimeError(f"{kind}: download incompleto ({n} de {esperado} bytes)")
    return h.hexdigest(), n


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def processa(bl, tf, hashes):
    fato, meta, mun, membros = R.ler_zips(bl, tf)
    rows = R.por_operadora(fato, mun)
    res = R.validar(rows, fato, meta, membros, hashes)
    return rows, fato, meta, membros, res


def grava(app, run_id, rows, info):
    """Full reload atômico: quem lê vê a versão antiga até o commit (MVCC)."""
    with app.cursor() as c:
        c.execute("delete from anatel_acessos")
        with c.copy(f"copy anatel_acessos ({','.join(COLS)}) from stdin") as cp:
            for r in rows:
                cp.write_row([r[k] for k in COLS])
        c.execute("""insert into anatel_cargas (run_id, bl_last_modified, bl_etag, bl_sha256, bl_bytes, tf_last_modified, tf_etag, tf_sha256, tf_bytes,
                       ultimo_mes, linhas, cnpjs_fora_do_mapa, validacao, membros)
                     values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                  (run_id, info["bl"].get("last_modified"), info["bl"].get("etag"), info["hash"]["bl"], info["bl"].get("bytes"),
                   info["tf"].get("last_modified"), info["tf"].get("etag"), info["hash"]["tf"], info["tf"].get("bytes"),
                   max(r["ano_mes"] for r in rows), len(rows), json.dumps(info["fora"]),
                   json.dumps([list(x) for x in info["res"] if x[0] != "OK"], ensure_ascii=False), json.dumps(info["membros"])))
    app.commit()


def main(force=False, bl=None, tf=None, dry=False):
    app = None if dry else common.app_conn()
    run_id = None if dry else common.start(app, "anatel")
    tmp = None
    try:
        info = {}
        if bl and tf:
            info["bl"], info["tf"] = {"bytes": os.path.getsize(bl)}, {"bytes": os.path.getsize(tf)}
            info["hash"] = {"bl": sha256(bl), "tf": sha256(tf)}
            version = f"local:{info['hash']['bl'][:12]}:{info['hash']['tf'][:12]}"
        else:
            hd = {k: head(k) for k in NOMES}
            version = versao(hd)
            if not dry and not force and common.last_version(app, "anatel") == version:
                common.skip(app, run_id, version); print("anatel: sem publicação nova"); return
            tmp = tempfile.mkdtemp(prefix="anatel-")
            bl, tf = os.path.join(tmp, "bl.zip"), os.path.join(tmp, "tf.zip")
            info["hash"] = {}
            for k, p in (("bl", bl), ("tf", tf)):
                info["hash"][k], n = baixa(k, p)
                hd[k]["bytes"] = n
            info["bl"], info["tf"] = hd["bl"], hd["tf"]
        rows, fato, meta, membros, res = processa(bl, tf, info["hash"])
        info.update(res=res, membros=membros, fora=R.cnpjs_fora_do_mapa(fato, meta))
        for nivel, nome, det in res:
            if nivel != "OK":
                print(f"  {nivel}: {nome} {det}")
        falhou = R.falhas(res)
        if falhou:
            raise RuntimeError("validação FAIL (versão anterior mantida): " + "; ".join(f"{n} {d}" for _, n, d in falhou)[:1500])
        if dry:
            print(f"anatel (dry): ok, {len(rows)} linhas, último mês {max(r['ano_mes'] for r in rows)}"); return
        grava(app, run_id, rows, info)
        common.ok(app, run_id, version, len(rows), len(rows), 0)
        print(f"anatel ok: {len(rows)} linhas, último mês {max(r['ano_mes'] for r in rows)}, "
              f"{sum(1 for x in res if x[0]=='WARN')} avisos, CNPJs fora do mapa: {info['fora'] or 'nenhum'}")
    except Exception:
        if not dry:
            common.fail(app, run_id)
        raise
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true"); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--bl"); ap.add_argument("--tf")
    a = ap.parse_args()
    if bool(a.bl) != bool(a.tf):
        ap.error("informe --bl e --tf juntos")
    main(force=a.force, bl=a.bl, tf=a.tf, dry=a.dry)
