import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class SupabaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    QR_CODE_SECRET = os.environ.get("QR_CODE_SECRET", "qr-code-secret-key-change-in-production")
    
    # Configuração Supabase
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        # Fallback para SQLite se não configurado
        f"sqlite:///{(BASE_DIR / 'instance' / 'app.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": 10,
        "max_overflow": 20
    }
    
    QR_CODE_TIMEOUT_MINUTES = 5
    
    # Configurações Supabase específicas
    SUPABASE_URL = os.environ.get("SUPABASE_URL")
    SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
    
    @staticmethod
    def is_supabase_configured():
        """Verifica se Supabase está configurado"""
        db_url = os.environ.get("DATABASE_URL", "")
        return db_url.startswith("postgresql://")