from datetime import datetime
from enum import Enum
# Importação adiada para evitar circular import
def _get_db():
    from .. import db
    return db

db = _get_db()

class PrizeType(str, Enum):
    physical = "physical"  # Prêmio físico - precisa de endereço
    digital = "digital"    # Prêmio digital - precisa apenas de email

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

class Auction(db.Model):
    __tablename__ = 'auction'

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

    @property
    def current_min_bid(self):
        """Retorna o lance mínimo atual (maior lance + incremento ou preço inicial)"""
        if not self.bids:
            return max(self.min_bid_increment, self.starting_bid or 0)

        highest_bid = max(self.bids, key=lambda bid: bid.amount)
        return highest_bid.amount + self.min_bid_increment

    @property
    def highest_bid(self):
        """Retorna o maior lance atual, se houver"""
        if not self.bids:
            return None
        return max(self.bids, key=lambda bid: bid.amount)

    @property
    def status(self):
        """Retorna status do leilão"""
        if self.finalized:
            return 'finished'
        if datetime.utcnow() > self.ends_at:
            return 'finished'
        return 'active'

class Bid(db.Model):
    __tablename__ = 'bid'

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

class PointsTransaction(db.Model):
    __tablename__ = 'points_transaction'

    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(50), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    price_per_point = db.Column(db.Float, default=0.0)  # BRL per point, if applicable
    total_value = db.Column(db.Float, default=0.0)  # BRL, if applicable
    company_id = db.Column(db.Integer, db.ForeignKey("company_profile.id"))
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"))
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"))  # Relacionamento com leilão

class FrozenPoints(db.Model):
    __tablename__ = 'frozen_points'

    id = db.Column(db.Integer, primary_key=True)
    """Pontos congelados durante lances em leilões"""
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_profile.id"), nullable=False)
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    released_at = db.Column(db.DateTime)  # Quando os pontos foram liberados

    customer = db.relationship("CustomerProfile", backref="frozen_points")
    auction = db.relationship("Auction", backref="frozen_points")

class PointToken(db.Model):
    __tablename__ = 'point_token'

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