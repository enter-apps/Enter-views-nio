"""Carga manual dos oficializados e dos dossiês (cópia do task-manager, por enquanto).
  python -m etl.ofensores_carga oficializados lista.csv   colunas: nome,oab,uf,documentado(sim/não, padrão sim),indicado_em,enviado_em,aceito_em,aceito_cnj,direto_em,retirado_em,observacao
  python -m etl.ofensores_carga lote manifesto.csv pasta_dos_pdfs   (vários de uma vez)
  python -m etl.ofensores_carga dossie <oab>-<UF> arquivo.pdf [--versao N] [--nota "..."] [--por email]
A chave do advogado segue o task-manager (oab:<número sem zeros>-<UF>)."""
import csv, os, sys, json
from . import common
from .ofensores_rules import oab_key


def _d(v):
    v = (v or "").strip()
    return v or None


def oficializados(path):
    app = common.app_conn()
    n = 0
    with app.cursor() as c, open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            num, uf = oab_key(r["oab"]), (r.get("uf") or "").strip().upper()
            if not num:
                raise SystemExit(f"OAB inválida: {r}")
            key = f"oab:{num}-{uf}" if uf else f"oab:{num}"
            c.execute("""insert into ofensores_oficializados (lawyer_key,nome,oabs,indicado_em,enviado_em,aceito_em,aceito_cnj,direto_em,retirado_em,observacao,documentado)
                         values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (lawyer_key) do update set nome=excluded.nome, oabs=excluded.oabs,
                         indicado_em=excluded.indicado_em, enviado_em=excluded.enviado_em, aceito_em=excluded.aceito_em, aceito_cnj=excluded.aceito_cnj,
                         direto_em=excluded.direto_em, retirado_em=excluded.retirado_em, observacao=excluded.observacao, documentado=excluded.documentado""",
                      (key, r["nome"].strip(), json.dumps([{"number": r["oab"].strip(), "uf": uf or None}]), _d(r.get("indicado_em")),
                       _d(r.get("enviado_em")), _d(r.get("aceito_em")), _d(r.get("aceito_cnj")), _d(r.get("direto_em")),
                       _d(r.get("retirado_em")), _d(r.get("observacao")),
                       (r.get("documentado") or "sim").strip().lower() not in ("não", "nao", "n", "0", "false")))
            n += 1
    app.commit()
    print(f"{n} oficializados gravados")


def dossie(chave, path, versao=None, nota=None, por=None):
    app = common.app_conn()
    num, _, uf = chave.partition("-")
    key = f"oab:{oab_key(num)}-{uf.upper()}" if uf else f"oab:{oab_key(num)}"
    data = open(path, "rb").read()
    with app.cursor() as c:
        c.execute("select 1 from ofensores_oficializados where lawyer_key=%s", (key,))
        if not c.fetchone():
            raise SystemExit(f"{key} não está em ofensores_oficializados: carregue a lista primeiro")
        if versao is None:
            c.execute("select coalesce(max(versao),0)+1 from ofensores_dossies where lawyer_key=%s", (key,))
            versao = c.fetchone()[0]
        c.execute("delete from ofensores_dossies where lawyer_key=%s and versao=%s", (key, versao))  # repetir a carga não duplica
        c.execute("""insert into ofensores_dossies (lawyer_key,versao,nota,arquivo_nome,arquivo_tamanho,arquivo,criado_por)
                     values (%s,%s,%s,%s,%s,%s,%s)""", (key, versao, nota, os.path.basename(path), len(data), data, por))
    app.commit()
    print(f"dossiê v{versao} de {key} gravado ({len(data)} bytes)")


def lote(manifesto, pasta):
    """manifesto.csv: arquivo,oab,uf,versao,nota (os arquivos ficam em <pasta>). Pode ser repetido sem duplicar."""
    with open(manifesto, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            uf = (r.get("uf") or "").strip().upper()
            dossie(f"{r['oab'].strip()}-{uf}" if uf else r["oab"].strip(), os.path.join(pasta, r["arquivo"]),
                   int(r["versao"]), (r.get("nota") or "").strip() or None)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda f: a[a.index(f) + 1] if f in a else None
    if a[:1] == ["oficializados"]:
        oficializados(a[1])
    elif a[:1] == ["lote"]:
        lote(a[1], a[2])
    elif a[:1] == ["dossie"]:
        dossie(a[1], a[2], int(opt("--versao")) if opt("--versao") else None, opt("--nota"), opt("--por"))
    else:
        raise SystemExit(__doc__)
