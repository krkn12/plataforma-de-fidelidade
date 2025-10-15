# 🔧 Configurar Supabase para sua Plataforma de Fidelidade

## 📋 Passos para Obter Credenciais do Supabase

### 1. Criar Projeto Supabase
1. Acesse https://supabase.com
2. Faça login ou crie uma conta
3. Clique em "New Project"
4. Configure:
   - **Project Name**: `plataforma-fidelidade`
   - **Database Password**: Crie uma senha forte (anote!)
   - **Region**: Escolha a mais próxima do Brasil (South East Asia)
   - **Organization**: Selecione ou crie uma

### 2. Obter Credenciais do Banco

#### Método 1: Via Dashboard (Recomendado)
1. No seu projeto, vá para **Settings** > **Database**
2. Copie a **Connection string**
3. Formato será: `postgresql://postgres:[SENHA]@[HOST]:5432/postgres`

#### Método 2: Via API
1. Vá para **Settings** > **API**
2. Copie:
   - **Project URL**: `https://[PROJECT_ID].supabase.co`
   - **anon public**: `eyJ...` (chave longa)

### 3. Configurar Arquivo .env

Substitua os placeholders no seu arquivo `.env`:

```bash
# Supabase - Configurações do Banco de Dados
DATABASE_URL=postgresql://postgres:SUA_SENHA_AQUI.db.ey...r0.supabase.co:5432/postgres
SUPABASE_URL=https://SEU_PROJECT_ID.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

## 🚀 Configuração Automática

### Opção 1: Script de Configuração
```bash
# Execute este script para configurar automaticamente
python scripts/configurar_supabase.py
```

### Opção 2: Manual
Edite o arquivo `.env` com suas credenciais reais.

## 🔄 Testar Conexão

### 1. Instalar psycopg2
```bash
pip install psycopg2-binary==2.9.7
```

### 2. Testar Conexão
```bash
python scripts/testar_supabase.py
```

### 3. Criar Tabelas
```bash
python scripts/setup_supabase_tables.py
```

### 4. Migrar Dados (se tiver SQLite)
```bash
python scripts/migrate_to_supabase.py
```

## 📝 Exemplo de .env Configurado

```bash
# Supabase - Configurações do Banco de Dados
DATABASE_URL=postgresql://postgres:abc123!@xyz.db.supabase.co:5432/postgres
SUPABASE_URL=https://xyz.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Inh5eiIsInJvbGUiOiJhbm9uIiwiaWF0IjoxNjM1MjM0NTY3LCJleHAiOjE5NTA4MTA1Njd9.abc123...

# Flask - Configuração mínima para desenvolvimento
FLASK_ENV=development
SECRET_KEY=your-super-secret-key-here-change-this-in-production-123456789

# Mercado Pago - Configurações para desenvolvimento
MP_ACCESS_TOKEN=APP_USR-4056242522588540-100720-683e065271313f2790f60469a4baac2a-2235264298
MP_PUBLIC_KEY=APP_USR-4a490ff5-7f5a-4e8c-8648-bcbb9b9342a2
MP_WEBHOOK_SECRET=d677484fe58f1b91d2e6d1f500a33cf3d1b822e3939eb172958a5c8597a6c391

# Admin - Credenciais básicas para desenvolvimento
ADMIN_EMAIL=admin@gmail.com
ADMIN_PASSWORD=32588589

# Criptografia - Chaves para desenvolvimento
ENCRYPTION_SECRET=1234567890123456789012345678901234567890123456789012345678901234
ENCRYPTION_SALT=1234567890123456

# Rate limiting - Configurações básicas
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_AUTH_PER_MINUTE=5

# Security Headers - Habilitado
SECURITY_HEADERS_ENABLED=true

# QR Code Security - Chave básica
QR_CODE_SECRET=qr-code-secret-key-change-in-production-12345678901234567890
```

## 🔍 Verificar Funcionamento

Após configurar, execute:

```bash
# 1. Parar aplicação atual (Ctrl+C)
# 2. Iniciar com Supabase
python run.py
```

Deverá aparecer:
```
🚀 Usando Supabase (PostgreSQL)
```

## ❌ Solução de Problemas

### Erro: "could not connect to server"
- Verifique se DATABASE_URL está correta
- Confirme se o projeto Supabase está ativo

### Erro: "password authentication failed"
- Verifique a senha no DATABASE_URL
- Reset a senha no painel do Supabase se necessário

### Erro: "psycopg2 not installed"
```bash
pip install psycopg2-binary==2.9.7
```

## 🎯 Próximos Passos

1. ✅ Configure o .env com suas credenciais
2. ✅ Instale psycopg2-binary
3. ✅ Teste a conexão
4. ✅ Crie as tabelas
5. ✅ Inicie a aplicação

Sua plataforma estará rodando com Supabase! 🚀