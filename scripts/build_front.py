"""Gera app/static a partir do export do Claude Design (Main.dc.html): template, componente e motor de renderização.
# ATENCAO: o app tem ajustes proprios em component.js (filtro de Subobjeto: SOB, S.sob). Depois de rodar este script, reaplicar esses trechos ou comparar com o git diff.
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

# dados reais no lugar da simulação
a = script.find("  rows(){"); b = script.find("  xlsx(sheets){")
script = script[:a] + "  rows(){ return this._r||(this._r=window.NioAdapt(window.__DATA__,this.mun())); }\n" + script[b:]
script = script.replace("CNJ (simulado)", "CNJ")
script = re.sub(r"\s*$", "", script)
(out / "tpl.html").write_text(tpl)
(out / "component.js").write_text(script + "\nwindow.NioComponent=Component;\n")
(out / "app.css").write_text(css)
print("ok", len(tpl), len(script), len(css))
