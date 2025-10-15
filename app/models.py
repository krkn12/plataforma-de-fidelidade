from datetime import datetime, timedelta
from enum import Enum
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from . import db, login_manager
from .models_subscription import CompanySubscription


class Role(str, Enum):
    admin = "admin"
    company = "company"
    customer = "customer"


class PrizeType(str, Enum):
    physical = "physical"  # Prêmio físico - precisa de endereço
    digital = "digital"    # Prêmio digital - precisa apenas de email


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default=Role.customer.value, nullable=False)
    name = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company_profile = db.relationship("CompanyProfile", backref="user", uselist=False)
    customer_profile = db.relationship("CustomerProfile", backref="user", uselist=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class CompanyProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    points_balance = db.Column(db.Integer, default=0)
    cnpj = db.Column(db.String(20), unique=True)
    approved = db.Column(db.Boolean, default=False)

    # Relacionamento com assinatura (um-para-um)
    subscription = db.relationship("CompanySubscription", back_populates="company", uselist=False)

    @property
    def can_create_auctions(self):
        """Verifica se a empresa pode criar leilões baseado na assinatura"""
        if not self.approved:
            return False

        # Empresa PRECISA ter assinatura ativa para criar leilões
        if not self.subscription or not self.subscription.is_active:
            return False

        # Se o plano tem limite de leilões (max_auctions > 0)
        if self.subscription.plan.max_auctions > 0:
            # Conta leilões ativos da empresa
            active_auctions = len([
                auction for auction in self.auctions
                if auction.status == 'active'
            ])

            # Verifica se não excedeu o limite
            return active_auctions < self.subscription.plan.max_auctions

        # Plano ilimitado (max_auctions = 0)
        return True

    @property
    def max_auctions_allowed(self):
        """Retorna o número máximo de leilões permitidos"""
        if not self.subscription or not self.subscription.is_active:
            return 0
        return self.subscription.plan.max_auctions

    @property
    def subscription_status(self):
        """Retorna status da assinatura da empresa"""
        if not self.subscription:
            return "no_subscription"

        if not self.subscription.is_active:
            return "expired"

        return "active"

    @property
    def auctions_used(self):
        """Retorna quantos leilões a empresa já usou"""
        if not self.subscription or not self.subscription.is_active:
            return 0

        return len([
            auction for auction in self.auctions
            if auction.status == 'active'
        ])

    @property
    def auctions_remaining(self):
        """Retorna quantos leilões ainda podem ser criados"""
        if not self.subscription or not self.subscription.is_active:
            return 0

        if self.subscription.plan.max_auctions == 0:  # ilimitado
            return float('inf')

        return max(0, self.subscription.plan.max_auctions - self.auctions_used)


class CustomerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    points_balance = db.Column(db.Integer, default=0)
    unique_id = db.Column(db.String(64), unique=True, nullable=False)
    cpf = db.Column(db.String(255), unique=True)  # CPF criptografado - aumentado para 255
    phone = db.Column(db.String(20))  # Telefone do cliente
    created_at = db.Column(db.DateTime, default=datetime.utcnow)  # Data de cadastro

    # Relacionamento com assinatura (um-para-um)
    subscription = db.relationship("CustomerSubscription", back_populates="customer", uselist=False)

    @property
    def can_place_bids(self):
        """Verifica se o cliente pode dar lances (baseado em assinatura)"""
        if not self.subscription or not self.subscription.is_active:
            return True  # Sem plano, lances básicos permitidos
        # Para planos de clientes, implementar lógica baseada no tipo (por enquanto sempre permite)
        return True  # Todos os clientes podem dar lances

    @property
    def max_bids_per_day(self):
        """Retorna limite de lances por dia baseado no plano"""
        if not self.subscription or not self.subscription.is_active:
            return 10  # Limite básico para clientes sem plano

        # Plano Premium Cliente = lances ilimitados (0 = ilimitado)
        if self.subscription.plan.name == "Premium Cliente":
            return 0  # 0 significa ilimitado

        # Para outros planos, implementar lógica baseada no plano
        if self.subscription.plan.max_bids == 0:
            return 0  # Ilimitado

        return self.subscription.plan.max_bids  # Limite específico do plano


class TxType(str, Enum):
    purchase_customer = "purchase_customer"
    purchase_company = "purchase_company"
    bid_debit = "bid_debit"
    bid_refund = "bid_refund"
    auction_win = "auction_win"
    token_redemption = "token_redemption"
    token_generation = "token_generation"
    bonus_monthly = "bonus_monthly"
    bonus_purchase = "bonus_purchase"
    bonus_loyalty = "bonus_loyalty"
    bonus_token_redemption = "bonus_token_redemption"


class PointsTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    type = db.Column(db.String(50), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    price_per_point = db.Column(db.Float, default=0.0)  # BRL per point, if applicable
    total_value = db.Column(db.Float, default=0.0)  # BRL, if applicable
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"))
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"))
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"))  # Relacionamento com leilão


class BonusTransaction(db.Model):
    """Transações de pontos bônus para clientes com assinatura ativa"""
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    subscription_id = db.Column(db.Integer, db.ForeignKey("customer_subscription.id"), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    bonus_type = db.Column(db.String(20), nullable=False)  # monthly, purchase, loyalty
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    customer = db.relationship("CustomerProfile", backref="bonus_transactions")
    subscription = db.relationship("CustomerSubscription", backref="bonus_transactions")

    def __repr__(self):
        return f'<BonusTransaction {self.bonus_type} - {self.points} pontos>'


class Auction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_price_points = db.Column(db.Integer, default=0)  # Lance inicial (nome existente no banco)
    points_required = db.Column(db.Integer, default=0)     # Pontos necessários para participar
    ends_at = db.Column(db.DateTime, nullable=False)
    active = db.Column(db.Boolean, default=True)
    image_path = db.Column(db.String(255))  # path para imagem (removido static/)
    winner_customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"))
    finalized = db.Column(db.Boolean, default=False)
    finalized_at = db.Column(db.DateTime)
    prize_type = db.Column(db.String(20), default=PrizeType.physical.value)  # Tipo de prêmio
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"))  # Empresa criadora

    # Campos adicionais para API
    min_bid_increment = db.Column(db.Float, default=1.0)  # Incremento mínimo por lance

    # Campos para compatibilidade com API (não mapeados no banco existente)
    # Estes são definidos como propriedades para evitar problemas com queries SQL

    bids = db.relationship("Bid", backref="auction", lazy=True)
    winner = db.relationship("CustomerProfile", foreign_keys=[winner_customer_id])
    company = db.relationship("CompanyProfile", backref="auctions")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Inicializa campos API se não fornecidos
        if not self.current_bid:
            self.current_bid = float(self.start_price_points) if self.start_price_points else 0.0
        if not self.starting_bid:
            self.starting_bid = float(self.start_price_points) if self.start_price_points else 0.0
        if not self.end_time:
            self.end_time = self.ends_at
        if not self.image_url:
            self.image_url = self.image_path

        # Propriedades para compatibilidade com API
        if not hasattr(self, 'min_bid_increment'):
            self.min_bid_increment = 1.0  # Valor padrão

    @property
    def current_min_bid(self):
        """Retorna o lance mínimo atual (maior lance + incremento ou preço inicial)"""
        if not self.bids:
            return max(self.min_bid_increment, float(self.start_price_points or 0))

        highest_bid = max(self.bids, key=lambda bid: bid.amount)
        return highest_bid.amount + self.min_bid_increment

    @property
    def highest_bid(self):
        """Retorna o maior lance atual, se houver"""
        if not self.bids:
            return None
        return max(self.bids, key=lambda bid: bid.amount)


class Bid(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    amount = db.Column(db.Float, nullable=False)  # Campo usado na API
    is_winning = db.Column(db.Boolean, default=False)  # Campo usado na API
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    customer = db.relationship("CustomerProfile", backref="bids")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sincroniza campos amount e points se apenas um for fornecido
        if self.amount and not self.points:
            self.points = int(self.amount)
        elif self.points and not self.amount:
            self.amount = float(self.points)




class PrizeRedemption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.Text)  # Opcional para prêmios digitais
    city = db.Column(db.String(100))
    state = db.Column(db.String(50))
    zip_code = db.Column(db.String(20))
    phone = db.Column(db.String(20))
    status = db.Column(db.String(20), default="pending")  # pending, shipped, delivered
    notified_company_at = db.Column(db.DateTime)  # Quando a empresa foi notificada
    
    auction = db.relationship("Auction", backref="redemptions")
    customer = db.relationship("CustomerProfile", backref="prize_redemptions")


class FrozenPoints(db.Model):
    """Pontos congelados durante lances em leilões"""
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    released_at = db.Column(db.DateTime)  # Quando os pontos foram liberados
    
    customer = db.relationship("CustomerProfile", backref="frozen_points")
    auction = db.relationship("Auction", backref="frozen_points")


class PointToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(12), unique=True, nullable=False)  # Código do token (ex: ABC123DEF456)
    points = db.Column(db.Integer, nullable=False)  # Quantidade de pontos do token
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"))  # Cliente que resgatou
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    redeemed_at = db.Column(db.DateTime)  # Quando foi resgatado
    expires_at = db.Column(db.DateTime)  # Data de expiração (opcional)
    status = db.Column(db.String(20), default="active")  # active, redeemed, expired

    company = db.relationship("CompanyProfile", backref="tokens")
    customer = db.relationship("CustomerProfile", backref="redeemed_tokens")

    @property
    def customer_name(self):
        """Retorna o nome do cliente que resgatou o token"""
        if self.customer:
            return self.customer.user.name
        return None


class NotificationType(str, Enum):
    auction = "auction"
    prize = "prize"
    system = "system"
    company = "company"
    payment = "payment"


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # Tipo da notificação
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    read = db.Column(db.Boolean, default=False)
    action_url = db.Column(db.String(500))  # URL para ação quando clicar
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)  # Notificações podem expirar

    user = db.relationship("User", backref="notifications")

    @staticmethod
    def create_notification(user_id: int, notification_type: str, title: str, message: str, action_url: str = None, expires_days: int = None):
        """Cria uma nova notificação"""
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            action_url=action_url,
            expires_at=datetime.utcnow() + timedelta(days=expires_days) if expires_days else None
        )
        db.session.add(notification)
        db.session.commit()
        return notification

    @staticmethod
    def mark_as_read(notification_id: int):
        """Marca notificação como lida"""
        notification = Notification.query.get(notification_id)
        if notification:
            notification.read = True
            db.session.commit()

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """Retorna contagem de notificações não lidas"""
        return Notification.query.filter_by(user_id=user_id, read=False).count()

    @staticmethod
    def cleanup_expired_notifications():
        """Remove notificações expiradas (rodar periodicamente)"""
        now = datetime.utcnow()
        expired_count = Notification.query.filter(
            Notification.expires_at < now
        ).delete()

        if expired_count > 0:
            db.session.commit()
            print(f"🧹 {expired_count} notificações expiradas removidas")

        return expired_count
