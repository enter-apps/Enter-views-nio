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

## Jobs de ETL (um por aba, mesmo padrão: versão da origem, incremental, sem PII)
| Job | Comando | Origem | Grava | Cron sugerido |
|---|---|---|---|---|
| Entradas | `python -m etl.run` | base_elaw_nio, extratores | `entradas_snapshot` | `0 * * * *` |
| Subsídios | `python -m etl.subsidios` | nio_subsidios, task_manager (contestação e audiência), base_elaw_nio | `subsidios_snapshot`, `subsidios_casos_snapshot` (SLA e jornada), `tarefas_snapshot` (prazos) | `10 * * * *` (depois de Entradas) |
| Acordos | `python -m etl.acordos` | exportação da Central de Acordos (`acordos_exportacao_*`) | `acordos_casos_snapshot`, `acordos_eventos_snapshot` | `*/15 * * * *` |
| Anatel (mensal) | `python -m etl.anatel` | zips públicos da Anatel (acessos STFC + banda larga fixa, UF=RJ) | `anatel_acessos`, `anatel_cargas` | `0 9 * * *` (checa HEAD e pula se a Anatel não republicou; ver `docs/anatel.md`) |

Cada execução grava uma linha em `etl_runs` (coluna `job`). `--force` ignora a checagem de versão. O que falta em Acordos está em `docs/ACORDOS-O-QUE-FALTA.md`.

## API
`/api/entradas`, `/api/subsidios`, `/api/acordos`, `/api/anatel` (colunar, gzip, ETag, cache por carga do job) e `/api/subsidios/export.csv?horizonte_du=5` (CNJ a CNJ, só elegíveis). Os filtros (célula, UF, objeto, subobjeto, operador) rodam no navegador sobre colunas que já vêm unidas ao snapshot de Entradas.

## Serviços no Railway (mesmo repo)
| Serviço | Start command | Observações |
|---|---|---|
| web | `railway.toml` (uvicorn) | healthcheck `/healthz` |
| etl-entradas / etl-subsidios / etl-acordos / etl-anatel | comandos da tabela acima | um serviço por job, cada um com seu Cron Schedule |
| Postgres | template Postgres | `DATABASE_URL` referenciada em todos; rodar `python db/migrate.py` a cada deploy |

Variáveis: `DATABASE_URL` (app), `SOURCE_DATABASE_URL` (usuário **somente leitura** em ai_deployment, documents_service, black_pearl), `AUTH_MODE` (só `off` em dev).

## Pendências
- Usuário somente leitura na origem (quem cria).
- Login por e-mail da Enter: plugar em `app.main.require_user` o mesmo mecanismo dos outros enter-apps.
- Coluna `tipo_encerramento` na `base_elaw_nio` (o ETL já a usa quando existir).
- Risco "autor alega": o extrator `analise_de_peticao_nio` não tem campo de área de risco; definir a fonte.
- Subsídios: dias úteis usam sábado, domingo e feriados nacionais (lista em `etl/dates.py`, cobre 2025 a 2027); SLA do escritório = disponibilização anterior até a nova solicitação, SLA do operador = nova solicitação até a nova disponibilização.
- Subsídios: `categoria` conta todos os complementares cadastrados (inclusive pendentes); o SLA só usa ciclos concluídos.
- Acordos: ver `docs/ACORDOS-O-QUE-FALTA.md`.
- Confirmar as 2 causas de "subsídios alegam" (`config.CAUSAS_RISCO`).

## Dev
`pip install -r requirements.txt && pytest`

## Dossiês de advogados ofensores
Usuários cujo e-mail termina em um dos domínios de `ENTER_EMAIL_DOMAINS` (lista separada por vírgula, ex.: `enter.ai`) veem, na aba Ofensores, o formulário para enviar o PDF do dossiê e o botão de remover. Sem a variável, ninguém envia (o cliente só visualiza). Enviar o dossiê já marca o advogado como documentado.
