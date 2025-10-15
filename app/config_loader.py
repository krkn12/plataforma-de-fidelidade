from importlib import import_module
from dotenv import load_dotenv
import os

def load_config(app):
    # Carrega .env (se existir)
    load_dotenv()
    
    # Verificar se deve usar Supabase
    db_url = os.environ.get("DATABASE_URL", "")
    if db_url.startswith("postgresql://"):
        # Usar configuração do Supabase
        try:
            config_module = import_module("config.supabase_config")
            app.config.from_object(config_module.SupabaseConfig)
            print("🚀 Usando Supabase (PostgreSQL)")
        except Exception as e:
            print(f"❌ Erro ao carregar configuração Supabase: {e}")
            # Fallback para configuração padrão
            _load_fallback_config(app)
    else:
        # Usar configuração padrão (SQLite)
        try:
            config_module = import_module("config.config")
            app.config.from_object(config_module.Config)
            print("📁 Usando SQLite (desenvolvimento)")
        except Exception:  # fallback minimal
            _load_fallback_config(app)

def _load_fallback_config(app):
    """Configuração fallback mínima"""
    app.config["SECRET_KEY"] = "dev-secret-key-change-me"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///instance/app.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    print("⚠️ Usando configuração fallback mínima")
