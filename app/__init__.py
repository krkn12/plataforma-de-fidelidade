from flask import Flask, current_app, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf import CSRFProtect
from flask_cors import CORS
from .config_loader import load_config
from .security_enhancements import security_enhancements
from datetime import timedelta
import os
import logging

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "/login"  # Redirecionar para página de login
login_manager.session_protection = "strong"  # Proteção forte de sessão
migrate = Migrate()
csrf = CSRFProtect()
cors = CORS()


def validate_environment():
    """Valida variáveis de ambiente críticas"""
    errors = []

    # Verificar chaves críticas
    critical_vars = [
        'SECRET_KEY',
        'ENCRYPTION_SECRET',
        'ENCRYPTION_SALT'
    ]

    for var in critical_vars:
        if not os.environ.get(var):
            errors.append(f">>> Variável obrigatória {var} não configurada")

    # Verificar comprimento das chaves de criptografia
    encryption_secret = os.environ.get('ENCRYPTION_SECRET', '')
    if encryption_secret and len(encryption_secret) < 32:
        errors.append(">>> ENCRYPTION_SECRET deve ter pelo menos 32 caracteres")

    encryption_salt = os.environ.get('ENCRYPTION_SALT', '')
    if encryption_salt and len(encryption_salt) < 16:
        errors.append(">>> ENCRYPTION_SALT deve ter pelo menos 16 caracteres")

    # Avisos para variáveis opcionais importantes
    optional_vars = [
        'MP_WEBHOOK_SECRET',
        'ADMIN_EMAIL',
        'ADMIN_PASSWORD'
    ]

    for var in optional_vars:
        if not os.environ.get(var):
            print(f">>> Variável opcional {var} não configurada")

    return errors


