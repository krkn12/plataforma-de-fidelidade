# 🔧 Instalação de Dependências no Windows

## ❌ Erro Atual
O erro `pg_config executable not found` acontece porque o `psycopg2-binary` precisa compilar código nativo no Windows.

## ✅ Soluções

### Opção 1: Usar Versão Anterior (Recomendado)
```bash
# Instalar uma versão mais estável
pip install psycopg2-binary==2.9.7

# Depois continuar com as outras dependências
pip install -r requirements.txt
```

### Opção 2: Instalar Dependências Separadamente
```bash
# Instalar Flask e dependências básicas primeiro
pip install Flask==3.0.0
pip install Flask-SQLAlchemy==3.1.1
pip install SQLAlchemy==2.0.32
pip install Flask-Login==0.6.3
pip install Flask-WTF==1.2.1
pip install email-validator==2.2.0
pip install python-dotenv==1.0.1
pip install Flask-Migrate==4.0.7

# Instalar psycopg2 separadamente
pip install psycopg2-binary==2.9.7

# Instalar resto das dependências
pip install Flask-RESTful==0.3.10
pip install Flask-JWT-Extended==4.6.0
pip install Flask-CORS==4.0.0
pip install mercadopago==2.3.0
pip install APScheduler==3.10.4
pip install cryptography==42.0.5
pip install Flask-Limiter==3.5.0
pip install Flask-Talisman==1.1.0
pip install bleach==6.1.0
pip install "qrcode[pil]>=7.4.2"
pip install "Pillow>=10.0.0"
pip install Flask-SocketIO==5.3.6
pip install python-socketio==5.10.0
pip install eventlet==0.33.3
pip install PyJWT==2.8.0
```

### Opção 3: Usar Conda (Se tiver)
```bash
# Criar ambiente conda
conda create -n fidelidade python=3.9
conda activate fidelidade

# Instalar psycopg2 via conda
conda install psycopg2

# Instalar resto via pip
pip install -r requirements.txt
```

### Opção 4: Usar Docker (Avançado)
Se tiver problemas persistentes, considere usar Docker:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependências Python
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["python", "run.py"]
```

## 🚀 Comandos para Resolver Agora

Execute estes comandos em ordem:

```bash
# 1. Limpar instalação anterior
pip uninstall psycopg2-binary -y

# 2. Instalar versão compatível
pip install psycopg2-binary==2.9.7

# 3. Tentar instalar requirements novamente
pip install -r requirements.txt

# 4. Se ainda falhar, pular psycopg2 e instalar o resto
pip install -r requirements.txt --ignore-installed psycopg2-binary

# 5. Rodar a aplicação
python run.py
```

## 🔄 Continuar sem Supabase por Enquanto

Se quiser usar a aplicação agora sem migrar para Supabase:

1. **Use SQLite (configuração atual)**:
   ```bash
   # O sistema já usa SQLite por padrão
   python run.py
   ```

2. **Configure Supabase depois**:
   - Quando quiser migrar, siga o guia `MIGRAR_SUPABASE.md`
   - O sistema detectará automaticamente quando configurar

## 📝 Verificação

Após instalar, verifique se tudo funcionou:

```bash
python -c "import psycopg2; print('✅ psycopg2 instalado com sucesso!')"
python run.py
```

Se aparecer "✅ psycopg2 instalado com sucesso!" e a aplicação iniciar, está tudo pronto!