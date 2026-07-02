from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "FamilyCopilot API"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/familycopilot"

    jwt_secret: str = "change_me_in_production"
    jwt_algorithm: str = "HS256"
    access_token_expire_seconds: int = 1800
    refresh_token_expire_seconds: int = 1209600

    entra_tenant_id: str = ""
    entra_client_id: str = ""
    entra_openid_config_url: str = ""
    entra_dev_bypass: bool = True

    # Redis (rate limiting + refresh token blacklist cache)
    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # Azure OpenAI (AI assistant)
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-06-01"

    # Email (verification + password reset)
    # When no provider is configured, codes are logged. With AUTH_RETURN_CODE=true the
    # API also returns the code in the response so the flow is usable without email infra.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "no-reply@familycopilot.local"
    smtp_use_tls: bool = True
    auth_return_code: bool = True
    email_code_ttl_seconds: int = 1800

    cors_allow_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

    @property
    def azure_openai_configured(self) -> bool:
        return bool(self.azure_openai_endpoint and self.azure_openai_api_key and self.azure_openai_deployment)

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)



settings = Settings()
