# 🛠️ Solução para Erros 405 e 500

## 🔍 Diagnóstico do Problema

Os logs mostram os seguintes erros:
- Status 302 (redirecionamento) para `/api/customers/bonus-info` e `/api/customers/bonus-history`
- Erro 405 Method Not Allowed para `/api/auth/login?next=...`
- Erro 500 Internal Server Error

Isso indica que:
1. O Flask-Login está redirecionando usuários não autenticados
2. O redirecionamento está para `/api/auth/login` (endpoint da API)
3. O endpoint `/api/auth/login` só aceita POST, mas o Flask-Login está tentando GET

## ✅ Soluções Implementadas

### 1. Correção do LoginManager
Modifiquei o `login_manager.login_view` em `app/__init__.py`:
```python
login_manager.login_view = "/login"  # Redirecionar para página de login
```

### 2. Handler para Erro 405
Adicionei um handler específico para erro 405:
```python
@app.errorhandler(405)
def method_not_allowed(error):
    app.logger.warning(f'Método não permitido: {request.method} {request.url}')
    return {'error': 'Método não permitido para este recurso'}, 405
```

## 🚀 Como Testar a Solução

### 1. Reiniciar o Backend
```bash
python run.py
```

### 2. Limpar o Cache do Navegador
- Pressione Ctrl+Shift+R
- Ou limpe os dados do site nas configurações

### 3. Fazer Login Novamente
1. Acesse `http://localhost:5173/login`
2. Faça login com uma conta de cliente
3. Verifique se é redirecionado para o dashboard

### 4. Testar os Endpoints
- Acesse `http://localhost:5173/dashboard`
- Verifique se os dados são carregados corretamente
- Abra o console para verificar se não há erros

## 📋 Verificação dos Logs

### Logs Esperados (Sem Erros):
```
INFO:werkzeug:127.0.0.1 - - [12/Oct/2025 07:58:41] "GET /api/customers/stats HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [12/Oct/2025 07:58:41] "GET /api/customers/bonus-info HTTP/1.1" 200 -
```

### Logs com Erros (Antes das Correções):
```
INFO:werkzeug:127.0.0.1 - - [12/Oct/2025 07:58:41] "GET /api/customers/bonus-info HTTP/1.1" 302 -
INFO:werkzeug:127.0.0.1 - - [12/Oct/2025 07:58:41] "GET /api/auth/login?next=/api/customers/bonus-info HTTP/1.1" 500 -
ERROR:app:Erro não tratado: 405 Method Not Allowed
```

## 🔧 Soluções Alternativas (Se o Problema Persistir)

### 1. Verificar a Sessão
- Verifique se os cookies de sessão estão sendo enviados
- Verifique se o CORS está configurado corretamente

### 2. Testar com Ferramentas Externas
Use Postman ou curl para testar:
```bash
# Teste do endpoint me
curl -X GET http://localhost:5000/api/auth/me \
  -H "Content-Type: application/json" \
  --cookie "session=..." \
  --cookie-jar cookies.txt

# Teste do endpoint de bonus-info
curl -X GET http://localhost:5000/api/customers/bonus-info \
  -H "Content-Type: application/json" \
  --cookie "session=..." \
  --cookie cookies.txt
```

### 3. Verificar a Configuração do CORS
Confirme que o CORS está configurado para permitir credenciais:
```python
cors.init_app(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:5173"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }
})
```

## 📋 Checklist de Verificação

- [ ] Backend está rodando na porta 5000
- [ ] Frontend está rodando na porta 5173
- [ ] LoginManager está configurado para redirecionar para `/login`
- [ ] Handler para erro 405 está implementado
- [ ] CORS está configurado com `supports_credentials: True`
- [ ] Cache do navegador está limpo
- [ ] Cookies de sessão estão sendo enviados

## 🎯 Próximos Passos

1. Reinicie o backend com as correções
2. Limpe o cache do navegador
3. Faça login novamente
4. Verifique se o dashboard carrega corretamente
5. Monitore os logs para garantir que não há mais erros

## 🔍 Depuração Avançada

Se o problema persistir, adicione logs extras ao frontend:

```javascript
// Em authStore.ts
checkAuth: async () => {
  try {
    console.log('Verificando autenticação...')
    const response = await api.get('/api/auth/me')
    console.log('Resposta do auth/me:', response.data)
    set({ user: response.data.user, isLoading: false })
  } catch (error: any) {
    console.error('Erro ao verificar autenticação:', error)
    console.error('Status:', error.response?.status)
    console.error('Data:', error.response?.data)
    set({ user: null, isLoading: false })
  }
}
```

Com estas correções, o sistema deve estar funcional sem os erros 405 e 500!