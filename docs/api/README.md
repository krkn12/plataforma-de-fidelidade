# Plataforma de Fidelidade - API REST

## Overview

Este projeto foi convertido de uma aplicação web completa para uma API REST pura. Todo o frontend (templates HTML, CSS, JavaScript, imagens) foi removido, mantendo apenas o backend e os endpoints da API.

## Estrutura da API

### Base URL
```
http://localhost:5000/api
```

### Autenticação
A API usa sessões Flask-Login para autenticação. Faça login primeiro para obter uma sessão válida.

## Endpoints

### Autenticação (`/api/auth`)

#### POST `/api/auth/login`
Login de usuário.
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

#### POST `/api/auth/logout`
Logout de usuário.

#### POST `/api/auth/register/company`
Registro de nova empresa.
```json
{
  "name": "Nome da Empresa",
  "email": "empresa@example.com",
  "password": "password123",
  "cnpj": "00.000.000/0000-00"
}
```

#### POST `/api/auth/register/customer`
Registro de novo cliente.
```json
{
  "name": "Nome do Cliente",
  "email": "cliente@example.com",
  "password": "password123",
  "cpf": "000.000.000-00"
}
```

#### GET `/api/auth/me`
Obtém informações do usuário atual.

### Leilões (`/api/auctions`)

#### GET `/api/auctions/`
Lista todos os leilões ativos.

#### GET `/api/auctions/{id}`
Obtém detalhes de um leilão específico.

#### POST `/api/auctions/`
Cria um novo leilão (requer permissão).
```json
{
  "title": "Título do Leilão",
  "description": "Descrição do item",
  "points_required": 100,
  "ends_at": "2025-01-01T12:00:00"
}
```

#### POST `/api/auctions/{id}/bid`
Dá um lance em um leilão (apenas clientes).
```json
{
  "points": 150
}
```

#### POST `/api/auctions/{id}/redeem`
Resgata prêmio do leilão (apenas vencedor).
```json
{
  "email": "cliente@example.com",
  "full_name": "Nome Completo",
  "address": "Endereço completo",
  "city": "Cidade",
  "state": "Estado",
  "zip_code": "CEP",
  "phone": "Telefone"
}
```

### Empresas (`/api/companies`)

#### GET `/api/companies/profile`
Obtém perfil da empresa.

#### GET `/api/companies/customers`
Lista clientes disponíveis.

#### GET `/api/companies/transactions`
Obtém histórico de transações.

#### GET `/api/companies/tokens`
Lista tokens gerados.

#### POST `/api/companies/tokens`
Gera novos tokens.
```json
{
  "quantity": 10,
  "points_per_token": 50
}
```

#### GET `/api/companies/tokens/{id}/qr-code`
Gera QR Code de um token.

#### POST `/api/companies/qr-transfer`
Processa transferência via QR Code.
```json
{
  "qr_data": "dados_do_qr_code",
  "points": 100
}
```

### Clientes (`/api/customers`)

#### GET `/api/customers/profile`
Obtém perfil do cliente.

#### PUT `/api/customers/profile`
Atualiza perfil do cliente.
```json
{
  "name": "Novo Nome",
  "phone": "Telefone"
}
```

#### POST `/api/customers/change-password`
Altera senha do cliente.
```json
{
  "current_password": "senha_atual",
  "new_password": "nova_senha",
  "confirm_password": "confirmar_senha"
}
```

#### GET `/api/customers/transactions`
Obtém histórico de transações.

#### GET `/api/customers/tokens`
Lista tokens do cliente.

#### POST `/api/customers/redeem-token`
Resgata um token.
```json
{
  "token_code": "ABC123DEF456"
}
```

#### GET `/api/customers/qr-code`
Gera QR Code do cliente.

#### POST `/api/customers/process-token-qr`
Processa QR Code de token.
```json
{
  "qr_data": "dados_do_qr_code"
}
```

### Admin (`/api/admin`)

#### GET `/api/admin/dashboard`
Obtém estatísticas do dashboard.

#### GET `/api/admin/companies`
Lista empresas (aprovadas e pendentes).

#### POST `/api/admin/companies/{id}/approve`
Aprova uma empresa.

#### POST `/api/admin/companies/{id}/revoke`
Revoga aprovação de uma empresa.

#### GET `/api/admin/prize-redemptions`
Lista resgates de prêmios.

#### POST `/api/admin/prize-redemptions/{id}/mark-shipped`
Marca resgate como enviado.

#### POST `/api/admin/prize-redemptions/{id}/mark-delivered`
Marca resgate como entregue.

#### DELETE `/api/admin/prize-redemptions/{id}`
Remove um resgate.

#### GET `/api/admin/users`
Lista usuários do sistema.

#### GET `/api/admin/users/{id}`
Obtém detalhes de um usuário.

#### GET `/api/admin/stats`
Obtém estatísticas gerais do sistema.

### Webhooks (`/webhooks`)

#### POST `/webhooks/mercadopago`
Webhook para notificações do Mercado Pago.

#### GET/POST `/webhooks/mercadopago/test`
Endpoint de teste para webhooks.

## Respostas da API

### Formato de Resposta
Todas as respostas seguem o formato JSON:

**Sucesso (2xx):**
```json
{
  "message": "Mensagem de sucesso",
  "data": { ... }
}
```

**Erro (4xx/5xx):**
```json
{
  "error": "Mensagem de erro"
}
```

### Códigos de Status
- `200` - Sucesso
- `201` - Criado com sucesso
- `400` - Requisição inválida
- `401` - Não autenticado
- `403` - Acesso negado
- `404` - Recurso não encontrado
- `500` - Erro interno do servidor

## Configuração

### Variáveis de Ambiente
- `SECRET_KEY` - Chave secreta da aplicação
- `ENCRYPTION_SECRET` - Segredo para criptografia
- `ENCRYPTION_SALT` - Salt para criptografia
- `MP_ACCESS_TOKEN` - Token de acesso do Mercado Pago
- `MP_PUBLIC_KEY` - Chave pública do Mercado Pago
- `ADMIN_EMAIL` - Email do admin (opcional)
- `ADMIN_PASSWORD` - Senha do admin (opcional)

### Banco de Dados
A aplicação usa SQLAlchemy com SQLite por padrão. Para usar outro banco de dados, configure a variável `SQLALCHEMY_DATABASE_URI`.

## Inicialização

### Criar Tabelas
```bash
python scripts/create_tables.py
```

### Iniciar Aplicação
```bash
python run.py
```

## Observações

1. **Upload de Imagens**: O upload de imagens foi desabilitado na API. Se necessário, implemente um endpoint separado para upload de arquivos.

2. **Pagamentos**: A integração com Mercado Pago foi mantida, mas as URLs de redirecionamento foram removidas. O processamento é feito via webhooks.

3. **QR Codes**: A geração de QR Codes foi mantida para funcionalidades de transferência de pontos e resgate de tokens.

4. **Notificações**: O sistema de notificações foi mantido no banco de dados, mas a exibição foi removida (frontend only).

5. **Rate Limiting**: O sistema de rate limiting e segurança foi mantido para proteger a API.

## Migração do Frontend

Se você precisa reconstruir um frontend, use estes endpoints da API como base. A API está completa e pronta para ser consumida por qualquer frontend (React, Vue, Angular, mobile apps, etc.).