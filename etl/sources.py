"""Leitura da origem, em lotes por domínio (FDW: nada de join entre domínios nem sondagem por linha)."""
import psycopg
from . import config


def connect():
    return psycopg.connect(config.SOURCE_DATABASE_URL, options="-c default_transaction_read_only=on -c statement_timeout=300000")


def validate_schema(cur):
    cur.execute("""select table_name, column_name from information_schema.columns
                   where table_schema='ai_deployment' and table_name in ('base_elaw_nio','nio_subsidios')""")
    cols = {}
    for t, c in cur.fetchall():
        cols.setdefault(t, set()).add(c)
    faltam_base = config.REQUIRED_BASE_COLS - cols.get("base_elaw_nio", set())
    faltam_subs = config.REQUIRED_SUBS_COLS - cols.get("nio_subsidios", set())
    if faltam_base or faltam_subs:
        raise RuntimeError(f"Schema de origem mudou. Faltam base_elaw_nio={sorted(faltam_base)} nio_subsidios={sorted(faltam_subs)}")
    return config.OPTIONAL_BASE_COLS & cols["base_elaw_nio"]


def source_version(cur):
    """data_input da base (carregada inteira a cada carga): barato e decide se há o que processar."""
    cur.execute("select max(data_input) from ai_deployment.base_elaw_nio")
    base = cur.fetchone()[0]
    # extrações novas da petição também mudam o snapshot, mesmo sem carga nova da base
    cur.execute("""select max(de.created_at) from documents_service.document_extraction de
                   join documents_service.document_extraction_schema s on s.id = de.schema_id
                   where s.slug = %s and s.realm_id = %s and de.deleted_at is null""", (config.PETICAO_SLUG, config.NIO_REALM_ID))
    pet = cur.fetchone()[0]
    cur.execute("""select max(de.created_at) from documents_service.document_extraction de
                   join documents_service.document_extraction_schema s on s.id = de.schema_id
                   where s.slug = %s and s.realm_id = %s and de.deleted_at is null""", (config.SUBOBJETOS_SLUG, config.NIO_REALM_ID))
    sub = cur.fetchone()[0]
    # dossiê de Fogo Cruzado novo também muda o snapshot (flag tem_dossie_fc)
    cur.execute("""select max(created_at), count(*) from documents_service.documents
                   where label = %s and realm_id = %s and deleted_at is null""", (config.DOSSIE_FC_LABEL, config.NIO_REALM_ID))
    dos = cur.fetchone()
    return f"{base}|{pet}|{sub}|{dos[0]}|{dos[1]}"


