from datetime import time

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "agente-de-ia-whatsapp"
    app_env: str = "development"
    meta_verify_token: str
    meta_access_token: str = ""
    meta_phone_number_id: str = ""
    meta_graph_version: str = "v23.0"
    gemini_api_key: str
    gemini_model: str = "gemini-3.5-flash-lite"
    salao_nome: str = "Salão Exemplo"
    profissional_nome: str = "Profissional Exemplo"
    # Agenda: dias da semana com atendimento (0 = segunda ... 6 = domingo)
    agenda_dias: list[int] = [1, 2, 3, 4]
    agenda_abertura: time = time(9)
    agenda_fechamento: time = time(17)
    agenda_almoco_inicio: time | None = time(12)
    agenda_almoco_fim: time | None = time(13)
    agenda_passo_min: int = 30
    agenda_dias_a_frente: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
