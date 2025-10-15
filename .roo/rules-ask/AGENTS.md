# AGENTS.md - Modo Ask - Plataforma de Fidelidade

## Conceitos e Explicações

### Arquitetura do Sistema

**Transição Monolito → Separado:**
- Projeto original: Flask monolito com templates HTML
- Nova arquitetura: Flask API + Next.js frontend
- [`api/`](app/api/) contém endpoints RESTful para frontend separado
- Blueprints tradicionais mantidos para compatibilidade

**Sistema de Pontos:**
- [`COMPANY_POINT_COST = 0.05`](app/services.py:8) - R$ por ponto para empresas
- [`CUSTOMER_POINT_COST = 0.07`](app/services.py:9) - R$ por ponto para clientes
- [`CUSTOMER_MIN_PURCHASE_BRL = 70.0`](app/services.py:10) - Mínimo de compra

### Sistema de Leilões

**Mecanismo de Lances:**
- [`FrozenPoints`](app/models.py:156) - pontos congelados durante lances
- [`get_frozen_points_total()`](app/services.py:78) - calcula pontos congelados
- [`release_frozen_points()`](app/services.py:89) - libera pontos dos perdedores
- [`finalize_auction()`](app/services.py:103) - processa apenas o vencedor

**Dinâmica de Preços:**
- [`Auction.current_min_bid`](app/models.py:109) - calcula lance mínimo dinamicamente
- [`Auction.highest_bid`](app/models.py:118) - retorna maior lance atual
- [`place_bid()`](app/services.py:36) - usa sistema de pontos congelados

### Modelo de Assinatura

**Híbrido vs Implementado:**
- [`CompanyProfile.can_create_auctions`](app/models.py:53) sempre retorna True
- Sistema de assinatura existe mas não é aplicado
- Planos criados automaticamente em [`create_app()`](app/__init__.py:54)

### Segurança e Criptografia

**DataEncryptor:**
- [`DataEncryptor`](app/security.py:7) usa PBKDF2 com 100.000 iterações
- Requer [`ENCRYPTION_SECRET`](app/security.py:9) e [`ENCRYPTION_SALT`](app/security.py:10)
- [`migrate_encryption.py`](scripts/migrate_encryption.py) para migrar dados

**Validação de Documentos:**
- [`validate_cnpj()`](app/security.py:78) e [`validate_cpf()`](app/security.py:111) implementam algoritmos oficiais
- Remove caracteres não numéricos automaticamente

### Tipos de Prêmio

**PrizeType:**
- [`PrizeType.physical`](app/models.py:16) - requer endereço para resgate
- [`PrizeType.digital`](app/models.py:17) - requer apenas email
- [`PrizeRedemption`](app/models.py:137) gerencia resgates com status

### Sistema de Tokens

**Geração e Resgate:**
- [`PointToken`](app/models.py:169) gera tokens de 12 caracteres alfanuméricos
- [`generate_point_tokens()`](app/services.py:173) cria tokens com expiração de 1 ano
- [`redeem_point_token()`](app/services.py:208) resgata tokens para clientes

## Comandos e Scripts

**Desenvolvimento:**
- `python scripts/create_tables.py` - Recria tabelas (não usa Flask-Migrate)
- `python scripts/check_database.py` - Verifica estrutura do banco
- `python scripts/fix_database.py` - Corrige problemas estruturais

**Debug:**
- `python scripts/check_leiloes.py` - Verifica leilões ativos e expirados
- `python scripts/migrate_encryption.py` - Migra dados criptografados
- `python scripts/validate_dashboard_final.py` - Valida dashboard

**Testes:**
- `python tests/test_cnpj.py` - Testa validação de CNPJ/CPF
- `python tests/test_validation_logic.py` - Testa lógica de validação

## Convenções Específicas

**Admin Convenience:**
- Admin criado automaticamente se não existir
- Email: [`ADMIN_EMAIL`](app/__init__.py:32) ou "admin@local"
- Senha: [`ADMIN_PASSWORD`](app/__init__.py:33) ou "admin123"

**Configuração Fallback:**
- [`load_config()`](app/config_loader.py:4) usa fallback se [`config.config`](config/config.py) falhar
- Configuração mínima: [`SECRET_KEY`](app/config_loader.py:11) e [`SQLALCHEMY_DATABASE_URI`](app/config_loader.py:12)

## Agendamento

**Agendador Desativado:**
- [`tasks.py`](app/tasks.py) importado mas comentado em [`create_app()`](app/__init__.py:137)
- [`check_and_finalize_expired_auctions()`](app/services.py:160) roda manualmente
- Leilões expirados não são finalizados automaticamente