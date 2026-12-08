-- Dataset "Advogados ofensores · fatos do caso (JAPI)" (PR C, sessão 5a, 04/12/2026). Banco 2 (talisman-prod), somente
-- leitura, pela réplica. Sem card salvo no Metabase: só a leitura direta no banco (SYNC_SOURCE=database) o entende (id
-- local, ver card-registry.ts). $1 = realm da Nio na JAPI (JAPI_NIO_REALM_ID; configuração, nunca fixo aqui).
--
-- SÓ EXTRAÇÃO: por caso da Nio, o valor da causa, as pessoas da parte autora, o desfecho e a data e o trecho da decisão,
-- como vieram. Indicadores (casos por autor, valor médio, série de extinção/improcedência, "caso ativo") são regra do
-- domínio (packages/domain/src/offending-lawyer/).
--
-- Granularidade: 1 linha por CNJ (o mesmo caso por CNJ que sql/ofensores-japi.sql: 1ª instância antes).
-- Autores: só `pessoa_id` (a junção com `pessoas` junto de `autores` foi cancelada pela réplica em 04/12, "conflict with
-- recovery"; o id basta para contar autores). Desfecho: o mais recente do caso; o trecho sai do `payload`
-- (resultados_pedidos[].dados_primeira_instancia.trecho, o 1º não vazio) só para improcedente e extinção, sem ler
-- `desfechos_pedidos`. Data: `ultimo_andamento_id` → andamento (`data_referencia` vem vazia), buscando só esses ids
-- (a leitura inteira de `andamentos` do realm foi cancelada pela réplica).
-- O realm vai em TODAS as tabelas. Medido em 04/12: 16.672 linhas (CNJs), ~8 s; 15.892 com valor, 16.269 com autor,
-- 9.889 com desfecho, 9.271 com data, 2.411 com trecho; maior trecho 733 caracteres.
with casos as materialized (
    select distinct on (c.numero_caso_cnj)
        c.id,
        c.numero_caso_cnj   as cnj,
        c.valor_causa
    from japi.casos c
    where c.realm_id = $1::uuid
      and c.deleted_at is null
      and nullif(trim(c.numero_caso_cnj), '') is not null
    order by c.numero_caso_cnj, (c.instancia = 'primeira') desc, c.created_at desc, c.id desc
), autores as materialized (
    select a.caso_id, jsonb_agg(distinct a.pessoa_id::text) as pessoas
    from japi.autores a
    where a.realm_id = $1::uuid and a.deleted_at is null and a.pessoa_id is not null
    group by a.caso_id
), desfechos as materialized (
    select distinct on (d.caso_id)
        d.caso_id,
        d.resultado_primeira_instancia,
        d.resultado_final,
        d.ultimo_andamento_id,
        case when d.resultado_primeira_instancia in ('improcedente', 'extincao_sem_resolucao') then
            (select e -> 'dados_primeira_instancia' ->> 'trecho'
             from jsonb_array_elements(coalesce(d.payload -> 'resultados_pedidos', '[]'::jsonb)) e
             where nullif(trim(e -> 'dados_primeira_instancia' ->> 'trecho'), '') is not null
             limit 1)
        end as trecho
    from japi.desfechos d
    where d.realm_id = $1::uuid and d.deleted_at is null
    order by d.caso_id, d.updated_at desc, d.id desc
), decisoes as materialized (
    select a.id, a.data_hora, a.tipo::text as tipo
    from japi.andamentos a
    where a.realm_id = $1::uuid
      and a.id = any (array(select ultimo_andamento_id from desfechos where ultimo_andamento_id is not null)::uuid[])
)
select
    c.cnj                                           as cnj,
    c.valor_causa::text                             as valor_causa,
    coalesce(au.pessoas, '[]'::jsonb)::text         as autores,
    d.resultado_primeira_instancia                  as resultado_primeira_instancia,
    d.resultado_final                               as resultado_final,
    to_char(dc.data_hora, 'YYYY-MM-DD')             as data_decisao,
    dc.tipo                                         as tipo_decisao,
    d.trecho                                        as trecho
from casos c
left join autores au on au.caso_id = c.id
left join desfechos d on d.caso_id = c.id
left join decisoes dc on dc.id = d.ultimo_andamento_id
order by c.cnj
