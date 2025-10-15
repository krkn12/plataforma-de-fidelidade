# 📊 Guia de Teste do Dashboard

## 🔍 Como Diagnosticar Problemas no Dashboard

### 1. Acessar a Página de Depuração
Abra seu navegador e acesse: `http://localhost:5173/debug`

Esta página mostrará:
- Informações do usuário autenticado
- Respostas das APIs de stats e bônus
- Erros detalhados, se houver

### 2. Verificar o Console do Navegador
1. Abra o Dashboard: `http://localhost:5173/dashboard`
2. Pressione F12 para abrir as Ferramentas de Desenvolvedor
3. Vá para a aba "Console"
4. Procure por mensagens de erro

### 3. Verificar os Endpoints da API

#### Endpoint de Stats
```
GET /api/customers/stats
```
Deve retornar:
```json
{
  "total_points": 100,
  "frozen_points": 0,
  "available_points": 100,
  "total_bonus_points": 50,
  "subscription_plan": "Nenhum",
  "subscription_status": "inactive"
}
```

#### Endpoint de Bônus
```
GET /api/customers/bonus-info
```
Deve retornar:
```json
{
  "bonus_info": {
    "has_active_subscription": false,
    "monthly_bonus_points": 0,
    "bonus_percentage": 0.0,
    "loyalty_bonus_points": 0,
    "next_monthly_bonus": null,
    "loyalty_bonus_available": 0
  }
}
```

### 4. Verificar Autenticação

#### Endpoint de Usuário Atual
```
GET /api/auth/me
```
Deve retornar:
```json
{
  "user": {
    "id": 1,
    "email": "cliente@example.com",
    "name": "Cliente Teste",
    "role": "customer",
    "customer_id": 1,
    "unique_id": "ABC12345",
    "points_balance": 100
  }
}
```

## 🛠️ Soluções para Problemas Comuns

### Problema: Dashboard não carrega os dados
1. Verifique se você está autenticado como cliente
2. Verifique se o backend está rodando na porta 5000
3. Verifique se há erros no console

### Problema: Erro 403 - Acesso Negado
1. Verifique se o usuário tem role "customer"
2. Faça logout e login novamente
3. Verifique se o token de autenticação está válido

### Problema: Erro 500 - Erro Interno
1. Verifique os logs do backend
2. Verifique se o banco de dados está configurado
3. Verifique se as tabelas foram criadas

### Problema: Dados incorretos no Dashboard
1. Verifique se o perfil do cliente foi criado
2. Verifique se há transações no banco de dados
3. Verifique se os cálculos estão corretos

## 📋 Checklist de Verificação

- [ ] Backend está rodando (`python run.py`)
- [ ] Frontend está rodando (`npm run dev`)
- [ ] Usuário está autenticado como cliente
- [ ] Endpoint `/api/auth/me` retorna dados corretos
- [ ] Endpoint `/api/customers/stats` retorna dados
- [ ] Endpoint `/api/customers/bonus-info` retorna dados
- [ ] Não há erros no console do navegador
- [ ] Dashboard exibe os dados corretamente

## 🔧 Como Testar o Fluxo Completo

1. **Criar Conta de Cliente**
   - Acesse `http://localhost:5173/register`
   - Preencha os dados e crie a conta

2. **Fazer Login**
   - Acesse `http://localhost:5173/login`
   - Faça login com a conta criada

3. **Acessar o Dashboard**
   - Você será redirecionado automaticamente
   - Verifique se os dados são exibidos

4. **Usar a Página de Depuração**
   - Acesse `http://localhost:5173/debug`
   - Verifique as informações detalhadas

## 🆘 Se Nada Funcionar

1. **Reinicie o Backend**
   ```bash
   python run.py
   ```

2. **Reinicie o Frontend**
   ```bash
   cd fideli-frontend
   npm run dev
   ```

3. **Limpe o Cache do Navegador**
   - Pressione Ctrl+Shift+R
   - Ou limpe os dados do site nas configurações

4. **Verifique as Variáveis de Ambiente**
   - Confirme que o arquivo `.env` está configurado
   - Verifique as chaves SECRET_KEY e ENCRYPTION_SECRET

Se o problema persistir, verifique os logs do backend e o console do navegador para mensagens de erro específicas.