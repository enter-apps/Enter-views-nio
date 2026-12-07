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
