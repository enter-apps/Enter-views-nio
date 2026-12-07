"""CEP → município via OpenCEP (Correios+IBGE), com cache permanente na tabela cep_municipio."""
import requests
from concurrent.futures import ThreadPoolExecutor
from .transform import UF_POR_PREFIXO


def _fetch(cep):
    for _ in range(3):
        try:
            r = requests.get(f"https://opencep.com/v1/{cep}", timeout=10)
            if r.status_code == 404:
                return (cep, None, None, UF_POR_PREFIXO.get(cep[0]), "nao_encontrado")
            if r.ok:
                j = r.json()
                return (cep, str(j.get("ibge") or ""), j.get("localidade"), j.get("uf"), "ok")
        except requests.RequestException:
            pass
    return (cep, None, None, UF_POR_PREFIXO.get(cep[0]), "erro")  # 'erro' é tentado de novo na próxima carga


def resolve(conn, ceps, workers=8, limite=3000):
    """Só consulta CEPs inéditos (ou com erro). Cargas seguintes quase nunca chamam a API."""
    ceps = {c for c in ceps if c}
    with conn.cursor() as cur:
        cur.execute("select cep from cep_municipio where status in ('ok','nao_encontrado')")
        prontos = {r[0] for r in cur.fetchall()}
        novos = sorted(ceps - prontos)[:limite]
        if novos:
            with ThreadPoolExecutor(workers) as ex:
                res = list(ex.map(_fetch, novos))
            cur.executemany("""insert into cep_municipio values (%s,%s,%s,%s,%s)
                               on conflict (cep) do update set ibge=excluded.ibge, municipio=excluded.municipio,
                               uf=excluded.uf, status=excluded.status""", res)
        cur.execute("select cep, ibge, municipio, uf from cep_municipio where cep = any(%s)", (sorted(ceps),))
        return {c: (i, m, u) for c, i, m, u in cur.fetchall()}
