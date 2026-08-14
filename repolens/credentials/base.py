from abc import ABC, abstractmethod
from typing import Optional


class CredentialStore(ABC):
    @abstractmethod
    def get_api_key(self) -> Optional[str]:
        """Retrieve stored Gemini API key."""
        pass

    @abstractmethod
    def set_api_key(self, api_key: str) -> bool:
        """Store Gemini API key securely."""
        pass

    @abstractmethod
    def delete_api_key(self) -> bool:
        """Delete stored Gemini API key."""
        pass
