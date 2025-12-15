"""
Uygulama konfigürasyon ayarları
"""
import os
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class AppConfig:
    MEILI_HOST: str = os.getenv('MEILI_HOST', 'http://localhost:7700')
    MEILI_MASTER_KEY: str = os.getenv('MEILI_MASTER_KEY', 'masterKey123')
    INDEX_NAME: str = 'app_blog_chunks'
    

    OPENROUTER_API_KEY: Optional[str] = os.getenv('OPENROUTER_API_KEY')
    
    SCORE_THRESHOLD: float = 0.75
    SEARCH_LIMIT: int = 5
    SEMANTIC_RATIO: float = 0.5
    
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 120
    MIN_CHUNK_SIZE: int = 60
    
    EMBEDDING_MODEL: str = "openai/text-embedding-3-small"
    LLM_MODEL: str = "google/gemini-2.5-flash"
    LLM_TEMPERATURE: float = 0.7
    
    ELASTIC_URL: Optional[str] = os.getenv('ELASTIC_URL')
    DEFAULT_CATEGORIES: List[str] = None
    
    FLASK_HOST: str = '0.0.0.0'
    FLASK_PORT: int = 5000
    FLASK_DEBUG: bool = False
    
    MYSQL_HOST: str = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT: int = int(os.getenv('MYSQL_PORT', '3306'))
    MYSQL_USER: str = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD: str = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE: str = os.getenv('MYSQL_DATABASE', 'app_chatbot')
    
    JWT_SECRET_KEY: str = os.getenv('JWT_SECRET_KEY')
    
    CHAT_WINDOW_SIZE: int = int(os.getenv('CHAT_WINDOW_SIZE', '5'))
    
    def __post_init__(self):
        if self.DEFAULT_CATEGORIES is None:
            self.DEFAULT_CATEGORIES = [
                "kategori1",
                "kategori2", 
                "kategori3"
            ]
    
    
    def validate(self) -> List[str]:
        missing = []
        

        if not self.OPENROUTER_API_KEY:
            missing.append('OPENROUTER_API_KEY')
        if not self.ELASTIC_URL:
            missing.append('ELASTIC_URL')
            
        return missing

config = AppConfig()
