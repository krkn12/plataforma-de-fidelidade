# AGENTS.md - Modo Code - Plataforma de Fidelidade

## Informações Críticas para Desenvolvimento

### Padrões de Código Específicos

**Sistema de Pontos Congelados:**
- Use [`FrozenPoints`](app/models.py:156) para congelar pontos em lances
- [`get_frozen_points_total()`](app/services.py:78) para calcular pontos congelados
- [`release_frozen_points()`](app/services.py:89) libera pontos dos perdedores
- Pontos são deduzidos apenas do vencedor em [`finalize_auction()`](app/services.py:103)

**Modelo de Assinatura Híbrido:**
- [`CompanyProfile.can_create_auctions`](app/models.py:53) sempre retorna True
- Sistema de assinatura existe mas não é aplicado
- Planos são criados automaticamente em [`create_app()`](app/__init__.py:54)

**Configuração de Preços:**
- [`COMPANY_POINT_COST = 0.05`](app/services.py:8) - R$ por ponto para empresas
- [`CUSTOMER_POINT_COST = 0.07`](app/services.py:9) - R$ por ponto para clientes
- [`CUSTOMER_MIN_PURCHASE_BRL = 70.0`](app/services.py:10) - Mínimo de compra

### Dependências de Criptografia

**DataEncryptor:**
- Usa PBKDF2 com 100.000 iterações
- Requer [`ENCRYPTION_SECRET`](app/security.py:9) e [`ENCRYPTION_SALT`](app/security.py:10)
- Use [`migrate_encryption.py`](scripts/migrate_encryption.py) para migrar dados

**Validação de Documentos:**
- [`validate_cnpj()`](app/security.py:78) e [`validate_cpf()`](app/security.py:111) implementam algoritmos oficiais
- Remove caracteres não numéricos automaticamente

### Convenções de Configuração

**Admin Convenience:**
- Admin criado automaticamente se não existir
- Email: [`ADMIN_EMAIL`](app/__init__.py:32) ou "admin@local"
- Senha: [`ADMIN_PASSWORD`](app/__init__.py:33) ou "admin123"

**Configuração Fallback:**
- [`load_config()`](app/config_loader.py:4) usa fallback se [`config.config`](config/config.py) falhar
- Configuração mínima: [`SECRET_KEY`](app/config_loader.py:11) e [`SQLALCHEMY_DATABASE_URI`](app/config_loader.py:12)

### Sistema de Leilões

**Lances:**
- [`Auction.current_min_bid`](app/models.py:109) calcula lance mínimo dinamicamente
- [`Auction.highest_bid`](app/models.py:118) retorna maior lance atual
- [`place_bid()`](app/services.py:36) usa pontos congelados

**Finalização:**
- [`finalize_auction()`](app/services.py:103) processa apenas o vencedor
- [`check_and_finalize_expired_auctions()`](app/services.py:160) roda manualmente

### Sistema de Tokens

**Geração:**
- [`PointToken`](app/models.py:169) gera tokens de 12 caracteres alfanuméricos
- [`generate_point_tokens()`](app/services.py:173) cria tokens com expiração de 1 ano

**Resgate:**
- [`redeem_point_token()`](app/services.py:208) resgata tokens para clientes

### Tipos de Prêmio

- [`PrizeType.physical`](app/models.py:16) - requer endereço para resgate
- [`PrizeType.digital`](app/models.py:17) - requer apenas email
- [`PrizeRedemption`](app/models.py:137) gerencia resgates com status

### Scripts de Desenvolvimento

**Banco de Dados:**
- `python scripts/create_tables.py` - Recria tabelas (não usa Flask-Migrate)
- `python scripts/check_database.py` - Verifica estrutura
- `python scripts/fix_database.py` - Corrige problemas

**Validação:**
- `python scripts/check_leiloes.py` - Verifica leilões
- `python scripts/migrate_encryption.py` - Migra dados criptografados
- `python scripts/validate_dashboard_final.py` - Valida dashboard

### Arquitetura de Transição

**API RESTful:**
- [`api/`](app/api/) contém endpoints para frontend separado
- Blueprints tradicionais mantidos para compatibilidade
- Projeto em transição de monolito para arquitetura separada