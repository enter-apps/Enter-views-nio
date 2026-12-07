# enter-views-nio

Dashboard executivo da Nio (abas: Entradas, Subsídios, Acordos, Gestão operacional, Encerramentos). Hoje só Entradas está especificada.

## Arquitetura de atualização contínua
```
base_elaw_nio + nio_subsidios + extratores (origem, somente leitura)
        │  ETL incremental (python -m etl.run), cron a cada hora, pula se não houve carga nova
        ▼
entradas_snapshot  (1 linha por CNJ, sem PII, Postgres do próprio app)
        ▼
API /api/entradas (colunar, gzip, ETag, cache por carga)  →  navegador filtra e agrega
```
- **Leve**: o dashboard nunca consulta a origem. O ETL só compara `max(data_input)` da base (1 consulta barata); sem carga nova, encerra.
- **Incremental**: só grava linhas cujo `row_hash` mudou; remove CNJs que saíram da base.
- **Seguro**: valida o schema da origem a cada execução e aborta (sem tocar no snapshot) se uma coluna sumir ou se vier 0 processos.
- **FDW**: leitura em lotes por domínio (ai_deployment, documents_service, black_pearl), união em Python.
- **Frescor**: `/api/meta` devolve `atualizado_em`; tabela `etl_runs` guarda histórico e erros.

## Serviços no Railway (mesmo repo)
| Serviço | Start command | Observações |
|---|---|---|
| web | `railway.toml` (uvicorn) | healthcheck `/healthz` |
| etl | `python -m etl.run` | Cron Schedule `0 * * * *` (ajustar ao horário da carga da base) |
| Postgres | template Postgres | `DATABASE_URL` referenciada nos 2 serviços |

Variáveis: `DATABASE_URL` (app), `SOURCE_DATABASE_URL` (usuário **somente leitura** em ai_deployment, documents_service, black_pearl), `AUTH_MODE` (só `off` em dev).

## Pendências
- Usuário somente leitura na origem (quem cria).
- Login por e-mail da Enter: plugar em `app.main.require_user` o mesmo mecanismo dos outros enter-apps.
- Coluna `tipo_encerramento` na `base_elaw_nio` (o ETL já a usa quando existir).
- Risco "autor alega": o extrator `analise_de_peticao_nio` não tem campo de área de risco; definir a fonte.
- Confirmar as 2 causas de "subsídios alegam" (`config.CAUSAS_RISCO`).

## Dev
`pip install -r requirements.txt && pytest`
