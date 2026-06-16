from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Steuerberater Rechnungssystem"
    secret_key: str = "change-me-in-production-use-env-var"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    database_url: str = "sqlite:///./tax_consultant.db"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    upload_dir: str = "./uploads"

    class Config:
        env_file = ".env"


settings = Settings()
