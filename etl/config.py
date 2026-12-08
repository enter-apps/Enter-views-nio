import os

# Origem somente leitura. No Enter Apps o connector injeta ENTER_POSTGRES_MAIN_URL (ou _REPORTING_URL) no serviço web;
# no ETL referenciamos essa variável. SOURCE_DATABASE_URL permite sobrescrever (desenvolvimento).
SOURCE_DATABASE_URL = (os.environ.get("SOURCE_DATABASE_URL") or os.environ.get("ENTER_POSTGRES_MAIN_URL")
                       or os.environ.get("ENTER_POSTGRES_REPORTING_URL") or "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")                # Postgres do app
NIO_REALM_ID = "0bffd228-6a33-4452-aae1-333b9c18caa9"
DOSSIE_FC_LABEL = "dossie_area_risco_fogo_cruzado"   # label do dossiê de Fogo Cruzado anexado ao caso
NIO_CUSTOMER_ID = 10007
# Realm da Nio na JAPI (diferente do realm do documents_service); mesma configuração do task-manager (JAPI_NIO_REALM_ID).
JAPI_NIO_REALM_ID = os.environ.get("JAPI_NIO_REALM_ID", "be9763a7-b88e-4ae7-bc74-348e5b62518d")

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
OPTIONAL_BASE_COLS = {"tipo_encerramento", "valor_pago"}   # entra quando a coluna for carregada
REQUIRED_SUBS_COLS = {"id_processo", "causa_real", "data_de_disponibilizacao_do_subsidio"}

CODE_VERSION = "v12"   # muda quando a transformação muda: força recarga mesmo sem carga nova na origem

# Extrator da petição inicial (documents_service). Cada campo vira um bit no mesmo índice que o front usa (pedDef.L / pedDef.ASS).
PETICAO_SLUG = "analise_de_peticao_nio"
PEDIDOS_BIT = {   # índice do bit -> campo do extrator (None = o extrator não tem esse pedido)
    0: "obf_cancelamento_de_contrato", 1: "obf_cancelamento_de_fatura", 2: "obf_cancelamento_de_permanencia",
    3: "obf_retirada_de_isencao", 4: "obf_restituicao_de_valor", 5: "obf_emissao_de_faturas", 6: "obf_emissao_de_voucher",
    7: "obf_restabelecimento_de_sinal", 8: "obf_reativacao_do_servico", 9: "obf_coleta_de_equipamento",
    10: "obf_nao_negativar", 11: "obf_positivacao_do_nome", 12: "IndebitoemDobro", 13: None, 14: "dano_material_simples",
    15: None, 16: None, 17: None, 18: None,   # danos morais, tutela, inversão do ônus, justiça gratuita, dispensa de audiência
}
ASSUNTOS_BIT = {
    0: "assunto_interrupcao", 1: "assunto_instabilidade", 2: "assunto_velocidade_inferior", 3: "assunto_negativacao",
    4: "assunto_cobranca_indevida_mensalidade", 5: "assunto_taxa_fidelidade", 6: "assunto_taxa_instalacao", 7: "assunto_sd",
    8: "assunto_tratativa_pouco_cordial", 9: "assunto_volume_excessivo_ligacoes",
}

# Extrator de alegações e subobjetos da petição (documents_service).
SUBOBJETOS_SLUG = "nio_subobjetos"
# alegacao (macro) -> bit do front (MAC em component.js): 1 interrupção, 2 impossib. cancelamento, 4 negativação,
# 8 valores/serviços, 16 bloqueio indevido, 32 fraude/não reconhecimento, 64 mensagem publicitária
ALEGACAO_BIT = {
    "interrupcao-instabilidade": 1, "impossibilidade-de-cancelamento-do-servico-contratado": 2,
    "restricao-de-credito-negativacao-telecom": 4, "valores-ou-servicos-diferentes-do-contratado": 8,
    "bloqueio-cancelamento-unilateral-indevido": 16, "nao-reconhecimento-fraude-telecom": 32,
    "mensagem-publicitaria-excessiva": 64,
}
# subobjetos (detalhe da alegação): posição na lista = bit; a ordem é a do enum do extrator e não pode mudar sem mudar o front
SUBOBJETOS = [
    "alteracao-unilateral-de-plano", "area-de-risco", "ausencia-de-notificacao-previa", "ausencia-de-sinal",
    "baixa-nao-processada", "barreira-ao-cancelamento", "bloqueio-administrativo", "cancelamento-nao-processado",
    "cancelamento-unilateral", "cobranca-apos-cancelamento", "cobranca-de-sva", "cobranca-em-duplicidade",
    "contratacao-nao-reconhecida", "descumprimento-de-oferta", "falha-tecnica", "falha-tecnica-de-rede", "fraude",
    "fraude-na-contratacao", "instabilidade-tecnica", "interrupcao-de-internet", "interrupcao-de-servico",
    "interrupcao-de-sinal", "multa-de-fidelidade", "negativacao", "negativacao-efetiva", "negativacao-indevida",
    "pagamento-em-duplicidade", "venda-casada", "vinculo-nao-reconhecido", "visita-tecnica",
]
SUBOBJETO_RISCO = "area-de-risco"

# Extrator GLOBAL de pedidos (realm 0000...; os pedidos que não são obrigações vêm dele, só as obf_* vêm do da Nio).
PEDIDOS_GLOBAL_SLUG = "cadastro_generico_enter_pedidos"
PEDIDOS_GLOBAL_REALM_ID = "00000000-0000-0000-0000-000000000000"
# campo lido (nome curto) -> caminho dentro de extraction_content->'pedidos'
PEDIDOS_GLOBAL_CAMINHO = {
    "danos_morais": ("danos_morais", "ha_pedido"), "tutela_urgencia": ("tutela_urgencia",),
    "inversao_onus_prova": ("inversao_onus_prova",), "justica_gratuita": ("justica_gratuita",),
    "dispensa_audiencia": ("dispensa_audiencia",),
}
PEDIDOS_GLOBAL_BIT = {13: "danos_morais", 15: "tutela_urgencia", 16: "inversao_onus_prova", 17: "justica_gratuita", 18: "dispensa_audiencia"}
