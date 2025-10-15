# ⚙️ Configurações Consolidadas - Plataforma de Fidelidade

## 📋 Variáveis de Ambiente Essenciais

Todas as configurações necessárias estão consolidadas aqui. Copie para seu `.env`:

```bash
# === CONFIGURAÇÕES BÁSICAS ===
SECRET_KEY=sua-chave-secreta-super-segura-aqui-minimo-32-caracteres
FLASK_ENV=development

# === BANCO DE DADOS ===
# SQLite (padrão)
DATABASE_URL=sqlite:///instance/app.db

# PostgreSQL (Supabase)
# DATABASE_URL=postgresql://postgres:[SENHA]@[HOST]:5432/postgres
# SUPABASE_URL=https://[PROJECT_ID].supabase.co
# SUPABASE_KEY=[CHAVE_ANONIMA]

# === CRIPTOGRAFIA ===
ENCRYPTION_SECRET=sua-chave-criptografia-minimo-32-caracteres-aqui
ENCRYPTION_SALT=seu-salt-minimo-16-caracteres-aqui

# === MERCADO PAGO ===
MP_ACCESS_TOKEN=seu-access-token-mercado-pago
MP_PUBLIC_KEY=sua-chave-publica-mercado-pago
MP_WEBHOOK_SECRET=seu-webhook-secret

# === FRONTEND ===
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:5000

# === ADMIN (opcional) ===
ADMIN_EMAIL=admin@local
ADMIN_PASSWORD=admin123

# === RATE LIMITING ===
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_AUTH_PER_MINUTE=5

# === QR CODES ===
QR_CODE_SECRET=chave-secreta-qr-code-minimo-32-caracteres
QR_CODE_TIMEOUT_MINUTES=5
```

## 🔧 Configuração por Ambiente

### Desenvolvimento
```bash
FLASK_ENV=development
DATABASE_URL=sqlite:///instance/app.db
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:5000
```

### Produção
```bash
FLASK_ENV=production
# DATABASE_URL com PostgreSQL
FRONTEND_URL=https://seusite.com
BACKEND_URL=https://api.seusite.com
```

## 📝 Arquivos de Configuração

- **`.env`**: Configurações locais (não commitar)
- **`.env.example`**: Template com todas as variáveis necessárias
- **`config/config.py`**: Configurações do Flask
- **`config/supabase_config.py`**: Configurações específicas do Supabase

## 🚀 Inicialização Rápida

1. **Copie o template**:
   ```bash
   cp .env.example .env
   ```

2. **Configure as variáveis essenciais**:
   ```bash
   SECRET_KEY=sua-chave-secreta-muito-longa-aqui
   ENCRYPTION_SECRET=sua-chave-criptografia-aqui
   ENCRYPTION_SALT=seu-salt-aqui
   ```

3. **Configure Mercado Pago (opcional)**:
   ```bash
   MP_ACCESS_TOKEN=seu-token-aqui
   MP_PUBLIC_KEY=sua-chave-publica-aqui
   ```

4. **Inicie o sistema**:
   ```bash
   python run.py
   ```

## 🔍 Verificação de Configuração

Execute o script de verificação:
```bash
python scripts/create_tables.py
```

O sistema irá validar automaticamente todas as configurações necessárias.