def create_app():
    app = Flask(__name__)

    # Validar ambiente ANTES de carregar configuração
    env_errors = validate_environment()
    if env_errors:
        print(">>> ERROS DE CONFIGURAÇÃO:")
        for error in env_errors:
            print(f"   {error}")
        print(">>> Configure as variáveis de ambiente em .env")
        print(">>> Consulte .env.example para ver todas as opções")

    load_config(app)

    # Inicializar extensões básicas
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:5174", "http://localhost:5173", "https://0fa24cb036ae.ngrok-free.app", "https://2f117e231f7c.ngrok-free.app"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        },
        r"/login": {
            "origins": ["http://localhost:5174", "http://localhost:5173", "https://0fa24cb036ae.ngrok-free.app", "https://2f117e231f7c.ngrok-free.app"],
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    # CSRF não é necessário para API REST
    # csrf.init_app(app)

    # Inicializar melhorias de segurança
    try:
        security_enhancements.init_app(app)
        print("Sistema de segurança ativado com sucesso")
    except Exception as e:
        print(f"Aviso: Não foi possível ativar sistema de segurança: {e}")

    # Configurar logging melhorado
    if app.config.get('FLASK_ENV') == 'production':
        logging.basicConfig(level=logging.INFO)
        # Em produção, log para arquivo
        handler = logging.FileHandler('logs/app.log')
        handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        app.logger.addHandler(handler)
    else:
        # Em desenvolvimento, log mais verboso
        logging.basicConfig(level=logging.DEBUG)
        app.logger.setLevel(logging.DEBUG)

    # Configurações de segurança adicionais
    app.config.update(
        # Configurações de sessão mais seguras
        SESSION_COOKIE_SECURE=app.config.get('FLASK_ENV') == 'production',
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),

        # Configurações de rate limiting
        RATELIMIT_PER_MINUTE=int(os.environ.get('RATE_LIMIT_PER_MINUTE', '60')),
        RATELIMIT_AUTH_PER_MINUTE=int(os.environ.get('RATE_LIMIT_AUTH_PER_MINUTE', '5')),

        # Configurações de segurança adicionais
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16MB max upload
        WTF_CSRF_TIME_LIMIT=3600,  # 1 hora para CSRF
    )

    # Tratamento global de erros - API REST responses
    @app.errorhandler(404)
    def not_found_error(error):
        app.logger.warning(f'Página não encontrada: {request.url}')
        return {'error': 'Recurso não encontrado'}, 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        app.logger.warning(f'Método não permitido: {request.method} {request.url}')
        return {'error': 'Método não permitido para este recurso'}, 405

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f'Erro interno do servidor: {error}')
        db.session.rollback()
        return {'error': 'Erro interno do servidor'}, 500

    @app.errorhandler(Exception)
    def handle_exception(e):
        app.logger.error(f'Erro não tratado: {e}', exc_info=True)
        db.session.rollback()
        return {'error': 'Erro interno do servidor'}, 500

    @app.after_request
    def add_security_headers(response):
        # Removendo política de permissões que bloqueia a câmera
        # response.headers['Permissions-Policy'] = 'camera=(self), microphone=(), geolocation=(), fullscreen=()'
        return response

    with app.app_context():
        from . import models  # noqa: F401
        from . import models_subscription  # noqa: F401
        try:
            db.create_all()
            # Seed default admin user if not exists (MVP convenience)
            from .models import User  # type: ignore
            admin_email = os.environ.get("ADMIN_EMAIL", "admin@local").lower()
            admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
            admin_user = User.query.filter_by(email=admin_email).first()
            if not admin_user:
                admin_user = User(email=admin_email, name="Admin", role="admin")
                admin_user.set_password(admin_password)
                db.session.add(admin_user)
                db.session.commit()
            else:
                # Garante que é admin e ajusta a senha se necessário
                changed = False
                if admin_user.role != "admin":
                    admin_user.role = "admin"
                    changed = True
                # atualiza senha apenas se ADMIN_PASSWORD estiver definido
                if os.environ.get("ADMIN_PASSWORD"):
                    admin_user.set_password(admin_password)
                    changed = True
                if changed:
                    db.session.commit()

            # Seed default subscription plans
            from .models_subscription import SubscriptionPlan  # type: ignore
            if not SubscriptionPlan.query.first():
                # Plano gratuito (apenas visualização)
                free_plan = SubscriptionPlan(
                    name="Gratuito",
                    description="Visualização de leilões e participação básica",
                    price_monthly=0.00,
                    max_auctions=0,
                    max_customers=0,
                    analytics_access=False,
                    priority_support=False,
                    active=True
                )

                # Plano básico
                basic_plan = SubscriptionPlan(
                    name="Básico",
                    description="Permite solicitar criação de leilões com aprovação do admin",
                    price_monthly=99.99,
                    max_auctions=5,
                    max_customers=100,
                    analytics_access=False,
                    priority_support=False,
                    active=True
                )

                # Plano premium
                premium_plan = SubscriptionPlan(
                    name="Premium",
                    description="Leilões ilimitados com analytics básico",
                    price_monthly=199.99,
                    max_auctions=0,  # ilimitado
                    max_customers=1000,
                    analytics_access=True,
                    priority_support=False,
                    active=True
                )

                # Plano enterprise
                enterprise_plan = SubscriptionPlan(
                    name="Enterprise",
                    description="Solução completa com suporte prioritário",
                    price_monthly=499.99,
                    max_auctions=0,  # ilimitado
                    max_customers=0,  # ilimitado
                    analytics_access=True,
                    priority_support=True,
                    active=True
                )

                # Planos para clientes
                basic_client_plan = SubscriptionPlan(
                    name="Básico Cliente",
                    description="Mais lances por dia, 5% desconto e 50 pontos bônus mensais",
                    price_monthly=19.99,
                    max_bids=50,
                    discounts=0.05,
                    monthly_bonus_points=50,
                    bonus_percentage=0.05,  # 5% extra em compras
                    loyalty_bonus_points=10,
                    analytics_access=False,
                    priority_support=False,
                    for_customers=True,
                    active=True
                )

                premium_client_plan = SubscriptionPlan(
                    name="Premium Cliente",
                    description="Lances ilimitados, 10% desconto, 100 pontos mensais e suporte prioritário",
                    price_monthly=49.99,
                    max_bids=0,  # ilimitado
                    discounts=0.10,
                    monthly_bonus_points=100,
                    bonus_percentage=0.10,  # 10% extra em compras
                    loyalty_bonus_points=25,
                    analytics_access=True,
                    priority_support=True,
                    for_customers=True,
                    active=True
                )

                db.session.add_all([free_plan, basic_plan, premium_plan, enterprise_plan, basic_client_plan, premium_client_plan])
                db.session.commit()
                print("Planos de assinatura criados com sucesso!")

        except Exception as e:
            print(f"AVISO: Não foi possível criar tabelas: {e}")

    # Webhook precisa ser registrado primeiro (sem prefix para receber eventos externos)
    from .webhooks import webhooks_bp
    app.register_blueprint(webhooks_bp, url_prefix="/webhooks")

    # Blueprints da API REST
    from .api.auth import auth_api_bp
    from .api.auctions import auctions_api_bp
    from .api.companies import companies_api_bp
    from .api.customers import customers_api_bp
    from .api.admin import admin_api_bp
    from .api.payments import payments_api_bp
    from .api.subscription_plans import subscription_plans_api_bp
    from .api.notifications import notifications_api_bp
    from .api.images import images_api_bp
    from .api.reputation import reputation_api_bp
    # from .api.analytics import analytics_api_bp  # Desabilitado temporariamente

    app.register_blueprint(auth_api_bp, url_prefix="/api/auth")
    app.register_blueprint(auctions_api_bp, url_prefix="/api/auctions")
    app.register_blueprint(companies_api_bp, url_prefix="/api/companies")
    app.register_blueprint(customers_api_bp, url_prefix="/api/customers")
    app.register_blueprint(admin_api_bp, url_prefix="/api/admin")
    app.register_blueprint(payments_api_bp, url_prefix="/api/payments")
    app.register_blueprint(subscription_plans_api_bp, url_prefix="/api/subscription-plans")
    app.register_blueprint(notifications_api_bp, url_prefix="/api/notifications")
    app.register_blueprint(images_api_bp, url_prefix="/api/images")
    app.register_blueprint(reputation_api_bp, url_prefix="/api/reputation")
    # app.register_blueprint(analytics_api_bp, url_prefix="/api/analytics")  # Desabilitado temporariamente
    
    # Registrar rota de login fora do prefixo para o Flask-Login
    app.register_blueprint(auth_api_bp, name='auth_login')

    # Ativar agendador de tarefas
    from .tasks import start_scheduler
    try:
        start_scheduler()
        print(">>> Agendador de tarefas ativado com sucesso")
    except Exception as e:
        print(f">>> Erro: Não foi possível iniciar o agendador: {e}")
        print("   Leilões expirados NÃO serão finalizados automaticamente!")

    # Inicializar serviços avançados
    try:
        from .services_notifications import init_socketio, NotificationEvents
        from .image_service import init_image_service

        global socketio
        socketio = init_socketio(app)

        # Adicionar eventos de notificação aos modelos existentes
        app.notification_events = NotificationEvents()

        # Inicializar serviço de imagens
        app.image_service = init_image_service(app)

        print(">>> Sistema de notificações em tempo real ativado")
        print(">>> Serviço de imagens ativado")
    except Exception as e:
        print(f">>> Aviso: Não foi possível iniciar alguns serviços avançados: {e}")

    return app
