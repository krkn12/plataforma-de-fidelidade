# 🚀 Deploy no Vercel - Backend Flask

## 📋 Pré-requisitos

1. **Conta no Vercel**: https://vercel.com
2. **Supabase configurado**: Banco PostgreSQL (seguir `docs/configuracoes/supabase.md`)
3. **Mercado Pago**: Credenciais de produção (opcional)

## ⚙️ Configuração para Vercel

### 1. Arquivos de Configuração

#### `vercel.json` (já criado)
```json
{
  "version": 2,
  "builds": [
    {
      "src": "app.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "app.py"
    },
    {
      "src": "/(.*)",
      "dest": "app.py"
    }
  ]
}
```

#### `app.py` (já criado)
- Arquivo principal otimizado para Vercel
- Handler WSGI configurado
- Configurações de produção automáticas

### 2. Variáveis de Ambiente no Vercel

No dashboard do Vercel, configure estas variáveis:

#### **Obrigatórias:**
```bash
SECRET_KEY=sua-chave-secreta-muito-forte-aqui-minimo-32-caracteres
ENCRYPTION_SECRET=sua-chave-criptografia-minimo-32-caracteres
ENCRYPTION_SALT=seu-salt-minimo-16-caracteres
FLASK_ENV=production
```

#### **Banco de Dados (PostgreSQL/Supabase):**
```bash
DATABASE_URL=postgresql://postgres:[SENHA]@[HOST]:5432/postgres
SUPABASE_URL=https://[PROJECT_ID].supabase.co
SUPABASE_KEY=[CHAVE_ANONIMA]
```

#### **Mercado Pago (Produção):**
```bash
MP_ACCESS_TOKEN=seu-access-token-producao
MP_PUBLIC_KEY=sua-chave-publica-producao
MP_WEBHOOK_SECRET=seu-webhook-secret
```

#### **URLs de Produção:**
```bash
FRONTEND_URL=https://seu-frontend.vercel.app
BACKEND_URL=https://seu-backend.vercel.app
```

## 🚀 Passo a Passo do Deploy

### 1. **Preparar o Projeto**
```bash
# Instalar dependências de produção
pip install -r requirements-deploy.txt

# Testar se funciona localmente
python app.py
```

### 2. **Deploy no Vercel**

#### **Opção A: Vercel CLI (Recomendada)**
```bash
# Instalar Vercel CLI
npm i -g vercel

# Login no Vercel
vercel login

# Deploy inicial
vercel --prod

# Para updates futuros
vercel --prod
```

#### **Opção B: GitHub Integration**
1. Conectar repositório no Vercel
2. Configurar build settings:
   - **Build Command**: `pip install -r requirements-deploy.txt`
   - **Output Directory**: `.`
   - **Install Command**: `python -m pip install --upgrade pip`
3. Deploy automático a cada push

### 3. **Configurar Banco de Dados**

#### **Se usar Supabase:**
1. Execute `scripts/setup_supabase_tables.py` no Supabase
2. Configure as variáveis de ambiente no Vercel
3. Teste a conexão: `scripts/testar_supabase.py`

#### **Se usar SQLite (não recomendado para produção):**
- Funciona automaticamente
- Dados persistem por até 10 segundos (limitação Vercel)

## 🔧 Configurações de Produção

### Otimizações Aplicadas:

1. **Agendador Desabilitado**: APScheduler não funciona em serverless
2. **Logs Estruturados**: Para monitoramento no Vercel
3. **Timeout Otimizado**: 10 segundos (limite Vercel)
4. **Cold Start**: Aplicação inicia rapidamente

### Limitações do Vercel:
- ⏱️ **Timeout**: 10 segundos para funções
- 💾 **Armazenamento**: Dados voláteis (use banco externo)
- 🔄 **State**: Não mantém estado entre requisições
- 📦 **Tamanho**: Limite de 100MB por deployment

## 🧪 Testes Pós-Deploy

### 1. **Testar APIs:**
```bash
# Health check
curl https://seu-backend.vercel.app/api/auth/me

# Testar endpoints principais
curl https://seu-backend.vercel.app/api/customers/stats
curl https://seu-backend.vercel.app/api/auctions
```

### 2. **Verificar Logs:**
- Acesse o dashboard do Vercel
- Vá em Functions > Logs
- Monitore erros e performance

### 3. **Testar Funcionalidades:**
- ✅ Autenticação funcionando
- ✅ APIs retornando dados corretos
- ✅ Banco de dados conectado
- ✅ Webhooks do Mercado Pago configurados

## 🔄 CI/CD Automático

### Configuração GitHub Actions:
```yaml
# .github/workflows/deploy.yml
name: Deploy to Vercel
on:
  push:
    branches: [ main ]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: vercel/action@v20
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
```

## 🛠️ Solução de Problemas Comuns

### **Erro: "Module not found"**
```bash
# Verificar se todas as dependências estão em requirements-deploy.txt
# Limpar cache do Vercel:
vercel --prod --force
```

### **Erro: "Database connection failed"**
```bash
# Verificar DATABASE_URL no dashboard do Vercel
# Testar conexão: scripts/testar_supabase.py
# Verificar se o banco permite conexões externas
```

### **Erro: "Function timeout"**
```bash
# Verificar se há queries demoradas
# Otimizar consultas SQL
# Considerar usar banco externo para operações pesadas
```

## 📊 Monitoramento

### **Logs no Vercel:**
- **Dashboard**: vercel.com/dashboard
- **CLI**: `vercel logs --follow`
- **Métricas**: Performance e erros automáticos

### **Banco de Dados:**
- **Supabase Dashboard**: Monitoramento em tempo real
- **Query Performance**: Logs de consultas lentas
- **Backups**: Configurar backups automáticos

## 🔐 Segurança em Produção

1. **Segredo do JWT**: Use variável de ambiente
2. **Chaves de API**: Nunca commite no código
3. **CORS**: Configure domínios permitidos
4. **Rate Limiting**: Mantenha ativo em produção
5. **Logs de Segurança**: Monitore tentativas de ataque

## 🎯 URLs de Produção

Após deploy bem-sucedido:
- **Backend API**: `https://seu-backend.vercel.app`
- **Frontend**: `https://seu-frontend.vercel.app`
- **Webhooks**: Configure no Mercado Pago

## 🚀 Próximos Passos

1. ✅ **Deploy inicial** do backend
2. 🔄 **Deploy do frontend** no Vercel
3. ⚙️ **Configurar domínio personalizado** (opcional)
4. 🔒 **Configurar SSL** (automático no Vercel)
5. 📊 **Monitorar performance** e erros
6. 🔄 **CI/CD automático** com GitHub

---

**🎉 Parabéns! Seu backend está pronto para produção no Vercel!**