# Acordos: o que já está pronto e o que falta (08/12/2026)

## Pronto (ETL + API)
- `python -m etl.acordos` lê a exportação versionada da Central (cliente 10007, produção) e grava `acordos_casos_snapshot` (697 casos, 690 ativos na lista) e `acordos_eventos_snapshot`, **sem PII** (autor, advogado e resumo dos fatos nunca saem da origem: o SQL extrai só os campos listados em `etl/sources.py`).
- Só processa quando `max(sequence)` de `acordos_exportacao_heads` muda (1 consulta barata). Origem renova a cada 15 min.
- `GET /api/acordos` (colunar, gzip, ETag): casos + eventos já unidos ao snapshot de Entradas (elegibilidade, subobjeto, UF). 690 de 690 casos casam com a `base_elaw_nio` por CNJ.
- Cobre hoje: funil por fase, aceite/recusa, motivo da recusa, escritório, UF, tentativas, 1ª proposta, última proposta, contraproposta, valor final, alçada efetiva/aprovada, data de audiência, histórico de eventos (propostas, solicitação de alçada, aprovação, transições de fase).

## O que falta, por prioridade
| # | Falta | Efeito nas views | Quem resolve |
|---|---|---|---|
| 1 | **Confirmar a regra de "submetido para negociação"**. O ETL usa o 1º evento de elegibilidade concluída com destino "Apto para acordo" (`etl/acordos_rules.py`, `EVENTO_SUBMISSAO`). Alternativa: evento `criado`. | views 1, 2, 3, 6, A2, A3 | Gabrieli (1 decisão) |
| 2 | **Histórico anterior à Central**. O histórico da Central começa em 07/10/2026; acordos anteriores estão em Concilie, planilhas, minutas e OBP. Sem isso, as cohorts de agosto a setembro (slides 5 a 8) ficam vazias. | views 2, 3, 4, 5 | Carga única de backfill (planilha de acompanhamento) |
| 3 | **Obrigação de Acordo no OBP/eLaw** (data de cadastro e valor do acordo). Ainda não está em nenhuma tabela lida pelo ETL; é a fonte de "acordos fechados por semana/mês". | view 5, A1, A2 | Localizar a tabela do OBP na origem e criar o job |
| 4 | **Valor de condenação por caso** (sentença procedente ou acordo pós-sentença) para comparar ticket de acordo vs perda por UF e subobjeto. | A1 (economia) | Fonte na `base_elaw_nio`/OBP a definir |
| 5 | **Pretensão da parte (valor desejado)**. Não existe campo estruturado no caso da Central; sem ele não dá para mostrar "quão longe ficou o último valor" no histórico da negociação. Proposta e contraproposta já existem. | tabela de histórico por motivo (comentário da Gabrieli) | Central de Acordos passar a exportar o campo (ou extrair da petição) |
| 6 | **1ª proposta ausente em 360 dos 690 casos (52%)**. Casos que foram a recusa ou audiência sem proposta registrada. Precisa ser tratado como "sem proposta" nas views, não como zero. | views de conversão e histórico | Regra de apresentação (front) |
| 7 | **Regra de data de fechamento**. O deck usa a "melhor data" entre fontes; a Central tem `encerrado_em`. Definir prioridade entre Central, OBP e planilha quando divergirem. | views 2, 3, 4 | Gabrieli + Nio |
| 8 | **Casos arquivados (241) e excluídos (7)**. Excluídos já saem da API; arquivados continuam e vêm com a marca `arquivado`. Decidir se entram nos denominadores. | todos | Gabrieli |
| 9 | **Front da aba Acordos** consumir `/api/acordos` (o protótipo ainda usa dados ilustrativos nas tabelas de histórico). | todas | Implementação do front |
| 10 | **Agendamento do job** `acordos` no Railway (cron a cada 15 min) e login por e-mail. | produção | Deploy |

## Como validar depois do deploy
1. `python -m etl.acordos --force` e conferir `select count(*) from acordos_casos_snapshot` = 697.
2. `select desfecho, count(*) from acordos_casos_snapshot where not excluido group by 1` ≈ aceite 115 / recusa 443 / sem desfecho.
3. `select count(*) from acordos_casos_snapshot where submetido_em is null` para medir a cobertura da regra do item 1.
