"""
SAP BTP Test Hub - Configuration Manager
Đọc .env và cung cấp config cho toàn bộ hệ thống.
Dùng Singleton pattern - chỉ load 1 lần duy nhất.
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# ── Đường dẫn gốc project ──────────────────────────────────
ROOT_DIR = Path(__file__).parent.parent  # D:\sap-test-hub
ENV_FILE = ROOT_DIR / ".env"


class ConfigManager:
    """
    Singleton: gọi config = ConfigManager() ở bất kỳ đâu
    đều nhận cùng 1 instance đã được load sẵn.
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

        # Load .env file
        if not ENV_FILE.exists():
            raise FileNotFoundError(
                f".env file not found at: {ENV_FILE}\n"
                "Hãy tạo file .env từ template trước khi chạy."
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
    # User Credentials — 4 Roles
    # =========================================================

    def get_credentials(self, role: str) -> dict:
        """
        Trả về username/password cho role chỉ định.
        role: 'requestor' | 'approver' | 'steward' | 'admin'
        """
        role = role.lower().strip()
        allowed = ["requestor", "approver", "steward", "admin"]

        if role not in allowed:
            raise ValueError(
                f"Role '{role}' không hợp lệ. "
                f"Phải là một trong: {allowed}"
            )

        prefix = role.upper()
        username = os.getenv(f"{prefix}_USERNAME", "")
        password = os.getenv(f"{prefix}_PASSWORD", "")

        if not username or not password:
            logger.warning(
                f"Credentials chưa được cấu hình cho role '{role}'. "
                f"Hãy điền {prefix}_USERNAME và {prefix}_PASSWORD vào .env"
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
        Trả về config dict theo format Autogen 0.7.x.
        Tự động chọn provider nếu không truyền vào.
        """
        provider = provider or self.primary_llm_provider

        configs = {
            "groq": {
                "model":    "llama-3.3-70b-versatile",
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
            logger.warning(
                f"Provider '{provider}' không tìm thấy. "
                f"Dùng 'groq' thay thế."
            )
            provider = "groq"

        cfg = configs[provider]

        # Kiểm tra API key có tồn tại không
        if provider != "ollama" and not cfg.get("api_key"):
            logger.warning(
                f"API key cho '{provider}' chưa được cấu hình trong .env"
            )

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
    # Đường dẫn thư mục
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
    # Helper nội bộ
    # =========================================================

    def _require(self, key: str) -> str:
        """Đọc biến môi trường bắt buộc — raise lỗi nếu trống."""
        value = os.getenv(key, "")
        if not value:
            raise ValueError(
                f"Biến môi trường '{key}' chưa được cấu hình. "
                f"Hãy điền vào file .env"
            )
        return value
    # ── Shortcut properties cho AI-generated code ─────────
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
        Kiểm tra toàn bộ config có đủ không.
        Trả về dict với kết quả từng mục.
        Dùng để hiển thị trên Streamlit UI.
        """
        results = {}

        # SAP BTP
        results["SAP_BTP_BASE_URL"] = bool(os.getenv("SAP_BTP_BASE_URL"))
        results["SAP_IDP_URL"]      = bool(os.getenv("SAP_IDP_URL"))

        # Credentials
        for role in self.all_roles:
            prefix = role.upper()
            results[f"{prefix}_USERNAME"] = bool(os.getenv(f"{prefix}_USERNAME"))
            results[f"{prefix}_PASSWORD"] = bool(os.getenv(f"{prefix}_PASSWORD"))

        # AI Keys
        results["GROQ_API_KEY"]        = bool(self.groq_api_key)
        results["GEMINI_API_KEY"]      = bool(self.gemini_api_key)
        results["OPENROUTER_API_KEY"]  = bool(self.openrouter_api_key)

        return results

    def summary(self) -> str:
        """In tóm tắt config ra console — dùng để debug."""
        lines = [
            "=" * 50,
            "  SAP BTP TEST HUB - CONFIG SUMMARY",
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


# ── Singleton instance — import và dùng trực tiếp ──────────
config = ConfigManager()