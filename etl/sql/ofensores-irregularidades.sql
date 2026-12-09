-- Irregularidades do Superhuman (intelligence.irregularity_findings) por processo da Nio.
-- Só achados ativos (matched), não silenciosos, de regras globais ativas, o mais recente por processo x regra,
-- descartando os que a revisão marcou como inválidos.
select cnj, regra from (
  select dg.unique_identifier_value as cnj, d.name as regra,
         row_number() over (partition by f.document_group_uid, f.irregularity_definition_id order by f.created_at desc) as rn,
         f.matched, f.is_valid
  from intelligence.irregularity_findings f
  join intelligence.irregularity_definitions d on d.id = f.irregularity_definition_id
       and d.status = 'active' and d.silent = false and d.deleted_at is null
       and d.realm_id = '00000000-0000-0000-0000-000000000000'
  join black_pearl.document_group dg on dg.uid = f.document_group_uid and dg.deleted_at is null
  where dg.customer_id = 10007 and f.deleted_at is null
) t
where rn = 1 and matched = true and is_valid is not false
