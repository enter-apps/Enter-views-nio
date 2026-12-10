# Carga mensal da Anatel (acessos do RJ)

**Para quê:** denominador do painel "Litigiosidade por região": quantos acessos a Nio (e Vivo, Tim, Claro) têm em cada município do RJ, mês a mês, para calcular ações por mil acessos e custo por acesso.

## Origem
Dois zips públicos, sem API, republicados todo mês (a Anatel pode **revisar o histórico**):
- `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_banda_larga_fixa.zip` (~1,1 GB, ~9 GB descompactado)
- `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_telefonia_fixa.zip` (~140 MB)

Escopo: telefonia fixa (STFC) e banda larga fixa (SCM). **Não inclui telefonia móvel.**

## Como roda (`python -m etl.anatel [--force]`)
1. `HEAD` nos dois zips; se Last-Modified/ETag são os da última carga `ok`, pula sem baixar.
2. Baixa para pasta temporária (precisa de ~1,3 GB de disco), calcula SHA-256, lê em streaming só `UF=RJ` (~40 s).
3. Valida (`etl/anatel_rules.py::validar`): FAIL bloqueia e a versão anterior continua no ar; WARN grava e fica em `anatel_cargas.validacao`.
4. Full reload de `anatel_acessos` numa única transação (quem lê vê a versão antiga até o commit) e uma linha em `anatel_cargas` (datas, ETag e SHA-256 dos zips, avisos, membros lidos).

`--bl x.zip --tf y.zip [--dry]` roda com zips locais (`--dry` só valida).

## Regras (não mudar sem decisão)
- R1 acesso é estoque: nunca somar meses. R2 operadora = lista de CNPJs em `etl/anatel_operadoras.json` (nunca por nome de empresa). R3 telefonia: só "Individual em Serviço" quando `Tipo do Acesso` vem preenchido. R4 internet: fibra > cobre (ADSL1/ADSL2/HDSL/VDSL/xDSL) > outros. R5 telefonia sem município (2007-2013) fica com `cod_ibge=''` e "Sem município" (nunca usar pandas groupby). R6 Baixada Fluminense por código IBGE (13 municípios).
- Um CNPJ novo com rótulo de operadora (como o da Nio em mar/2025) aparece em `anatel_cargas.cnpjs_fora_do_mapa` e em WARN; entra no JSON por decisão humana. Os 6 CNPJs pequenos excluídos de propósito estão em `cnpjs_excluidos_de_proposito`.

## Conferência feita (zips de out/2026)
Rodando nos zips reais: 60.078 linhas, 92 municípios, último mês 2026-10; ago/2026 bate com a especificação nas 4 operadoras (Nio: 526.837 telefonia, 671.048 internet, 3.733 cobre, 664.641 fibra, 2.674 outros, 357.092 na Baixada). Warnings conhecidos e legítimos: Vivo 2011-01→02 e 02→03, Tim 2013-04→05. `etl/anatel_golden.json` guarda o SHA-256 dos zips e os valores esperados (ago/2026, dez/2008, 2012, 2016, 2020, 2024, mar/2025).

## Testes
`pytest tests/test_anatel.py` (zips sintéticos: R3, R4, R5, CNPJ excluído, CNPJ novo, layout mudou, validação bloqueia, full reload em uma transação).

## API
`GET /api/anatel` (colunar, ETag): `acessos` (desde 2019-01), `casos` (processos por município do CEP e mês de entrada: n, elegíveis, valor_pago, valor_causa), `cobertura` (total, com município, CEP ok/sem CEP/sem comprovante, com valor pago), `anatel` (último mês, carga, datas de publicação). Cache vale enquanto os runs de `anatel` e `entradas` forem os mesmos.
