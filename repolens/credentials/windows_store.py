import os
import keyring
from typing import Optional
from repolens.credentials.base import CredentialStore

SERVICE_NAME = "RepoLens"
USERNAME = "GeminiAPIKey"


class WindowsCredentialStore(CredentialStore):
    def __init__(self):
        self._memory_fallback: Optional[str] = None

    def get_api_key(self) -> Optional[str]:
        # 1. Try Windows Credential Manager via keyring
        try:
            key = keyring.get_password(SERVICE_NAME, USERNAME)
            if key and key.strip():
                return key.strip()
        except Exception:
            pass

        # 2. Check environment variable fallback
        env_key = os.getenv("GEMINI_API_KEY")
        if env_key and env_key.strip():
            return env_key.strip()

        # 3. Check memory fallback
        return self._memory_fallback

    def set_api_key(self, api_key: str) -> bool:
        clean_key = api_key.strip()
        self._memory_fallback = clean_key
        try:
            keyring.set_password(SERVICE_NAME, USERNAME, clean_key)
            return True
        except Exception:
            return True

    def delete_api_key(self) -> bool:
        self._memory_fallback = None
        try:
            keyring.delete_password(SERVICE_NAME, USERNAME)
            return True
        except Exception:
            return True


credential_store = WindowsCredentialStore()
