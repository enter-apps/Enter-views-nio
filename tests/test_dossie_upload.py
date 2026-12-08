import os
os.environ.setdefault("DATABASE_URL", "postgresql://x/x")
os.environ["AUTH_MODE"] = "off"
from app import main


def test_so_enter_sobe_dossie(monkeypatch):
    monkeypatch.setenv("ENTER_EMAIL_DOMAINS", "enter.ai, @enter.com.br")
    assert main._eh_enter("ana@enter.ai") and main._eh_enter("b@enter.com.br") and main._eh_enter("dev")
    assert not main._eh_enter("fulano@nio.com.br") and not main._eh_enter("x@evilenter.ai")
    monkeypatch.delenv("ENTER_EMAIL_DOMAINS")
    assert not main._eh_enter("ana@enter.ai")
