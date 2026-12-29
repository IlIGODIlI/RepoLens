"""Shared fixtures.

Every test runs against an in-memory keyring. Without this, the credential tests
would overwrite and delete the developer's real saved Gemini key.

Git gets a fixed identity too, so the tests don't depend on the developer's settings.
"""
import os

import keyring
import pytest
from keyring.backend import KeyringBackend


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self):
        super().__init__()
        self._items = {}

    def get_password(self, service, username):
        return self._items.get((service, username))

    def set_password(self, service, username, password):
        self._items[(service, username)] = password

    def delete_password(self, service, username):
        self._items.pop((service, username), None)


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch):
    previous = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring())
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("repolens.config.config.GEMINI_API_KEY", "")
    yield
    keyring.set_keyring(previous)


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "RepoLens Tester")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")
