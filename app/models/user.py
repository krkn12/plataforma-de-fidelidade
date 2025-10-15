from datetime import datetime
from enum import Enum
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
# Importação adiada para evitar circular import
def _get_db():
    from .. import db
    return db

def _get_login_manager():
    from .. import login_manager
    return login_manager

db = _get_db()
login_manager = _get_login_manager()

class Role(str, Enum):
    admin = "admin"
    company = "company"
    customer = "customer"

class User(UserMixin, db.Model):
    __tablename__ = 'user'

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
    __tablename__ = 'company_profile'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    points_balance = db.Column(db.Integer, default=0)
    cnpj = db.Column(db.String(20), unique=True)
    approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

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
    __tablename__ = 'customer_profile'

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