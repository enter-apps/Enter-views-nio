-- (09/12/2026: a fonte passou de `base_elaw_nio` para `base_elaw_nio_enter_legado`, que tem TODOS os casos da Nio: 24.028 CNJs
-- contra 9.218. As colunas usadas existem nas duas; `parte_adversa` (autor) entra para a regra do advogado que é a própria parte.)
-- Dataset "Advogados ofensores · advogados da parte autora (e-law)" (PR C, 03/12/2026). Banco 2 (talisman-prod), somente
-- leitura. Sem card salvo no Metabase: só a leitura direta no banco (SYNC_SOURCE=database) o entende (id local, ver
-- card-registry.ts).
--
-- SÓ EXTRAÇÃO: o advogado da parte autora no e-law, como veio. Fonte COMPLEMENTAR da JAPI (sql/ofensores-japi.sql): cada
-- uma cobre casos que a outra não tem (JAPI sem advogado em ~25%; e-law vazio/"NÃO HÁ"/"0000" em ~30%). A ligação com a
-- lista de ofensores (normalização da OAB, conferência pelo nome) é regra do domínio (offending-lawyer/oab.ts).
--
-- Granularidade: 1 linha por CNJ da `base_elaw_nio` INTEIRA (sessão 1, 03/12: sem o filtro "só CNJ com tarefa viva",
-- porque os indícios contam a carteira inteira da Nio). Medido em 03/12: 9.103 CNJs, 7.254 com OAB, leitura em < 1 s.
-- A base_elaw_nio é substituída inteira na carga diária: pode haver "permission denied" por alguns minutos; a rodada de
-- ofensores falha e a cópia anterior continua valendo.
-- `status` (Ativo, Encerrado, AEncerrar, AgSolicitacaoEncerramento; D118, 08/12) vai para os fatos do caso: a regra do
-- "caso ativo" é do domínio (isActiveCase).
-- Formato real (02/12): a OAB vem sem UF e em formatos misturados ("76.557", "33791"); "0", "0000"... com nome "NÃO HÁ" = não tem.
select distinct on (e.numero_processo)
    e.numero_processo                                   as cnj,
    e.oab_advogado_adverso                              as oab_advogado_adverso,
    e.advogado_adverso                                  as advogado_adverso,
    to_char(e.data_distribuicao, 'YYYY-MM-DD')          as data_distribuicao,
    e.estado                                            as estado,
    e.comarca                                           as comarca,
    e.status                                            as status,
    e.parte_adversa                                     as autor
from ai_deployment.base_elaw_nio_enter_legado e
where nullif(trim(e.numero_processo), '') is not null
order by e.numero_processo, e.data_distribuicao desc nulls last
