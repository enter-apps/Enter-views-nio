"""Regras puras de Subsídios (sem I/O): resumo por processo, SLA em dias úteis e tarefas."""
import re
from .dates import parse_ts, dias_uteis

TIPO_TAREFA = {"review_contestacao": "contestacao", "preparar_audiencia": "audiencia"}
STATUS_TAREFA_ABERTA = ("ready_to_start", "action_required", "processing")
STATUS_TAREFA_CONCLUIDA = ("completed", "completed_externally")   # só entram com prazo futuro (filtrado na origem)
STATUS_TAREFA = STATUS_TAREFA_ABERTA + STATUS_TAREFA_CONCLUIDA


def so_digitos(cnj):
    return re.sub(r"\D", "", cnj or "")


def status_norm(status):
    """Mapeamento decidido: Disponibilizar Subsídios=pendente; indisponibilidade (inclui complementar)=indisponivel;
    Cancelado=cancelado; Disponibilizado – Completo / Complemento Disponibilizado=disponibilizado."""
    t = (status or "").strip().lower()
    if t.startswith("cancel"):
        return "cancelado"
    if t.startswith("indisponibilidade"):
        return "indisponivel"
    if t.startswith("disponibilizar"):
        return "pendente"
    if "disponibilizado" in t:
        return "disponibilizado"
    return "pendente"


def _status_grupo(lst):
    """Situação do grupo (principal ou complementares): disponibilizado se algum foi; senão indisponível > pendente > cancelado."""
    st = {s["status_norm"] for s in lst}
    for k in ("disponibilizado", "indisponivel", "pendente", "cancelado"):
        if k in st:
            return k
    return None


def categoria(n_principal, n_compl):
    if n_principal == 0 and n_compl == 0:
        return "sem_registro"
    if n_compl == 0:
        return "so_principal"
    return "1_complementar" if n_compl == 1 else "2mais_complementares"


def _inicio_pendencia(s):
    """Quando o subsídio passou a depender de ação: nova solicitação (se houver) ou cadastro."""
    return s["nova_solicitacao_em"] or s["cadastro_em"]


def resumo_caso(subs):
    """subs: lista de dicts com tipo, disponibilizado(bool), cadastro_em, nova_solicitacao_em, disponibilizado_em, operador.
    SLA do escritório = cadastro/nova solicitação -> disponibilização... (ver README: o 'escritório' é quem solicita,
    o 'operador' é quem disponibiliza)."""
    principais = [s for s in subs if (s["tipo"] or "").lower().startswith("princ")]
    compls = sorted([s for s in subs if (s["tipo"] or "").lower().startswith("compl")],
                    key=lambda s: s["cadastro_em"] or parse_ts("2100-01-01"))
    pend = sorted([s for s in subs if not s["disponibilizado"]],
                  key=lambda s: _inicio_pendencia(s) or parse_ts("2100-01-01"))
    p0 = min(principais, key=lambda s: s["cadastro_em"] or parse_ts("2100-01-01")) if principais else None
    ref = max(principais, key=lambda s: s["cadastro_em"] or parse_ts("1900-01-01")) if principais else None
    nao_canc = [c for c in compls if c["status_norm"] != "cancelado"]
    out = dict(
        categoria=categoria(len(principais), len(compls)),
        principal_status=_status_grupo(principais),
        compl_status=_status_grupo(compls),
        n_compl_validos=len(nao_canc),
        compl_primeira_em=min((c["cadastro_em"] for c in nao_canc if c["cadastro_em"]), default=None),
        compl_disponibilizado_em=max((c["disponibilizado_em"] for c in nao_canc if c["disponibilizado_em"]), default=None),
        conclusao=(ref or {}).get("conclusao"), causa_real=(ref or {}).get("causa_real"),
        escritorio=(ref or {}).get("escritorio"),
        n_principal=len(principais), n_complementar=len(compls),
        pendente=bool(pend),
        pendente_tipo=(pend[0]["tipo"] if pend else None),
        pendente_desde=(_inicio_pendencia(pend[0]) if pend else None),
        operador=(pend[0]["operador"] if pend else (subs[-1]["operador"] if subs else None)),
        principal_cadastro_em=p0["cadastro_em"] if p0 else None,
        principal_disponibilizado_em=p0["disponibilizado_em"] if p0 else None,
        dias_principal_du=dias_uteis(p0["cadastro_em"], p0["disponibilizado_em"]) if p0 else None,
    )
    # Subsídios por tipo e status (contagem de subsídios, não de casos)
    for pref, grupo in (("sp", principais), ("sc", compls)):
        for k, nome in (("disp", "disponibilizado"), ("pend", "pendente"), ("ind", "indisponivel"), ("canc", "cancelado")):
            out[f"{pref}_{k}"] = sum(1 for x in grupo if x["status_norm"] == nome)
    # Ciclos complementares: escritório = (disponibilização anterior -> nova solicitação); operador = (nova solicitação -> nova disponibilização)
    anterior = p0["disponibilizado_em"] if p0 else None
    esc, ope = [], []
    for c in compls:
        sol = c["nova_solicitacao_em"] or c["cadastro_em"]
        esc.append(dias_uteis(anterior, sol))
        ope.append(dias_uteis(sol, c["disponibilizado_em"]))
        anterior = c["disponibilizado_em"] or anterior
    out["dias_escritorio_du"] = esc
    out["dias_operador_du"] = ope
    return out


def linha_subsidio(r):
    """r: linha crua de ai_deployment.nio_subsidios -> dict tipado."""
    return dict(
        id_subsidio=r["id_subsidio"], id_processo=r["id_processo"], tipo=r["tipo_subsidio"], status=r["status_subsidio"],
        disponibilizado=(r["subsidio_disponibilizado"] or "").strip().lower() in ("sim", "s", "true"),
        cadastro_em=parse_ts(r["data_de_cadastro"]), nova_solicitacao_em=parse_ts(r["data_nova_solicitacao"]),
        disponibilizado_em=parse_ts(r["data_de_disponibilizacao_do_subsidio"]), encerrado_em=parse_ts(r["data_encerramento"]),
        operador=r["responsavel_djur"], celula=r["celula"], causa_real=r["causa_real"], objeto=r["objeto"], subobjeto=r["subobjeto"],
        status_norm=status_norm(r["status_subsidio"]), conclusao=r.get("conclusao_da_analise"), escritorio=r.get("responsavel_escritorio"),
    )
