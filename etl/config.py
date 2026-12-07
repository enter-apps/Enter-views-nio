import os

# Origem somente leitura. No Enter Apps o connector injeta ENTER_POSTGRES_MAIN_URL (ou _REPORTING_URL) no serviço web;
# no ETL referenciamos essa variável. SOURCE_DATABASE_URL permite sobrescrever (desenvolvimento).
SOURCE_DATABASE_URL = (os.environ.get("SOURCE_DATABASE_URL") or os.environ.get("ENTER_POSTGRES_MAIN_URL")
                       or os.environ.get("ENTER_POSTGRES_REPORTING_URL") or "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")                # Postgres do app
NIO_REALM_ID = "0bffd228-6a33-4452-aae1-333b9c18caa9"

# Só estas células entram no filtro de Célula do dashboard.
CELULAS = {"ENTER FRAGATA", "ENTER MALTA", "ENTER MIRANDA MAFRA"}

# Regra de elegibilidade (base_elaw_nio é a fonte de verdade).
TIPOS_NAO_ELEGIVEIS = {"FALHA NO MOMENTO DO CADASTRO", "PROCESSO TRANSFORMADO EM RECURSO"}
ORGAO_NAO_ELEGIVEL_CONTEM = "PROCON"

# Causas de subsídio que caracterizam "subsídios alegam área de risco" (pendente de confirmação).
CAUSAS_RISCO = {
    "IMPOSSIBILIDADE TECNICA EM AREA DE RISCO",
    "COBRANCA DE PERMANENCIA EM AREA DE RISCO",
}

# Colunas obrigatórias na origem: o ETL aborta se mudarem (nunca publica dado quebrado).
REQUIRED_BASE_COLS = {
    "id_processo", "numero_processo", "status", "advogado_responsavel", "orgao",
    "estado", "comarca", "data_aceite_recusa", "data_distribuicao", "data_citacao",
    "produto", "objeto", "sub_objeto", "tipo_de_acao", "rito", "valor_causa",
    "advogado_adverso", "data_input", "data_do_fato_gerador", "juiz",
}
OPTIONAL_BASE_COLS = {"tipo_encerramento"}   # entra quando a coluna for carregada
REQUIRED_SUBS_COLS = {"id_processo", "causa_real", "data_de_disponibilizacao_do_subsidio"}

CODE_VERSION = "v2"   # muda quando a transformação muda: força recarga mesmo sem carga nova na origem
