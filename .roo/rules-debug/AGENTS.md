# AGENTS.md - Modo Debug - Plataforma de Fidelidade

## Scripts de Debug Específicos

**Verificação de Banco:**
- `python scripts/check_database.py` - Verifica estrutura e dados do banco
- `python scripts/fix_database.py` - Corrige problemas estruturais
- `python scripts/create_tables.py` - Recria tabelas (não usa Flask-Migrate)

**Debug de Leilões:**
- `python scripts/check_leiloes.py` - Verifica leilões ativos e expirados
- `python scripts/debug_leilao.py` - Debug específico de leilões
- `python scripts/check_admin_issue.py` - Problemas específicos de admin

**Validação de Dashboard:**
- `python scripts/validate_dashboard_final.py` - Valida dashboard completo
- `python scripts/check_dashboard_variables.py` - Verifica variáveis do dashboard
- `python scripts/check_template_structure.py` - Verifica estrutura de templates

## Problemas Conhecidos

**Agendador Desativado:**
- [`tasks.py`](app/tasks.py) importado mas comentado em [`create_app()`](app/__init__.py:137)
- [`check_and_finalize_expired_auctions()`](app/services.py:160) roda manualmente
- Leilões expirados não são finalizados automaticamente

**Sistema de Assinatura Híbrido:**
- [`CompanyProfile.can_create_auctions`](app/models.py:53) sempre retorna True
- Verificação de assinatura existe mas não é aplicada
- Planos criados automaticamente mas não verificados

**Criptografia:**
- [`DataEncryptor`](app/security.py:7) requer [`ENCRYPTION_SECRET`](app/security.py:9) e [`ENCRYPTION_SALT`](app/security.py:10)
- [`migrate_encryption.py`](scripts/migrate_encryption.py) para migrar dados não criptografados

## Pontos de Falha Comuns

**Sistema de Pontos Congelados:**
- [`get_frozen_points_total()`](app/services.py:78) pode retornar valores incorretos
- [`release_frozen_points()`](app/services.py:89) pode não liberar todos os pontos
- [`finalize_auction()`](app/services.py:103) processa apenas o vencedor

**Configuração:**
- [`load_config()`](app/config_loader.py:4) usa fallback se [`config.config`](config/config.py) falhar
- Admin criado automaticamente com senha padrão se não existir

**Validação de Documentos:**
- [`validate_cnpj()`](app/security.py:78) e [`validate_cpf()`](app/security.py:111) implementam algoritmos oficiais
- Remove caracteres não numéricos automaticamente

## Comandos de Teste

**Validação de CNPJ/CPF:**
- `python tests/test_cnpj.py` - Testa validação de CNPJ/CPF
- `python tests/test_validation_logic.py` - Testa lógica de validação
- `python tests/test_form_validation.py` - Testa validação de formulários

**Testes de Integração:**
- `python tests/test_app.py` - Testa aplicação principal
- `python tests/test_simple.py` - Testes simples

## Debug de Performance

**Leilões:**
- [`Auction.current_min_bid`](app/models.py:109) calcula dinamicamente
- [`Auction.highest_bid`](app/models.py:118) retorna maior lance
- Queries podem ser lentas com muitos lances

**Banco de Dados:**
- SQLite pode ter problemas de concorrência
- Migrações manuais via scripts
- Sem connection pooling nativo

## Logs e Monitoramento

**Logs de Sistema:**
- Agendador desativado - sem logs automáticos
- [`check_and_finalize_expired_auctions()`](app/services.py:160) roda manualmente
- Sem sistema de logging estruturado

**Debug de Transações:**
- [`PointsTransaction`](app/models.py:77) registra todas as transações
- [`FrozenPoints`](app/models.py:156) rastreia pontos congelados
- [`PointToken`](app/models.py:169) gerencia tokens de pontos