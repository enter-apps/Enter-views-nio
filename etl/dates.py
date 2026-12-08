"""Datas e dias úteis (calendário nacional simples: sáb/dom + feriados nacionais fixos e móveis 2026-2027)."""
import re
from datetime import date, datetime, timedelta

FERIADOS = {
    # fixos
    *(date(y, m, d) for y in (2025, 2026, 2027) for m, d in
      [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]),
    # móveis: carnaval (seg/ter), sexta-feira santa, corpus christi
    date(2026, 2, 16), date(2026, 2, 17), date(2026, 4, 3), date(2026, 6, 4),
    date(2027, 2, 8), date(2027, 2, 9), date(2027, 3, 26), date(2027, 5, 27),
}


def parse_ts(v):
    """Aceita 'YYYY-MM-DD[ HH:MM:SS]' e 'dd/mm/yyyy[ HH:MM:SS]'. Devolve datetime ou None."""
    s = (v or "").strip() if isinstance(v, str) else v
    if not s:
        return None
    if isinstance(s, datetime):
        return s.replace(tzinfo=None)
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2})(?::(\d{2}))?)?", s)
    if m:
        y, mo, d, h, mi, se = (int(x) if x else 0 for x in m.groups())
    else:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})(?:[ T](\d{2}):(\d{2})(?::(\d{2}))?)?", s)
        if not m:
            return None
        d, mo, y, h, mi, se = (int(x) if x else 0 for x in m.groups())
    try:
        return datetime(y, mo, d, h, mi, se)
    except ValueError:
        return None


def eh_util(d):
    return d.weekday() < 5 and d not in FERIADOS


def dias_uteis(inicio, fim):
    """Dias úteis entre duas datas (início exclusivo, fim inclusivo). Negativo se fim < início."""
    if not inicio or not fim:
        return None
    a, b = inicio.date() if isinstance(inicio, datetime) else inicio, fim.date() if isinstance(fim, datetime) else fim
    sinal = 1
    if b < a:
        a, b, sinal = b, a, -1
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if eh_util(d):
            n += 1
    return sinal * n
