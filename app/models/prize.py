from datetime import datetime, timedelta
from enum import Enum

# Importação adiada para evitar circular import
def _get_db():
    from .. import db
    return db

db = _get_db()

class NotificationType(str, Enum):
    auction = "auction"
    prize = "prize"
    system = "system"
    company = "company"
    payment = "payment"

class PrizeRedemption(db.Model):
    __tablename__ = 'prize_redemption'

    id = db.Column(db.Integer, primary_key=True)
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

class Notification(db.Model):
    __tablename__ = 'notification'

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