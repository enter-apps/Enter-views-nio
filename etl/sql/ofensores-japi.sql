-- Dataset "Advogados ofensores · advogados da parte autora (JAPI)" (PR C, sessão 1, 03/12/2026). Banco 2 (talisman-prod),
-- somente leitura, pela réplica. Sem card salvo no Metabase: só a leitura direta no banco (SYNC_SOURCE=database) o entende
-- (id local, ver card-registry.ts). $1 = realm da Nio na JAPI (JAPI_NIO_REALM_ID; configuração, nunca fixo aqui).
--
-- SÓ EXTRAÇÃO: os advogados da parte autora de TODOS os casos da Nio na JAPI (base da Enter), como vieram. A ligação com a
-- lista de ofensores, a chave do advogado e os indícios são regra do domínio (packages/domain/src/offending-lawyer/).
--
-- Granularidade: 1 linha por CNJ × advogado da parte autora. Um caso por CNJ (a 1ª instância antes, como no
-- meli-enteros-dashboard, para recurso não duplicar a contagem). OABs do advogado agregadas em json [{number, uf}]
-- (principal e suplementares, "37146A" + "PA"; nunca uma contagem por OAB).
-- O realm vai em TODAS as tabelas: é ele que chega à réplica e limita a leitura (`= any(array(...))` vindo de outro schema
-- não chega e a réplica cancela a consulta). Medido em 03/12: 17.353 linhas, 13.057 CNJs, 10.344 advogados, ~15 s.
with casos as materialized (
    select distinct on (c.numero_caso_cnj)
        c.id,
        c.numero_caso_cnj   as cnj,
        c.data_distribuicao,
        oj.uf,
        oj.comarca
    from japi.casos c
    left join japi.orgaos_julgadores oj
        on oj.id = c.orgao_julgador_id and oj.realm_id = c.realm_id and oj.deleted_at is null
    where c.realm_id = $1::uuid
      and c.deleted_at is null
      and nullif(trim(c.numero_caso_cnj), '') is not null
    order by c.numero_caso_cnj, (c.instancia = 'primeira') desc, c.created_at desc, c.id desc
), reps as materialized (
    select distinct r.caso_id, r.advogado_id
    from japi.representacoes_judiciais_autor r
    where r.realm_id = $1::uuid and r.deleted_at is null
), advs as materialized (
    select l.id, p.nome
    from japi.advogados l
    join japi.pessoas p on p.id = l.pessoa_id and p.realm_id = l.realm_id and p.deleted_at is null
    where l.realm_id = $1::uuid and l.deleted_at is null
), inscricoes as materialized (
    select o.advogado_id,
        jsonb_agg(distinct jsonb_build_object('number', trim(o.numero), 'uf', nullif(upper(trim(o.uf)), ''))) as oabs
    from japi.oabs o
    where o.realm_id = $1::uuid and o.deleted_at is null and nullif(trim(o.numero), '') is not null
    group by o.advogado_id
)
select
    c.cnj                                           as cnj,
    r.advogado_id::text                             as advogado_id,
    a.nome                                          as advogado,
    coalesce(i.oabs, '[]'::jsonb)::text             as oabs,
    to_char(c.data_distribuicao, 'YYYY-MM-DD')      as data_distribuicao,
    c.uf                                            as estado,
    c.comarca                                       as comarca
from casos c
join reps r on r.caso_id = c.id
join advs a on a.id = r.advogado_id
left join inscricoes i on i.advogado_id = r.advogado_id
order by c.cnj, a.nome
