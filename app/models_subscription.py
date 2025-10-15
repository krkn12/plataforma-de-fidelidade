from datetime import datetime
from . import db


class SubscriptionPlan(db.Model):
    """Planos de assinatura para empresas e clientes"""
    __tablename__ = 'subscription_plan'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)                    # "Premium", "Enterprise"
    description = db.Column(db.Text)                                   # Descrição do plano
    price_monthly = db.Column(db.Float, nullable=False)                # 199.99
    max_auctions = db.Column(db.Integer, default=0)                    # 0 = ilimitado (para empresas)
    max_customers = db.Column(db.Integer, default=0)                   # 0 = ilimitado (para empresas)
    max_bids = db.Column(db.Integer, default=0)                        # 0 = ilimitado (para clientes)
    discounts = db.Column(db.Float, default=0.0)                       # Desconto em % para pontos (clientes)
    monthly_bonus_points = db.Column(db.Integer, default=0)            # Pontos bônus mensais fixos
    bonus_percentage = db.Column(db.Float, default=0.0)                # % extra em compras (ex: 0.10 = 10%)
    loyalty_bonus_points = db.Column(db.Integer, default=0)            # Bônus por tempo de fidelidade
    bonus_active = db.Column(db.Boolean, default=True)                 # Se o bônus está ativo
    analytics_access = db.Column(db.Boolean, default=False)
    priority_support = db.Column(db.Boolean, default=False)
    mp_preference_id = db.Column(db.String(255))                       # ID da preferência no Mercado Pago
    active = db.Column(db.Boolean, default=True)
    for_customers = db.Column(db.Boolean, default=False)              # True se plano para clientes
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamentos
    subscriptions = db.relationship("CompanySubscription", back_populates="plan", lazy=True)
    customer_subscriptions = db.relationship("CustomerSubscription", back_populates="plan", lazy=True)

    def __repr__(self):
        return f'<SubscriptionPlan {self.name} - R$ {self.price_monthly}>'


class CompanySubscription(db.Model):
    """Assinatura de uma empresa"""
    __tablename__ = 'company_subscription'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey("subscription_plan.id"), nullable=False)

    # Mercado Pago
    mp_subscription_id = db.Column(db.String(255))
    mp_customer_id = db.Column(db.String(255))

    # Status
    status = db.Column(db.String(20), default="active")     # active, canceled, past_due, expired
    current_period_start = db.Column(db.DateTime)
    current_period_end = db.Column(db.DateTime)
    cancel_at_period_end = db.Column(db.Boolean, default=False)

    # Histórico
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    canceled_at = db.Column(db.DateTime)

    # Relacionamentos
    company = db.relationship("CompanyProfile", back_populates="subscription")
    plan = db.relationship("SubscriptionPlan", back_populates="subscriptions")
    payments = db.relationship("SubscriptionPayment", backref="subscription", lazy=True)

    @property
    def is_active(self):
        """Verifica se a assinatura está ativa"""
        return self.status == "active" and (
            self.current_period_end is None or
            self.current_period_end > datetime.utcnow()
        )

    def __repr__(self):
        return f'<CompanySubscription {self.company.name} - {self.status}>'


class SubscriptionPayment(db.Model):
    """Pagamentos de assinaturas"""
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey("company_subscription.id"), nullable=False)

    # Mercado Pago payment
    mp_payment_id = db.Column(db.String(255))
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default="BRL")

    # Status
    status = db.Column(db.String(20), default="pending")   # pending, completed, failed, refunded
    payment_date = db.Column(db.DateTime)

    # Metadata
    billing_period_start = db.Column(db.DateTime)
    billing_period_end = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<SubscriptionPayment R$ {self.amount} - {self.status}>'


class AuctionRequest(db.Model):
    """Solicitações de criação de leilões por empresas"""
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"), nullable=False)

    # Dados do leilão solicitado
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_price_points = db.Column(db.Integer, default=0)
    points_required = db.Column(db.Integer, default=0)
    ends_at = db.Column(db.DateTime, nullable=False)
    image_path = db.Column(db.String(255))

    # Status do workflow
    status = db.Column(db.String(20), default="pending")    # pending, approved, rejected, created
    admin_notes = db.Column(db.Text)                        # Feedback do admin

    # Relacionamentos
    company = db.relationship("CompanyProfile", backref="auction_requests")
    admin_user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    admin = db.relationship("User", foreign_keys=[admin_user_id])

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"))  # Se aprovado e criado
    auction = db.relationship("Auction", foreign_keys=[auction_id])

    def __repr__(self):
        return f'<AuctionRequest {self.title} - {self.status}>'


class CustomerSubscription(db.Model):
    """Assinatura de um cliente"""
    __tablename__ = 'customer_subscription'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey("subscription_plan.id"), nullable=False)

    # Mercado Pago
    mp_subscription_id = db.Column(db.String(255))
    mp_customer_id = db.Column(db.String(255))

    # Status
    status = db.Column(db.String(20), default="active")     # active, canceled, past_due, expired
    current_period_start = db.Column(db.DateTime)
    current_period_end = db.Column(db.DateTime)
    cancel_at_period_end = db.Column(db.Boolean, default=False)

    # Histórico
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    canceled_at = db.Column(db.DateTime)

    # Relacionamentos
    customer = db.relationship("CustomerProfile", back_populates="subscription")
    plan = db.relationship("SubscriptionPlan", back_populates="customer_subscriptions")
    payments = db.relationship("CustomerSubscriptionPayment", backref="subscription", lazy=True)

    @property
    def is_active(self):
        """Verifica se a assinatura está ativa"""
        return self.status == "active" and (
            self.current_period_end is None or
            self.current_period_end > datetime.utcnow()
        )

    def __repr__(self):
        return f'<CustomerSubscription {self.customer.user.name if self.customer else "Unknown"} - {self.status}>'


class CustomerSubscriptionPayment(db.Model):
    """Pagamentos de assinaturas de clientes"""
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey("customer_subscription.id"), nullable=False)

    # Mercado Pago payment
    mp_payment_id = db.Column(db.String(255))
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default="BRL")

    # Status
    status = db.Column(db.String(20), default="pending")   # pending, completed, failed, refunded
    payment_date = db.Column(db.DateTime)

    # Metadata
    billing_period_start = db.Column(db.DateTime)
    billing_period_end = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<CustomerSubscriptionPayment R$ {self.amount} - {self.status}>'