def fetch_base(cur, optional_cols):
    extra = "".join(f", {c}" for c in sorted(optional_cols))
    cur.execute(f"""
        select id_processo::bigint, numero_processo, status, advogado_responsavel, orgao, estado, comarca,
               data_aceite_recusa::date, data_distribuicao::date, data_citacao::date,
               produto, objeto, sub_objeto, tipo_de_acao, rito, valor_causa, advogado_adverso, data_do_fato_gerador::date as data_fato_gerador, juiz{extra}
        from ai_deployment.base_elaw_nio
        where advogado_responsavel = any(%s)
    """, (sorted(config.CELULAS),))
    names = [d.name for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def fetch_subsidios(cur, ids):
    """Uma consulta só, restrita aos processos da carteira (id_processo da base é text, o do subsídio é bigint)."""
    cur.execute("""select id_processo::bigint, causa_real, data_de_disponibilizacao_do_subsidio
                   from ai_deployment.nio_subsidios where id_processo = any(%s)""", (list(ids),))
    out = {}
    for pid, causa, dt in cur.fetchall():
        out.setdefault(pid, []).append((causa, dt))
    return out


def fetch_enderecos(cur, cnjs):
    """Melhor endereco_completo por CNJ: entre as extrações do comprovante de residência do caso, a mais recente
    QUE TEM CEP (um caso costuma ter vários comprovantes e a última extração pode vir vazia); se nenhuma tem CEP,
    a mais recente com texto; se só há vazias, "". Dois lotes por domínio unidos em Python (evita join entre FDW)."""
    cur.execute("""
        select distinct on (d.document_group_id) d.document_group_id::text,
               coalesce(case when jsonb_typeof(de.extraction_content->'endereco_completo') = 'object' then de.extraction_content->'endereco_completo'->>'value' else de.extraction_content->>'endereco_completo' end, '')
        from documents_service.document_extraction de
        join documents_service.document_extraction_schema s on s.id = de.schema_id and s.slug = 'endereco_nio' and s.realm_id = %s
        join documents_service.documents d on d.id = de.document_id and d.deleted_at is null
        where de.deleted_at is null
        order by d.document_group_id,
                 (coalesce(case when jsonb_typeof(de.extraction_content->'endereco_completo') = 'object' then de.extraction_content->'endereco_completo'->>'value' else de.extraction_content->>'endereco_completo' end, '') ~ '\\d{5}-?\\d{3}') desc,
                 (coalesce(case when jsonb_typeof(de.extraction_content->'endereco_completo') = 'object' then de.extraction_content->'endereco_completo'->>'value' else de.extraction_content->>'endereco_completo' end, '') <> '') desc,
                 de.created_at desc, de.id
    """, (config.NIO_REALM_ID,))
    por_grupo = dict(cur.fetchall())
    cur.execute("""select uid::text, unique_identifier_value from black_pearl.document_group
                   where unique_identifier_value = any(%s) and deleted_at is null""", (list(cnjs),))
    out = {}
    for uid, cnj in cur.fetchall():
        if uid in por_grupo:           # documento existe (texto pode estar vazio)
            out[cnj] = por_grupo[uid] or ""
    return out


def fetch_peticoes(cur, cnjs):
    """Última extração da petição por CNJ (só os campos usados), em dois lotes por domínio unidos em Python."""
    campos = sorted({c for c in [*config.PEDIDOS_BIT.values(), *config.ASSUNTOS_BIT.values()] if c})
    obj = ", ".join(f"'{c}', de.extraction_content->'{c}'->'value'" for c in campos)
    cur.execute(f"""
        select distinct on (d.document_group_id) d.document_group_id::text, jsonb_build_object({obj})
        from documents_service.document_extraction de
        join documents_service.document_extraction_schema s on s.id = de.schema_id and s.slug = %s and s.realm_id = %s
        join documents_service.documents d on d.id = de.document_id and d.deleted_at is null
        where de.deleted_at is null
        order by d.document_group_id, de.created_at desc
    """, (config.PETICAO_SLUG, config.NIO_REALM_ID))
    por_grupo = dict(cur.fetchall())
    cur.execute("""select uid::text, unique_identifier_value from black_pearl.document_group
                   where unique_identifier_value = any(%s) and deleted_at is null""", (list(cnjs),))
    return {cnj: por_grupo[uid] for uid, cnj in cur.fetchall() if uid in por_grupo}


def fetch_subobjetos(cur, cnjs):
    """Última extração do nio_subobjetos por CNJ (só alegacao, subobjetos e a flag da petição), em dois lotes por domínio."""
    cur.execute("""
        select distinct on (d.document_group_id) d.document_group_id::text,
               jsonb_build_object(
                 'estritamente_peticao_inicial', de.extraction_content->'estritamente_peticao_inicial'->'value',
                 'alegacao', (select coalesce(jsonb_agg(a->'value'), '[]'::jsonb)
                              from jsonb_array_elements(coalesce(de.extraction_content->'alegacao','[]'::jsonb)) a),
                 'subobjetos', (select coalesce(jsonb_agg(s->'valor'->'value'), '[]'::jsonb)
                                from jsonb_array_elements(coalesce(de.extraction_content->'subobjetos','[]'::jsonb)) s),
                 'trecho_risco', (select c.txt
                                  from jsonb_array_elements(coalesce(de.extraction_content->'subobjetos','[]'::jsonb)) s,
                                       lateral (values (s->'trecho'->>'value'),
                                                       (s->'trecho'->'source'->>'transcription'),
                                                       (s->'valor'->'source'->>'transcription')) c(txt)
                                  where s->'valor'->>'value' = 'area-de-risco' and coalesce(c.txt,'') <> ''
                                  order by length(c.txt) desc limit 1))
        from documents_service.document_extraction de
        join documents_service.document_extraction_schema s on s.id = de.schema_id and s.slug = %s and s.realm_id = %s
        join documents_service.documents d on d.id = de.document_id and d.deleted_at is null
        where de.deleted_at is null
        order by d.document_group_id, de.created_at desc
    """, (config.SUBOBJETOS_SLUG, config.NIO_REALM_ID))
    por_grupo = dict(cur.fetchall())
    cur.execute("""select uid::text, unique_identifier_value from black_pearl.document_group
                   where unique_identifier_value = any(%s) and deleted_at is null""", (list(cnjs),))
    return {cnj: por_grupo[uid] for uid, cnj in cur.fetchall() if uid in por_grupo}


def fetch_dossies_fc(cur, cnjs):
    """CNJs que têm documento com o label do dossiê de Fogo Cruzado (poucos: a consulta por label é estreita)."""
    cur.execute("""select distinct document_group_id::text from documents_service.documents
                   where label = %s and realm_id = %s and deleted_at is null""", (config.DOSSIE_FC_LABEL, config.NIO_REALM_ID))
    uids = [r[0] for r in cur.fetchall()]
    if not uids:
        return set()
    cur.execute("""select unique_identifier_value from black_pearl.document_group
                   where uid::text = any(%s) and deleted_at is null""", (uids,))
    return {r[0] for r in cur.fetchall()} & set(cnjs)


def fetch_pedidos_globais(cur, cnjs, lote=1000):
    """Pedidos do extrator global, só dos CNJs da Nio. O schema global tem milhões de extrações de todos os clientes
    (nunca varrer por schema, nem buscar documentos por grupo: ambos estouram o tempo). Parte-se dos documentos que os
    extratores da Nio já leram (mesmo documento da petição), uniões em Python:
    documentos Nio -> uid do caso -> CNJ; depois extrações globais por document_id (indexado), em lotes."""
    cur.execute("""select distinct de.document_id::text, d.document_group_id::text
                   from documents_service.document_extraction de
                   join documents_service.document_extraction_schema s on s.id = de.schema_id and s.slug = any(%s) and s.realm_id = %s
                   join documents_service.documents d on d.id = de.document_id and d.deleted_at is null
                   where de.deleted_at is null""", ([config.PETICAO_SLUG, config.SUBOBJETOS_SLUG], config.NIO_REALM_ID))
    doc_uid = dict(cur.fetchall())
    cur.execute("""select uid::text, unique_identifier_value from black_pearl.document_group
                   where unique_identifier_value = any(%s) and deleted_at is null""", (list(cnjs),))
    uid_cnj = dict(cur.fetchall())
    doc_uid = {d: u for d, u in doc_uid.items() if u in uid_cnj}
    cur.execute("select id::text from documents_service.document_extraction_schema where slug = %s and realm_id = %s and deleted_at is null",
                (config.PEDIDOS_GLOBAL_SLUG, config.PEDIDOS_GLOBAL_REALM_ID))
    schema_ids = [r[0] for r in cur.fetchall()]
    if not schema_ids:
        return {}
    obj = ", ".join(f"'{k}', de.extraction_content->'pedidos'" + "".join(f"->'{c}'" for c in cam) + "->'value'"
                    for k, cam in config.PEDIDOS_GLOBAL_CAMINHO.items())
    docs, achado = list(doc_uid), {}   # uid -> (created_at, conteúdo enxuto): vale a extração global mais recente do caso
    for i in range(0, len(docs), lote):
        cur.execute(f"""select de.document_id::text, de.created_at, jsonb_build_object({obj})
                        from documents_service.document_extraction de
                        where de.document_id = any(%s::uuid[]) and de.schema_id = any(%s::uuid[]) and de.deleted_at is null""",
                    (docs[i:i + lote], schema_ids))
        for did, criado, conteudo in cur.fetchall():
            u = doc_uid[did]
            if u not in achado or criado > achado[u][0]:
                achado[u] = (criado, conteudo)
    return {uid_cnj[u]: v[1] for u, v in achado.items()}


# ---------- Subsídios ----------
def subsidios_version(cur):
    """Versão = data_input mais recente de nio_subsidios + contagem de tarefas abertas atualizadas (tarefas mudam fora da carga)."""
    cur.execute("select max(data_input) from ai_deployment.nio_subsidios")
    di = cur.fetchone()[0]
    cur.execute("""select max(t.updated_at), (now() at time zone 'America/Sao_Paulo')::date
                   from task_manager.tasks t where t.customer_id=%s and t.deleted_at is null""", (config.NIO_CUSTOMER_ID,))
    upd, dia = cur.fetchone()   # o dia entra na versão: a janela das tarefas concluídas (prazo futuro) anda com a data
    return f"{di}|{upd}|{dia}|{config.CODE_VERSION}"


def fetch_base_ids(cur):
    cur.execute("""select id_processo::bigint, numero_processo from ai_deployment.base_elaw_nio
                   where advogado_responsavel = any(%s)""", (sorted(config.CELULAS),))
    return cur.fetchall()


def fetch_subsidios_full(cur, ids):
    cur.execute("""select id_subsidio, id_processo::bigint as id_processo, tipo_subsidio, status_subsidio, subsidio_disponibilizado,
                          data_de_cadastro, data_nova_solicitacao, data_de_disponibilizacao_do_subsidio, data_encerramento,
                          responsavel_djur, celula, causa_real, objeto, subobjeto, conclusao_da_analise, responsavel_escritorio
                   from ai_deployment.nio_subsidios where id_processo = any(%s)""", (list(ids),))
    names = [d.name for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def fetch_tarefas_abertas(cur):
    """Uma consulta só no domínio task_manager (sem join com outros domínios); casamos com a carteira em Python.
    Entram: todas as abertas (qualquer prazo) e as concluídas (concluída / concluída externamente) com prazo de hoje em diante,
    porque um subsídio novo pode fazer a contestação ou a audiência ser refeita."""
    cur.execute("""select t.id::text, t.reference_id, tt.slug, t.status, t.deadline
                   from task_manager.tasks t join task_manager.task_types tt on tt.id = t.task_type_id
                   where t.customer_id=%s and t.deleted_at is null and tt.slug = any(%s) and t.deadline is not null
                     and (t.status = any(%s)
                          or (t.status = any(%s)
                              and (t.deadline at time zone 'America/Sao_Paulo')::date >= (now() at time zone 'America/Sao_Paulo')::date))""",
                (config.NIO_CUSTOMER_ID, ["review_contestacao", "preparar_audiencia"],
                 ["ready_to_start", "action_required", "processing"], ["completed", "completed_externally"]))
    return cur.fetchall()


# ---------- Acordos (Central de Acordos, exportação versionada) ----------
_ACORDOS_BASE = """from ai_deployment.acordos_exportacao_current c
                   join ai_deployment.acordos_exportacao_versions v on v.version_id = c.version_id
                   where c.cliente_customer_id = %s and c.source_environment = 'production' and c.collection = %s"""
CASO_CAMPOS = ["id", "numero_processo", "cnj_normalizado", "escritorio_key", "fase", "rito", "uf", "assunto", "origem",
               "data_entrada", "created_at", "data_atualizacao", "encerrado_em", "desfecho", "motivo_recusa_chave", "tentativas",
               "proposta_1", "proposta_ultima", "contra_ultima", "valor_final", "valor_alcada_efetiva", "valor_alcada_aprovada",
               "data_audiencia", "arquivado", "excluido_em"]
EVENTO_CAMPOS = ["id", "acordo_id", "ts", "evento", "de", "para", "tipo", "valor", "resultado", "desfecho", "motivo_chave", "tentativa_n"]


def acordos_version(cur):
    """Sequência da última captura do cliente (1 consulta barata). Só processa se mudou."""
    cur.execute("""select max(sequence) from ai_deployment.acordos_exportacao_heads
                   where cliente_customer_id=%s and source_environment='production'""", (config.NIO_CUSTOMER_ID,))
    return f"{cur.fetchone()[0]}|{config.CODE_VERSION}"


def _fetch_colecao(cur, colecao, campos):
    # extrai só os campos necessários no SQL: autor, advogado e resumo_fatos (PII) nunca saem da origem
    sel = ", ".join(f"p->>'{c}'" for c in campos)
    cur.execute(f"select {sel} from (select v.payload_json::jsonb p {_ACORDOS_BASE}) x", (config.NIO_CUSTOMER_ID, colecao))
    return [dict(zip(campos, r)) for r in cur.fetchall()]


def fetch_acordos_casos(cur):
    rows = _fetch_colecao(cur, "acordos_runtime_v2.acordos_casos", CASO_CAMPOS)
    for r in rows:   # arquivado vem como true/false em texto
        r["arquivado"] = (r.get("arquivado") or "").lower() == "true"
    return rows


def fetch_acordos_eventos(cur):
    return _fetch_colecao(cur, "acordos_runtime_v2.acordos_historico", EVENTO_CAMPOS)
