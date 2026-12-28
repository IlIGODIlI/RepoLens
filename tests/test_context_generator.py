import pytest
from pathlib import Path
from repolens.context.redactor import secret_redactor
from repolens.context.budget import ContextBudgetLevel, ContextBudgetConfig
from repolens.context.generator import RepositoryContextGenerator
from repolens.core.repository import RepositoryManager


def test_secret_redactor():
    assert secret_redactor.is_sensitive_file(".env") is True
    assert secret_redactor.is_sensitive_file("config/key.pem") is True
    assert secret_redactor.is_sensitive_file("src/main.py") is False

    # Fake values, assembled at runtime so secret scanners don't flag this file
    gemini_key = "AIzaSy" + "x" * 33
    aws_key = "AKIA" + "X" * 16
    raw_code = """
    GEMINI_KEY = "%s"
    AWS_KEY = "%s"
    DB_URL = "postgresql://admin:hunter2pass@db.example.com/app"
    """ % (gemini_key, aws_key)

    clean_code = secret_redactor.redact_secrets(raw_code)

    assert gemini_key not in clean_code
    assert aws_key not in clean_code
    assert "hunter2pass" not in clean_code
    assert "[REDACTED_GEMINI_KEY]" in clean_code
    assert "[REDACTED_AWS_KEY_ID]" in clean_code
    assert "[REDACTED_USER_PASS]" in clean_code


def test_context_budget_estimator():
    sample_text = "a" * 400
    assert ContextBudgetConfig.estimate_tokens(sample_text) == 100


def test_repository_context_generator(tmp_path: Path):
    (tmp_path / "src").mkdir()
    f1 = tmp_path / "src" / "app.py"
    f1.write_text("""
class AuthService:
    def login(self, username, password):
        pass

@app.post("/login")
def login_route():
    return AuthService().login("admin", "secret123")
""", encoding="utf-8")

    manager = RepositoryManager(str(tmp_path))
    manager.scan_and_ingest()

    generator = RepositoryContextGenerator(
        repo_path=tmp_path,
        graph_engine=manager.graph_engine,
        git_manager=manager.git_manager,
    )

    md, tokens = generator.generate_context(budget_level=ContextBudgetLevel.BALANCED, enrich_with_llm=False)

    assert tokens > 0
    assert "# RepoLens Repository Context" in md
    assert "AuthService" in md
    assert "/login" in md
    assert "POST" in md
    assert "# 9. Instructions for External LLM Consumer" in md
