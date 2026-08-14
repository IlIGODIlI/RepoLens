import os
import pytest
from repolens.credentials.windows_store import WindowsCredentialStore


def test_credential_store_fallback():
    store = WindowsCredentialStore()
    
    # Test setting and retrieving
    store.set_api_key("test_key_12345")
    assert store.get_api_key() == "test_key_12345"

    # Test deletion
    store.delete_api_key()
    # If environment variable is unset, should return None
    if not os.getenv("GEMINI_API_KEY"):
        assert store.get_api_key() is None
