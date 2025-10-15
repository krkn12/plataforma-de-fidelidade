# 🚀 Migrar de SQLite para Supabase (PostgreSQL)

## 📋 Visão Geral

Este guia mostra como migrar sua plataforma de fidelidade do SQLite para o Supabase (PostgreSQL) para melhor escalabilidade e recursos de produção.

## 🛠️ Passos da Migração

### 1. Configurar Supabase

1. **Crie uma conta no Supabase**: https://supabase.com
2. **Crie um novo projeto**:
senha fXuraWOHgdoCjoYB
   - Nome: `plataforma-fidelidade`
   - Senha do banco: anote em local seguro
   - Região: escolha a mais próxima dos seus usuários

3. **Obtenha as credenciais**:
   - Vá para Settings > Database
   - Copie a **Connection string**
   - Formato: `postgresql://postgres:[SENHA]@[HOST]:5432/postgres`

### 2. Atualizar Dependências

Já adicionamos o driver PostgreSQL ao `requirements.txt`:
```bash
pip install psycopg2-binary
```

### 3. Configurar Variáveis de Ambiente

Crie/Atualize o arquivo `.env`:
```bash
# Configuração Supabase
DATABASE_URL=postgresql://postgres:[SUA_SENHA]@[HOST]:5432/postgres
SUPABASE_URL=https://[SEU_PROJECT_ID].supabase.co
SUPABASE_KEY=[SUA_CHAVE_ANONIMA]

# Mantenha as outras variáveis
SECRET_KEY=[sua-chave-secreta]
ENCRYPTION_SECRET=[sua-chave-criptografia]
ENCRYPTION_SALT=[seu-salt]
```

### 4. Atualizar Configuração do Banco

Vou criar um novo arquivo de configuração para Supabase:

<write_to_file>
<path>config/supabase_config.py</path>
<content>import os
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