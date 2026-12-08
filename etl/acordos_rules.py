"""Regras puras da Central de Acordos (sem I/O). Os campos vêm já extraídos em SQL (sem autor, advogado nem resumo de fatos)."""
import re
from .dates import parse_ts
from .subsidios_rules import so_digitos

FASES = ["Revisão de elegibilidade", "Apto para acordo", "Em contato", "Em negociação", "Aguardando audiência",
         "Em formalização", "Em protocolo", "Em cumprimento", "Encerrado com acordo", "Encerrado sem acordo"]
ORDEM = {f: i + 1 for i, f in enumerate(FASES)}

# REGRA A CONFIRMAR COM A GABRIELI: "submetido para negociação" = primeiro evento em que o caso fica apto para acordo
# (task_concluida de elegibilidade com para='Apto para acordo'). Alternativa: evento 'criado'.
EVENTO_SUBMISSAO = ("task_concluida", "Apto para acordo")


def num(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def ts(v):
    """ISO 8601 com fuso -> datetime com fuso (None se vazio)."""
    from datetime import datetime
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


def caso_row(r):
    cnj = r.get("numero_processo") or r.get("cnj_normalizado")
    fase = r.get("fase")
    aud = parse_ts(r.get("data_audiencia"))
    return dict(
        acordo_id=int(r["id"]), cnj=cnj, cnj_digitos=so_digitos(r.get("cnj_normalizado") or cnj),
        escritorio=r.get("escritorio_key"), fase=fase, fase_ordem=ORDEM.get(fase), rito=r.get("rito"), uf=r.get("uf"),
        assunto=r.get("assunto"), origem=r.get("origem"), entrada_em=ts(r.get("data_entrada") or r.get("created_at")),
        atualizado_em=ts(r.get("data_atualizacao")), encerrado_em=ts(r.get("encerrado_em")), desfecho=r.get("desfecho"),
        motivo_recusa=r.get("motivo_recusa_chave"),
        tentativas=int(r["tentativas"]) if r.get("tentativas") not in (None, "") else None,
        proposta_1=num(r.get("proposta_1")), proposta_ultima=num(r.get("proposta_ultima")), contra_ultima=num(r.get("contra_ultima")),
        valor_final=num(r.get("valor_final")), alcada_efetiva=num(r.get("valor_alcada_efetiva")),
        alcada_aprovada=num(r.get("valor_alcada_aprovada")), audiencia_em=aud.date() if aud else None,
        arquivado=bool(r.get("arquivado")), excluido=bool(r.get("excluido_em")),
    )


def evento_row(e):
    return dict(
        evento_id=int(e["id"]), acordo_id=int(e["acordo_id"]), ts=ts(e["ts"]), evento=e.get("evento"), de_fase=e.get("de"),
        para_fase=e.get("para"), tipo=e.get("tipo"), valor=num(e.get("valor")), resultado=e.get("resultado"),
        desfecho=e.get("desfecho"), motivo=e.get("motivo_chave"),
        tentativa_n=int(e["tentativa_n"]) if e.get("tentativa_n") not in (None, "") else None,
    )


def enriquece_caso(eventos):
    """Datas derivadas do histórico: submetido_em (regra acima) e apto_em (mesma data; campo separado para trocar a regra sem migrar)."""
    ev, para = EVENTO_SUBMISSAO
    datas = sorted(e["ts"] for e in eventos if e["evento"] == ev and e["para_fase"] == para and e["ts"])
    return {"submetido_em": datas[0] if datas else None, "apto_em": datas[0] if datas else None}
