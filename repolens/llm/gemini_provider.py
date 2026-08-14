import os
import warnings
from typing import Optional, List
from google import genai
from repolens.config import config
from repolens.credentials.windows_store import credential_store
from repolens.llm.base import LLMProvider

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", message=".*automatic function calling.*")


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        # Retrieve key from parameter -> credential_store -> config -> env
        self.api_key = (
            api_key
            or credential_store.get_api_key()
            or config.GEMINI_API_KEY
            or os.getenv("GEMINI_API_KEY", "")
        )
        self.model_name = model_name or config.GEMINI_MODEL or "gemini-2.5-flash"
        self.fallback_models = [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
            "gemini-1.5-flash-latest",
            "gemini-1.5-pro-latest",
            "gemini-1.5-flash",
            "gemini-1.5-pro",
        ]
        self.client = None

        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                self.client = None

    def is_connected(self) -> bool:
        return self.client is not None and bool(self.api_key)

    def _discover_models(self) -> List[str]:
        """Dynamically list available text models supporting generateContent for the user's API key."""
        if not self.is_connected():
            return []
        try:
            discovered = []
            for m in self.client.models.list():
                if not getattr(m, "name", None):
                    continue
                clean_name = m.name.replace("models/", "")
                name_lower = clean_name.lower()

                # Exclude TTS, Audio-only, Embedding, and Image generation specialized models
                if any(x in name_lower for x in ["-tts", "-audio", "-embed", "imagen", "embedding", "-realtime"]):
                    continue

                actions = getattr(m, "supported_actions", []) or []
                actions_str = str(actions)
                if "generateContent" in actions or "generateContent" in actions_str:
                    discovered.append(clean_name)
            return discovered
        except Exception:
            return []

    def generate_response(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        if not self.is_connected():
            return (
                "⚠️ **Gemini API Key is missing or unconfigured.**\n\n"
                "Local repository operations (scanning, graph building, AST analysis) are fully active offline.\n"
                "To enable Gemini AI reasoning, click **Settings** to connect your Gemini API Key."
            )

        full_contents = prompt
        if system_instruction:
            full_contents = f"System Instruction: {system_instruction}\n\nUser Question:\n{prompt}"

        # 1. Build prioritized list of candidate model names
        discovered = self._discover_models()
        candidate_models: List[str] = []

        if self.model_name:
            clean_target = self.model_name.replace("models/", "")
            if not any(x in clean_target.lower() for x in ["-tts", "-audio", "-embed"]):
                candidate_models.append(clean_target)

        # Prioritize discovered working text models from ListModels API
        for m in discovered:
            if m not in candidate_models:
                candidate_models.append(m)

        # Add fallback candidates
        for m in self.fallback_models:
            if m not in candidate_models:
                candidate_models.append(m)

        last_error = None
        for model in candidate_models:
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=full_contents,
                )
                if response and response.text:
                    self.model_name = model  # Lock in working text model name
                    return response.text
            except Exception as e:
                err_str = str(e)
                last_error = err_str
                # If model not found (404), unsupported modality (400), or deprecated, try next candidate model
                if any(k in err_str for k in ["404", "400", "NOT_FOUND", "INVALID_ARGUMENT", "modality", "no longer available"]):
                    continue
                else:
                    return f"❌ Error communicating with Gemini API: {err_str}"

        return f"❌ Error communicating with Gemini API: {last_error}"
