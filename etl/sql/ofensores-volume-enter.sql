-- Dataset "Advogados ofensores · volume na base da Enter" (PR C, sessão 1, 03/12/2026). Banco 2 (talisman-prod), somente
-- leitura, pela réplica. Sem card salvo no Metabase (id local, ver card-registry.ts).
-- $1 = números das OABs (text[]), $2 = UFs (text[]), na mesma ordem. Um LOTE pequeno (10): a tabela de OABs da JAPI tem
-- 2,5 milhões de linhas em 209 realms; 50 de uma vez foram cancelados pela réplica ("conflict with recovery"). Medido em
-- 03/12: 10 OABs em 8 s. Roda só na rodada diária, fora do horário comercial (application/sync/schedule.ts).
--
-- SÓ CONTAGENS, nunca nomes de clientes: casos (realm × CNJ distintos) do advogado com essa inscrição no polo ativo, em
-- todos os clientes, nas janelas de 90 e 30 dias e nos 30 anteriores (dias 31 a 60), e quantos clientes (realms).
-- Comparação por IGUALDADE simples: a JAPI já guarda o número limpo (conferido em 03/12 no realm da Nio: sem pontuação,
-- caixa alta, sem espaço; 4 de 10.230 com zero à esquerda) e o domínio manda o número na mesma forma (`volumeNumber`: só
-- letras e dígitos, sem zeros à esquerda, caixa alta; a letra da suplementar fica). Limpar a coluna com regexp_replace
-- impede o índice: o mesmo lote levou 23 s e, na segunda vez, foi cancelado pela réplica. Inscrição sem caso não volta
-- (a sincronização grava zero).
with alvo as (
    select * from unnest($1::text[], $2::text[]) as a(numero, uf)
), inscricoes as materialized (
    select a.numero, a.uf, o.advogado_id, o.realm_id
    from japi.oabs o
    join alvo a on o.numero = a.numero and o.uf = a.uf
    where o.deleted_at is null
), casos as materialized (
    select distinct i.numero, i.uf, i.realm_id, c.numero_caso_cnj, c.data_distribuicao
    from inscricoes i
    join japi.representacoes_judiciais_autor r
        on r.advogado_id = i.advogado_id and r.realm_id = i.realm_id and r.deleted_at is null
    join japi.casos c
        on c.id = r.caso_id and c.realm_id = r.realm_id and c.deleted_at is null
)
select
    numero                                                                                                   as oab_numero,
    uf                                                                                                       as oab_uf,
    count(distinct (realm_id, numero_caso_cnj))                                                              as casos_total,
    count(distinct (realm_id, numero_caso_cnj)) filter (where data_distribuicao > current_date - 90)         as casos_90d,
    count(distinct (realm_id, numero_caso_cnj)) filter (where data_distribuicao > current_date - 30)         as casos_30d,
    count(distinct (realm_id, numero_caso_cnj)) filter (
        where data_distribuicao > current_date - 60 and data_distribuicao <= current_date - 30)              as casos_30d_anteriores,
    count(distinct realm_id)                                                                                 as clientes
from casos
group by numero, uf
