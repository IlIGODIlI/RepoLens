import re
from pathlib import Path
from typing import Set


class SecretRedactor:
    SENSITIVE_FILENAME_PATTERNS: Set[str] = {
        ".env",
        ".env.local",
        ".env.production",
        ".env.development",
        ".env.test",
        "credentials.json",
        "credentials.yml",
        "secrets.json",
        "secrets.yml",
        "id_rsa",
        "id_rsa.pub",
    }

    SENSITIVE_EXTENSIONS: Set[str] = {
        ".pem",
        ".key",
        ".crt",
        ".pfx",
        ".p12",
        ".keystore",
    }

    # Regex patterns for detecting keys & secrets in text
    SECRET_REGEX_PATTERNS = [
        # Google Gemini / Maps API key
        (re.compile(r'AIzaSy[A-Za-z0-9_\-]{33}'), 'AIzaSy[REDACTED_GEMINI_KEY]'),
        # OpenAI API key
        (re.compile(r'sk-[A-Za-z0-9_\-]{32,}'), 'sk-[REDACTED_OPENAI_KEY]'),
        # GitHub tokens
        (re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})'), '[REDACTED_GITHUB_TOKEN]'),
        # JSON Web Tokens
        (re.compile(r'\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}'), '[REDACTED_JWT]'),
        # AWS Access Key ID
        (re.compile(r'(?:AKIA|ASIA)[0-9A-Z]{16}'), '[REDACTED_AWS_KEY_ID]'),
        # AWS Secret Access Key
        (re.compile(r'(?i)aws_secret_access_key\s*=\s*[\'"][A-Za-z0-9/+=]{40}[\'"]'), 'aws_secret_access_key = "[REDACTED]"'),
        # Private Key blocks
        (re.compile(r'-----BEGIN\s+(?:RSA|OPENSSH|EC|DSA)?\s*PRIVATE\s+KEY-----[^\n]*[\s\S]*?-----END\s+(?:RSA|OPENSSH|EC|DSA)?\s*PRIVATE\s+KEY-----'), '[REDACTED_PRIVATE_KEY]'),
        # Generic API Key / Secret assignments
        (re.compile(r'(?i)([\w]*(?:api_key|secret|secret_key|password|passwd|access_token|auth_token))[\'"]?\s*[:=]\s*[\'"][^\'"]{8,}[\'"]'), r'\1 = "[REDACTED]"'),
        # Connection strings with passwords (e.g. postgresql://user:pass@host)
        (re.compile(r'(?i)(mongodb|postgresql|mysql|redis)://[^:]+:[^@]+@'), r'\1://[REDACTED_USER_PASS]@'),
    ]

    @classmethod
    def is_sensitive_file(cls, file_path: str) -> bool:
        p = Path(file_path)
        name = p.name.lower()
        if name in cls.SENSITIVE_FILENAME_PATTERNS or name.startswith(".env"):
            return True
        if p.suffix.lower() in cls.SENSITIVE_EXTENSIONS:
            return True
        return False

    @classmethod
    def redact_secrets(cls, text: str) -> str:
        if not text:
            return text
        redacted = text
        for pattern, replacement in cls.SECRET_REGEX_PATTERNS:
            redacted = pattern.sub(replacement, redacted)
        return redacted


secret_redactor = SecretRedactor()
