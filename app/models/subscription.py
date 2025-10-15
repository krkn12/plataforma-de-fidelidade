from datetime import datetime
# Importação adiada para evitar circular import
def _get_db():
    from .. import db
    return db

db = _get_db()

class BonusTransaction(db.Model):
    """Transações de pontos bônus para clientes com assinatura ativa"""
    __tablename__ = 'bonus_transaction'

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

# Nota: CompanySubscription e CustomerSubscription estão definidos em models_subscription.py
# e serão movidos para cá posteriormente se necessário