import os

import pytest

os.environ["KNOWLEDGE_API_KEYS"] = "hr:hr_key,finance:finance_key,general:general_key"
os.environ["KNOWLEDGE_REVOKED_KEYS"] = "revoked_key"


@pytest.fixture(autouse=True)
def isolated_audit_log(tmp_path, monkeypatch):
    path = tmp_path / "audit.jsonl"
    monkeypatch.setenv("AUDIT_LOG", str(path))
    return path
