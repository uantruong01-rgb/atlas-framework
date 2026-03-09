"""
ATLAS Framework - Configuration Manager
Reads .env and provides config for the entire system.
Uses Singleton pattern - loads only once.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# -- Project root path --------------------------------------------------
ROOT_DIR = Path(__file__).parent.parent  # D:\sap-test-hub
ENV_FILE = ROOT_DIR / ".env"


class ConfigManager:
    """
    Singleton: call config = ConfigManager() anywhere
    and receive the same pre-loaded instance.
    """
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        if not ENV_FILE.exists():
            raise FileNotFoundError(
                f".env file not found at: {ENV_FILE}\n"
                "Please create the .env file from the template before running."
            )

        load_dotenv(ENV_FILE)
        logger.info(f"Config loaded from: {ENV_FILE}")
        self._initialized = True

    # =========================================================
    # SAP BTP
    # =========================================================

    @property
    def sap_base_url(self) -> str:
        return self._require("SAP_BTP_BASE_URL")

    @property
    def sap_idp_url(self) -> str:
        return self._require("SAP_IDP_URL")

    @property
    def test_environment(self) -> str:
        return os.getenv("TEST_ENVIRONMENT", "dev")

    # =========================================================
    # User Credentials -- 4 Roles
    # =========================================================

    def get_credentials(self, role: str) -> dict:
        """
        Return username/password for the specified role.
        role: 'requestor' | 'approver' | 'steward' | 'admin'
        """
        role = role.lower().strip()
        allowed = ["requestor", "approver", "steward", "admin"]

        if role not in allowed:
            raise ValueError(
                f"Role '{role}' is not valid. "
                f"Must be one of: {allowed}"
            )

        prefix = role.upper()
        username = os.getenv(f"{prefix}_USERNAME", "")
        password = os.getenv(f"{prefix}_PASSWORD", "")

        if not username or not password:
            logger.warning(
                f"Credentials not configured for role '{role}'. "
                f"Please set {prefix}_USERNAME and {prefix}_PASSWORD in .env"
            )

        return {
            "role":     role,
            "username": username,
            "password": password,
        }

    @property
    def all_roles(self) -> list[str]:
        return ["requestor", "approver", "steward", "admin"]

    # =========================================================
    # AI Providers
    # =========================================================

    @property
    def primary_llm_provider(self) -> str:
        return os.getenv("PRIMARY_LLM_PROVIDER", "groq")

    @property
    def primary_llm_model(self) -> str:
        return os.getenv("PRIMARY_LLM_MODEL", "llama-3.3-70b-versatile")

    @property
    def groq_api_key(self) -> str:
        return os.getenv("GROQ_API_KEY", "")

    @property
    def gemini_api_key(self) -> str:
        return os.getenv("GEMINI_API_KEY", "")

    @property
    def openrouter_api_key(self) -> str:
        return os.getenv("OPENROUTER_API_KEY", "")

    def get_llm_config(self, provider: str = None) -> dict:
        """
        Return config dict for the specified LLM provider.
        Auto-selects primary provider if none specified.
        """
        provider = provider or self.primary_llm_provider

        configs = {
            "groq": {
                "model":    self.primary_llm_model,
                "api_key":  self.groq_api_key,
                "base_url": "https://api.groq.com/openai/v1",
                "api_type": "openai",
            },
            "gemini": {
                "model":    "gemini-1.5-flash",
                "api_key":  self.gemini_api_key,
                "api_type": "google",
            },
            "openrouter": {
                "model":    "meta-llama/llama-3.1-70b-instruct:free",
                "api_key":  self.openrouter_api_key,
                "base_url": "https://openrouter.ai/api/v1",
                "api_type": "openai",
            },
            "ollama": {
                "model":    "llama3.1:8b",
                "api_key":  "ollama",
                "base_url": "http://localhost:11434/v1",
                "api_type": "openai",
            },
        }

        if provider not in configs:
            logger.warning(f"Provider '{provider}' not found. Using 'groq'.")
            provider = "groq"

        cfg = configs[provider]

        if provider != "ollama" and not cfg.get("api_key"):
            logger.warning(f"API key for '{provider}' not configured in .env")

        return cfg

    # =========================================================
    # Playwright
    # =========================================================

    @property
    def is_headless(self) -> bool:
        val = os.getenv("PLAYWRIGHT_HEADLESS", "false")
        return val.lower() == "true"

    @property
    def slow_mo(self) -> int:
        return int(os.getenv("PLAYWRIGHT_SLOW_MO", "100"))

    @property
    def default_timeout(self) -> int:
        return int(os.getenv("PLAYWRIGHT_TIMEOUT", "30000"))

    # =========================================================
    # Directory Paths
    # =========================================================

    @property
    def root_dir(self) -> Path:
        return ROOT_DIR

    @property
    def sessions_dir(self) -> Path:
        path = ROOT_DIR / "sessions"
        path.mkdir(exist_ok=True)
        return path

    @property
    def projects_dir(self) -> Path:
        path = ROOT_DIR / "projects"
        path.mkdir(exist_ok=True)
        return path

    @property
    def reports_dir(self) -> Path:
        path = ROOT_DIR / "reports"
        path.mkdir(exist_ok=True)
        return path

    @property
    def screenshots_dir(self) -> Path:
        path = ROOT_DIR / "reports" / "screenshots"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def videos_dir(self) -> Path:
        path = ROOT_DIR / "reports" / "videos"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def logs_dir(self) -> Path:
        path = ROOT_DIR / "logs"
        path.mkdir(exist_ok=True)
        return path

    # =========================================================
    # Logging
    # =========================================================

    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO").upper()

    # =========================================================
    # Internal Helpers
    # =========================================================

    def _require(self, key: str) -> str:
        """Read a required environment variable -- raise error if empty."""
        value = os.getenv(key, "")
        if not value:
            raise ValueError(
                f"Required environment variable '{key}' is not configured. "
                f"Please set it in the .env file."
            )
        return value

    # -- Shortcut properties for AI-generated code --
    @property
    def requestor_username(self) -> str:
        return self.get_credentials("requestor")["username"]

    @property
    def requestor_password(self) -> str:
        return self.get_credentials("requestor")["password"]

    @property
    def approver_username(self) -> str:
        return self.get_credentials("approver")["username"]

    @property
    def approver_password(self) -> str:
        return self.get_credentials("approver")["password"]

    @property
    def steward_username(self) -> str:
        return self.get_credentials("steward")["username"]

    @property
    def steward_password(self) -> str:
        return self.get_credentials("steward")["password"]

    @property
    def admin_username(self) -> str:
        return self.get_credentials("admin")["username"]

    @property
    def admin_password(self) -> str:
        return self.get_credentials("admin")["password"]

    def validate(self) -> dict:
        """
        Check that all required config values are present.
        Returns a dict with pass/fail for each item.
        Used to display status on the Streamlit UI.
        """
        results = {}

        results["SAP_BTP_BASE_URL"] = bool(os.getenv("SAP_BTP_BASE_URL"))
        results["SAP_IDP_URL"]      = bool(os.getenv("SAP_IDP_URL"))

        for role in self.all_roles:
            prefix = role.upper()
            results[f"{prefix}_USERNAME"] = bool(os.getenv(f"{prefix}_USERNAME"))
            results[f"{prefix}_PASSWORD"] = bool(os.getenv(f"{prefix}_PASSWORD"))

        results["GROQ_API_KEY"]       = bool(self.groq_api_key)
        results["GEMINI_API_KEY"]     = bool(self.gemini_api_key)
        results["OPENROUTER_API_KEY"] = bool(self.openrouter_api_key)

        return results

    def summary(self) -> str:
        """Print config summary to console -- useful for debugging."""
        lines = [
            "=" * 50,
            "  ATLAS FRAMEWORK - CONFIG SUMMARY",
            "=" * 50,
            f"  Environment : {self.test_environment}",
            f"  SAP URL     : {os.getenv('SAP_BTP_BASE_URL', 'NOT SET')}",
            f"  LLM Provider: {self.primary_llm_provider}",
            f"  LLM Model   : {self.primary_llm_model}",
            f"  Headless    : {self.is_headless}",
            f"  Slow Mo     : {self.slow_mo}ms",
            f"  Timeout     : {self.default_timeout}ms",
            "",
            "  Credentials:",
        ]
        for role in self.all_roles:
            creds = self.get_credentials(role)
            status = "✓" if creds["username"] else "✗"
            lines.append(f"    {status} {role:12} {creds['username'] or 'NOT SET'}")

        lines.append("=" * 50)
        return "\n".join(lines)


# -- Singleton instance -- import and use directly ----------
config = ConfigManager()
