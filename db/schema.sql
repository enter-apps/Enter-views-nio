-- Banco do próprio app (Postgres do Railway). Uma linha por processo (CNJ), sem PII.
CREATE TABLE IF NOT EXISTS entradas_snapshot (
  id_processo      bigint PRIMARY KEY,
  cnj              text NOT NULL,
  data_entrada     date,                 -- data_aceite_recusa
  data_distribuicao date,
  data_citacao     date,
  celula           text,                 -- advogado_responsavel (ENTER FRAGATA/MALTA/MIRANDA MAFRA)
  status           text,                 -- Ativo | Encerrado | AgSolicitacaoEncerramento | AEncerrar
  tipo_encerramento text,
  orgao            text,
  uf               text,
  comarca          text,
  municipio_ibge   text,
  municipio        text,
  regiao           text,
  cep              text,
  produto          text,
  objeto           text,
  sub_objeto       text,
  tipo_de_acao     text,
  rito             text,
  valor_causa      numeric,
  adverso_escritorio text,
  elegivel         boolean NOT NULL,
  risco_subsidios  boolean NOT NULL DEFAULT false,  -- subsídios alegam área de risco
  risco_autor      boolean,                         -- autor alega (NULL = fonte ainda não definida)
  risco            char(1) NOT NULL DEFAULT 'n',    -- n | s | a | b
  causa_real       text,
  carga_em         timestamptz NOT NULL DEFAULT now(),
  row_hash         text NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_snap_entrada ON entradas_snapshot (data_entrada);
CREATE INDEX IF NOT EXISTS ix_snap_elegivel ON entradas_snapshot (elegivel, data_entrada);

CREATE TABLE IF NOT EXISTS cep_municipio (
  cep text PRIMARY KEY, ibge text, municipio text, uf text, status text
);

CREATE TABLE IF NOT EXISTS etl_runs (
  id bigserial PRIMARY KEY,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  status text NOT NULL DEFAULT 'running',  -- running | ok | failed | skipped
  source_data_input text,                  -- data_input da base_elaw_nio carregada
  rows_total int, rows_changed int, rows_deleted int,
  error text
);

-- v2: UF do CEP separada da UF do processo, status do CEP e fato gerador
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS uf_cep text;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS cep_status text;          -- ok | sem_cep | sem_documento
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS data_fato_gerador date;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS juiz text;

-- v3: extrações da petição (pedidos e assuntos como máscaras de bits, índices iguais aos do front)
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS tem_extracao boolean NOT NULL DEFAULT false;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS ped_mask integer NOT NULL DEFAULT 0;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS ass_mask integer NOT NULL DEFAULT 0;

-- v4: alegações (macro) e subobjetos (detalhe) do extrator nio_subobjetos; risco_autor passa a vir de area-de-risco
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS tem_alegacao boolean NOT NULL DEFAULT false;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS alegacao_mask integer NOT NULL DEFAULT 0;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS sob_mask integer NOT NULL DEFAULT 0;

-- v5: trecho da petição sobre área de risco (só para quem tem o subobjeto area-de-risco)
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS risco_trecho text;
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS tem_dossie_fc boolean NOT NULL DEFAULT false;

-- ===== Jobs de ETL (entradas | subsidios | acordos) =====
ALTER TABLE etl_runs ADD COLUMN IF NOT EXISTS job text NOT NULL DEFAULT 'entradas';
CREATE INDEX IF NOT EXISTS ix_etl_runs_job ON etl_runs (job, id DESC);

-- ===== Subsídios: um registro por subsídio (sem PII) =====
CREATE TABLE IF NOT EXISTS subsidios_snapshot (
  id_subsidio     bigint PRIMARY KEY,
  id_processo     bigint NOT NULL,
  cnj             text,
  tipo            text,                 -- Principal | Complementar
  status          text,                 -- status_subsidio da origem
  disponibilizado boolean NOT NULL,     -- subsidio_disponibilizado = 'Sim'
  cadastro_em     timestamp,            -- data_de_cadastro
  nova_solicitacao_em timestamp,
  disponibilizado_em  timestamp,        -- data_de_disponibilizacao_do_subsidio
  encerrado_em    timestamp,
  operador        text,                 -- responsavel_djur (nome do operador, não e-mail)
  celula          text,
  causa_real      text,
  objeto          text,
  subobjeto       text,
  carga_em        timestamptz NOT NULL DEFAULT now(),
  row_hash        text NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_subs_proc ON subsidios_snapshot (id_processo);

-- Resumo por processo para SLA e jornada (derivado dos subsídios)
CREATE TABLE IF NOT EXISTS subsidios_casos_snapshot (
  id_processo     bigint PRIMARY KEY,
  cnj             text,
  categoria       text NOT NULL,        -- so_principal | 1_complementar | 2mais_complementares | sem_registro
  n_principal     int NOT NULL,
  n_complementar  int NOT NULL,
  pendente        boolean NOT NULL,     -- há subsídio ainda não disponibilizado
  pendente_tipo   text,                 -- Principal | Complementar (do pendente mais antigo)
  pendente_desde  timestamp,            -- cadastro ou nova solicitação do pendente mais antigo
  operador        text,
  principal_cadastro_em timestamp,
  principal_disponibilizado_em timestamp,
  dias_principal_du int,                -- cadastro -> disponibilização do principal (dias úteis)
  dias_escritorio_du jsonb,             -- [dias úteis do escritório por ciclo complementar]
  dias_operador_du jsonb,               -- [dias úteis do operador por ciclo complementar]
  carga_em        timestamptz NOT NULL DEFAULT now(),
  row_hash        text NOT NULL
);

-- Tarefas abertas que dependem do subsídio (task-manager-nio)
CREATE TABLE IF NOT EXISTS tarefas_snapshot (
  task_id     text PRIMARY KEY,
  cnj         text NOT NULL,
  cnj_digitos text NOT NULL,
  id_processo bigint,
  tipo        text NOT NULL,            -- contestacao | audiencia
  status      text NOT NULL,            -- ready_to_start | action_required | processing
  prazo       date NOT NULL,            -- deadline na data local (America/Sao_Paulo)
  carga_em    timestamptz NOT NULL DEFAULT now(),
  row_hash    text NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_tar_prazo ON tarefas_snapshot (prazo);
CREATE INDEX IF NOT EXISTS ix_tar_digitos ON tarefas_snapshot (cnj_digitos);

-- ===== Acordos (Central de Acordos, via exportação versionada) — sem PII =====
CREATE TABLE IF NOT EXISTS acordos_casos_snapshot (
  acordo_id    bigint PRIMARY KEY,
  cnj          text,
  cnj_digitos  text,
  escritorio   text,
  fase         text,
  fase_ordem   int,
  rito         text,
  uf           text,
  assunto      text,
  origem       text,
  entrada_em   timestamptz,
  atualizado_em timestamptz,
  encerrado_em timestamptz,
  desfecho     text,                    -- aceite | recusa | NULL
  motivo_recusa text,
  tentativas   int,
  proposta_1   numeric,
  proposta_ultima numeric,
  contra_ultima numeric,
  valor_final  numeric,
  alcada_efetiva numeric,
  alcada_aprovada numeric,
  audiencia_em date,
  arquivado    boolean NOT NULL DEFAULT false,
  excluido     boolean NOT NULL DEFAULT false,
  submetido_em timestamptz,             -- ver etl/acordos.py (regra a confirmar)
  apto_em      timestamptz,
  carga_em     timestamptz NOT NULL DEFAULT now(),
  row_hash     text NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ac_digitos ON acordos_casos_snapshot (cnj_digitos);

CREATE TABLE IF NOT EXISTS acordos_eventos_snapshot (
  evento_id   bigint PRIMARY KEY,
  acordo_id   bigint NOT NULL,
  ts          timestamptz NOT NULL,
  evento      text,
  de_fase     text,
  para_fase   text,
  tipo        text,
  valor       numeric,
  resultado   text,
  desfecho    text,
  motivo      text,
  tentativa_n int,
  carga_em    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ev_acordo ON acordos_eventos_snapshot (acordo_id, ts);

-- Subsídios: status normalizado, conclusão e escritório (ligação da tela à API)
ALTER TABLE subsidios_snapshot ADD COLUMN IF NOT EXISTS status_norm text;
ALTER TABLE subsidios_snapshot ADD COLUMN IF NOT EXISTS conclusao text;
ALTER TABLE subsidios_snapshot ADD COLUMN IF NOT EXISTS escritorio text;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS principal_status text;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS compl_status text;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS n_compl_validos int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS compl_primeira_em timestamp;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS compl_disponibilizado_em timestamp;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sp_disp int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sp_pend int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sp_ind int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sp_canc int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sc_disp int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sc_pend int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sc_ind int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS sc_canc int;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS conclusao text;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS causa_real text;
ALTER TABLE subsidios_casos_snapshot ADD COLUMN IF NOT EXISTS escritorio text;

-- Acordos: marcas de apresentação (submetido por ação de negociação, qualquer proposta, encerrado sem ação registrada)
ALTER TABLE acordos_casos_snapshot ADD COLUMN IF NOT EXISTS tem_proposta boolean;
ALTER TABLE acordos_casos_snapshot ADD COLUMN IF NOT EXISTS sem_acao_registrada boolean;

-- Valor pago (VALOR PAGO da base_elaw_nio): entra assim que a coluna for carregada na origem
ALTER TABLE entradas_snapshot ADD COLUMN IF NOT EXISTS valor_pago numeric;

-- ===== Advogados ofensores (réplica da feature do task-manager) =====
-- Snapshot calculado por etl/ofensores.py (recarregado a cada rodada).
CREATE TABLE IF NOT EXISTS ofensores_advogados (
  lawyer_key text PRIMARY KEY, nome text, oabs jsonb NOT NULL DEFAULT '[]', oab_principal text, uf text,
  casos_total int, casos_ativos int, enter_casos_90d int, enter_clientes int,
  kpis jsonb, irregularidades jsonb, motivos jsonb, possivel boolean NOT NULL DEFAULT false,
  carga_em timestamptz NOT NULL DEFAULT now());
ALTER TABLE ofensores_advogados ADD COLUMN IF NOT EXISTS tendencia jsonb;
CREATE TABLE IF NOT EXISTS ofensores_concentracao (id int PRIMARY KEY, dados jsonb NOT NULL, tendencia_nio jsonb, rede jsonb, carga_em timestamptz NOT NULL DEFAULT now());
ALTER TABLE ofensores_concentracao ADD COLUMN IF NOT EXISTS rede jsonb;
CREATE TABLE IF NOT EXISTS ofensores_casos_desfecho (
  cnj text PRIMARY KEY, lawyer_keys jsonb NOT NULL, resultado text NOT NULL, decidido_em date, valor numeric, trecho text, tipo_decisao text);
-- Processos de cada advogado em destaque (indício ou oficializado), com as irregularidades do Superhuman de cada um.
CREATE TABLE IF NOT EXISTS ofensores_casos_advogado (
  lawyer_key text NOT NULL, cnj text NOT NULL, distribuido_em date, uf text, irregularidades jsonb NOT NULL DEFAULT '[]',
  PRIMARY KEY (lawyer_key, cnj));
ALTER TABLE ofensores_casos_advogado ADD COLUMN IF NOT EXISTS elaw_advogado text;
ALTER TABLE ofensores_casos_advogado ADD COLUMN IF NOT EXISTS divergencia text;  -- sem_no_elaw | nome_diferente | oab_diferente (JAPI prevalece)
CREATE TABLE IF NOT EXISTS ofensores_serie_mensal (
  mes text PRIMARY KEY, documentado int, possivel int, demais int, total int, advogados_documentados int);
ALTER TABLE ofensores_serie_mensal ADD COLUMN IF NOT EXISTS advogados jsonb;
-- Carga manual (cópia do task-manager): advogados já oficializados com a Nio e seus dossiês.
CREATE TABLE IF NOT EXISTS ofensores_oficializados (
  lawyer_key text PRIMARY KEY, nome text NOT NULL, oabs jsonb NOT NULL DEFAULT '[]',
  indicado_em date, enviado_em date, aceito_em date, aceito_cnj text, direto_em date, retirado_em date, observacao text,
  criado_em timestamptz NOT NULL DEFAULT now());
ALTER TABLE ofensores_oficializados ADD COLUMN IF NOT EXISTS documentado boolean NOT NULL DEFAULT false;
CREATE TABLE IF NOT EXISTS ofensores_dossies (
  id serial PRIMARY KEY, lawyer_key text NOT NULL, versao int NOT NULL DEFAULT 1, nota text, teses jsonb,
  arquivo_nome text NOT NULL, arquivo_tamanho int, arquivo bytea NOT NULL,
  criado_em timestamptz NOT NULL DEFAULT now(), criado_por text);
CREATE INDEX IF NOT EXISTS ix_dossie_adv ON ofensores_dossies (lawyer_key, versao);

-- Teia 2 (Mercado telecom, 09/12/2026): resultado por operadora × período (cache incremental da busca pesada no monitoring) e o grafo pronto.
CREATE TABLE IF NOT EXISTS teia_chunks (
    op          text        NOT NULL,
    inicio      date        NOT NULL,
    fim         date        NOT NULL,
    cobertos    text[]      NOT NULL DEFAULT '{}',   -- OABs (só dígitos) já consultadas neste período
    linhas      jsonb       NOT NULL DEFAULT '[]',   -- [{oab, uf, nome, cpf, casos}]
    gerado_em   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (op, inicio, fim)
);
CREATE TABLE IF NOT EXISTS teia_grafo (
    id          int PRIMARY KEY DEFAULT 1,
    grafo       jsonb       NOT NULL,
    gerado_em   timestamptz NOT NULL DEFAULT now()
);

-- Escopo e-law (09/12/2026): o padrão só conta casos que estão no e-law (base_elaw_nio_enter_legado); a Enter pode ligar de volta os
-- casos só da JAPI (ex.: agravo/2ª instância com outro número). O escopo "todos" fica nas cópias *_todos das mesmas tabelas.
ALTER TABLE ofensores_advogados ADD COLUMN IF NOT EXISTS casos_fora_elaw int NOT NULL DEFAULT 0;
CREATE TABLE IF NOT EXISTS ofensores_advogados_todos (LIKE ofensores_advogados INCLUDING ALL);
CREATE TABLE IF NOT EXISTS ofensores_concentracao_todos (LIKE ofensores_concentracao INCLUDING ALL);
CREATE TABLE IF NOT EXISTS ofensores_casos_desfecho_todos (LIKE ofensores_casos_desfecho INCLUDING ALL);
CREATE TABLE IF NOT EXISTS ofensores_casos_advogado_todos (LIKE ofensores_casos_advogado INCLUDING ALL);
CREATE TABLE IF NOT EXISTS ofensores_serie_mensal_todos (LIKE ofensores_serie_mensal INCLUDING ALL);
-- "Recente": virou possível ofensor neste mês (regras recalculadas com data de referência no dia 1). Anel pulsante na rede de advogados.
ALTER TABLE ofensores_advogados ADD COLUMN IF NOT EXISTS recente boolean NOT NULL DEFAULT false;
ALTER TABLE ofensores_advogados_todos ADD COLUMN IF NOT EXISTS recente boolean NOT NULL DEFAULT false;

-- ===== Anatel (carga mensal): acessos STFC + banda larga fixa do RJ por operadora/município/mês =====
-- Acesso é um estoque (nunca somar meses). Telefonia sem município (2007-2013) fica com cod_ibge='' / 'Sem município'.
CREATE TABLE IF NOT EXISTS anatel_acessos (
  operadora       text NOT NULL,
  ano_mes         text NOT NULL,          -- YYYY-MM
  cod_ibge        text NOT NULL,          -- '' = sem município informado
  municipio       text NOT NULL,
  classificacao   text NOT NULL,          -- Baixada | Fora da Baixada | Sem município
  acessos_total   integer NOT NULL,
  telefonia_fixa  integer NOT NULL,
  internet_fixa   integer NOT NULL,
  internet_cobre  integer NOT NULL,
  internet_fibra  integer NOT NULL,
  internet_outros integer NOT NULL,
  PRIMARY KEY (operadora, ano_mes, cod_ibge)
);
CREATE INDEX IF NOT EXISTS ix_anatel_mes ON anatel_acessos (ano_mes, operadora);

-- Uma linha por carga bem-sucedida: de onde veio (Last-Modified/ETag/SHA-256 dos zips) e o que a validação avisou.
CREATE TABLE IF NOT EXISTS anatel_cargas (
  id bigserial PRIMARY KEY,
  carga_em timestamptz NOT NULL DEFAULT now(),
  run_id bigint,
  bl_last_modified text, bl_etag text, bl_sha256 text, bl_bytes bigint,
  tf_last_modified text, tf_etag text, tf_sha256 text, tf_bytes bigint,
  ultimo_mes text, linhas int,
  cnpjs_fora_do_mapa jsonb, validacao jsonb, membros jsonb
);
