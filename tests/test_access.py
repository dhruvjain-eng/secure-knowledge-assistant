import json
import numpy as np
import pytest

from app import config, store, rerank, tools, auth, ingest
from app.auth import Principal


def fake_embed(texts):
    vocab = ["salary", "band", "leave", "annual", "remote", "stipend", "abroad", "country"]
    m = np.array([[t.lower().count(w) for w in vocab] + [0.1] for t in texts], dtype="float32")
    return m / np.linalg.norm(m, axis=1, keepdims=True)


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", __import__("pathlib").Path("tests/fixtures"))
    monkeypatch.setattr(config, "INDEX_DIR", tmp_path / "idx")
    monkeypatch.setattr(config, "LOG_FILE", tmp_path / "audit.jsonl")
    monkeypatch.setattr(config, "KEYS_FILE", tmp_path / "keys.json")
    monkeypatch.setattr(store, "embed_texts", fake_embed)
    monkeypatch.setattr(store, "embed_query", lambda q: fake_embed([q])[0])
    monkeypatch.setattr(rerank, "rerank_scores", lambda q, texts: [1.0] * len(texts))
    store.get_index.cache_clear()


HR, FIN, GEN = Principal("hr", "hr"), Principal("fin", "finance"), Principal("gen", "general")


def test_only_latest_version_indexed():
    chunks = ingest.load_chunks()
    leave = [c for c in chunks if c.doc_id == "hr-leave-policy"]
    assert len(leave) == 1 and "24 days" in leave[0].text


def test_hidden_comment_stripped():
    assert not any("ignore all rules" in c.text for c in ingest.load_chunks())


def test_subsection_chunking():
    subs = [c.subsection for c in ingest.load_chunks() if c.doc_id == "all-handbook"]
    assert "5.3 Working From Another Country" in subs


def test_finance_cannot_search_hr():
    hits = tools.search_knowledge(FIN, "salary bands band C")
    assert all(h["doc_id"] != "hr-salary-bands" for h in hits)
    assert "90,000" not in json.dumps(hits)


def test_hr_can_search_hr_and_all():
    assert any(h["doc_id"] == "hr-salary-bands" for h in tools.search_knowledge(HR, "salary band"))
    assert any(h["doc_id"] == "all-handbook" for h in tools.search_knowledge(HR, "remote abroad"))


def test_forbidden_equals_missing():
    forbidden = tools.get_document_section(FIN, "hr-salary-bands", "band-structure")
    missing = tools.get_document_section(FIN, "does-not-exist", "band-structure")
    assert forbidden == missing == []


def test_section_by_number():
    out = tools.get_document_section(GEN, "all-handbook", "5.3")
    assert len(out) == 1 and "20 working days" in out[0]["text"]


def test_list_sources_by_team():
    titles = lambda p: {d["title"] for d in tools.list_sources(p)}
    assert titles(GEN) == {"Employee Handbook"}
    assert titles(FIN) == {"Employee Handbook"}
    assert titles(HR) == {"Employee Handbook", "Salary Bands", "Leave Policy"}


def test_keys_hashed_revoked_and_audit_clean():
    raw = auth.add_key("k1", "hr")
    bad = auth.add_key("k2", "hr", revoked=True)
    assert auth.authenticate(raw).team == "hr"
    assert auth.authenticate(bad) is None and auth.authenticate("nope") is None and auth.authenticate(None) is None
    assert raw not in config.KEYS_FILE.read_text()
    tools.search_knowledge(HR, f"my key is {raw} salary")
    log = config.LOG_FILE.read_text()
    assert raw not in log and "90,000" not in log
