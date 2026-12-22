from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./ats.db"
    jwt_secret: str = "troque-esta-chave-em-producao-com-32-caracteres"
    jwt_expira_horas: int = 12
    cors_origens: str = "http://localhost:8000,http://127.0.0.1:5500"

    limite_gratis_mes: int = 5
    limite_pro_mes: int = 100
    curriculos_gratis_mes: int = 1
    curriculos_pro_mes: int = 100
    max_corpo_bytes: int = 3_000_000
    max_vaga_caracteres: int = 15_000

    cadastros_por_ip_hora: int = 5
    tentativas_login: int = 5
    confiar_cabecalhos_proxy: bool = False
    docs_publicas: bool = True

    # Pagamentos (Mercado Pago). Sem o token, a compra fica indisponível.
    mp_access_token: str = ""
    mp_webhook_secret: str = ""
    preco_pro: float = 14.90
    dias_pro: int = 30
    api_publica: str = "http://127.0.0.1:8000"
    site_url: str = "http://127.0.0.1:5500"

    @property
    def pagamentos_ativos(self) -> bool:
        return bool(self.mp_access_token)

    @property
    def origens(self) -> list[str]:
        return [o.strip() for o in self.cors_origens.split(",") if o.strip()]


settings = Settings()

if not settings.database_url.startswith("sqlite") and len(settings.jwt_secret) < 32:
    raise RuntimeError("JWT_SECRET precisa ter pelo menos 32 caracteres em produção.")
