from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    GROQ_API_KEY: str
    GOOGLE_API_KEY: str
    GOOGLE_CSE_ID: str
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    DOMAINS: List[str] = [
        "marketing",
        "finance",
        "sales",
        "revenue",
        "personal_goals",
        "product_development"
    ]
    
    class Config:
        env_file = ".env"

settings = Settings() 