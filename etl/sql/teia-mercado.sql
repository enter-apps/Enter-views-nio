-- Teia 2 · Mercado telecom: advogados da parte AUTORA contra uma operadora (réu), numa janela de distribuição. Banco 2 (talisman-prod),
-- schema monitoring, somente leitura. SÓ EXTRAÇÃO + contagem: o merge de identidade e os limiares são regra do Python (teia_rules.py).
-- Granularidade: 1 linha por (OAB só dígitos, UF) com casos DISTINTOS (count distinct case_number: dois fornecedores de dado podem
-- raspar o mesmo tribunal com grafias diferentes). 1º grau apenas. Só os advogados pedidos (OABs da Nio): sem isso o volume do mercado
-- inteiro viria junto. Limite conhecido: o mesmo advogado com um cadastro sem UF e outro com UF no mesmo caso conta 2x entre as duas linhas.
-- Parâmetros: %(padrao)s (regex do nome do réu), %(inicio)s (inclusive), %(fim)s (exclusive), %(oabs)s (text[] de OABs só dígitos).
-- Validado em 09/12/2026 (Nio, nov/2026): mesma forma de consulta, 132 s pelo Metabase (FDW).
select
    regexp_replace(coalesce(l.oab, ''), '\D', '', 'g')       as oab,
    nullif(upper(trim(l.uf)), '')                            as uf,
    max(l.nome)                                              as nome,
    max(l.cpf)                                               as cpf,
    count(distinct cm.case_number)                           as casos
from monitoring.case_party p
join monitoring.case_party_association pa on pa.party_id = p.id and pa.party_role = 'reu'
join monitoring.case_metadata cm on cm.id = pa.case_metadata_id
join monitoring.case_lawyer_association la on la.case_metadata_id = cm.id
join monitoring.case_lawyer l on l.id = la.lawyer_id
where p.nome ~* %(padrao)s
  and cm.data_distribuicao >= %(inicio)s and cm.data_distribuicao < %(fim)s
  and cm.instancia = '1'
  and upper(la.side_type) in ('AUTOR', 'REQUERENTE', 'EXEQUENTE', 'APELANTE', 'AGRAVANTE', 'RECORRENTE', 'EMBARGANTE', 'PROMOVENTE', 'RECLAMANTE', 'DEMANDANTE')
  and regexp_replace(coalesce(l.oab, ''), '\D', '', 'g') = any(%(oabs)s)
group by 1, 2
