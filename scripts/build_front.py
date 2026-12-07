"""Gera app/static a partir do export do Claude Design (Main.dc.html): template, componente e motor de renderização.
Uso: python scripts/build_front.py /caminho/Main.dc.html
O motor (dc-shim.js) roda o mesmo template e a mesma lógica do artefato; só os dados mudam (API real no lugar da simulação)."""
import re, sys, pathlib

src = pathlib.Path(sys.argv[1]).read_text()
out = pathlib.Path(__file__).resolve().parent.parent / "app" / "static"
here = pathlib.Path(__file__).resolve().parent

h0 = src.find("<helmet>"); h1 = src.find("</helmet>")
css = re.search(r"<style>(.*?)</style>", src[h0:h1], re.S).group(1)
s0 = src.find('<script type="text/x-dc"'); s0 = src.find(">", s0) + 1; s1 = src.rfind("</script>")
script = src[s0:s1]
tpl = src[h1 + len("</helmet>"):s0 - len('<script type="text/x-dc" data-dc-script data-props=\'{"$preview":{"width":1440,"height":2640}}\'>')]
tpl = tpl[:tpl.rfind("</x-dc>")] if "</x-dc>" in tpl else tpl

# sc-for / sc-if -> <template data-*> (sobrevive dentro de tabelas); remove dicas do editor
tpl = re.sub(r'\s+hint-[\w-]+="[^"]*"', "", tpl)
tpl = re.sub(r'<sc-for list="\{\{([\w.]+)\}\}" as="(\w+)"\s*>', r'<template data-for="\1" data-as="\2">', tpl)
tpl = re.sub(r'<sc-if value="\{\{([\w.]+)\}\}"\s*>', r'<template data-if="\1">', tpl)
tpl = tpl.replace("</sc-for>", "</template>").replace("</sc-if>", "</template>")
assert "sc-for" not in tpl and "sc-if" not in tpl
tpl = tpl.replace("/_blob/917e8aecc57a831545fc501180be8c2a", "/static/nio-ondas.png").replace("/_blob/2bfd74e780c1f8440ce6ca3d505d7074", "/static/nio-logo.png")
tpl = re.sub(r'<span style="border:1px solid rgba\(50,224,0,\.55\)[^>]*>Dados simulados</span>', "", tpl)
tpl = tpl.replace("Atualizado em 07/12/2026", "Atualizado em {{updatedAt}}")
tpl = tpl.replace("Esta tela usa dados simulados; os números reais entram na etapa de dados.", "Dados reais, atualizados a cada carga da base eLaw.")
tpl = tpl.replace("Em dados simulados os números são fictícios. ", "")
tpl = tpl.replace("CNJ (simulado)", "CNJ")

# bloco "O que o autor pede": depende do extrator de petição (ainda fora do ETL) -> aviso no lugar do bloco vazio
i = tpl.find("O que o autor pede"); a = tpl.rfind("<section", 0, i); depth = 0
for m in re.finditer(r"<section\b|</section>", tpl[a:]):
    depth += 1 if m.group(0).startswith("<section") else -1
    if depth == 0: b = a + m.end(); break
tpl = tpl[:a] + '<section style="background:#fff;border-radius:24px;border:1px dashed rgba(25,43,28,.25);padding:24px 32px;margin-top:20px"><h2 style="margin:0;font-size:20px;font-weight:800;letter-spacing:-0.02em">O que o autor pede</h2><p style="margin:8px 0 0;font-size:14px;color:rgba(25,43,28,.7)">Em breve: depende da leitura dos pedidos na petição inicial, que ainda não entra na carga de dados.</p></section>' + tpl[b:]

# dados reais no lugar da simulação
a = script.find("  rows(){"); b = script.find("  xlsx(sheets){")
script = script[:a] + "  rows(){ return this._r||(this._r=window.NioAdapt(window.__DATA__,this.mun())); }\n" + script[b:]
script = script.replace("CNJ (simulado)", "CNJ")
script = re.sub(r"\s*$", "", script)
(out / "tpl.html").write_text(tpl)
(out / "component.js").write_text(script + "\nwindow.NioComponent=Component;\n")
(out / "app.css").write_text(css)
print("ok", len(tpl), len(script), len(css))
