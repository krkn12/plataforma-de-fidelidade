# Modelos organizados por categoria

# Importações necessárias primeiro para evitar circular import
from ..models_subscription import CompanySubscription, CustomerSubscription

# Modelo base (comentado temporariamente para evitar circular import)
# from .base import BaseModel

# Modelos de usuário
from .user import User, CompanyProfile, CustomerProfile, Role

# Modelos de leilão
from .auction import Auction, Bid, PointsTransaction, FrozenPoints, PointToken, TxType, PrizeType

# Modelos de prêmios e notificações
from .prize import PrizeRedemption, Notification, NotificationType

# Modelos de assinatura
from .subscription import BonusTransaction

# Todos os modelos disponíveis
__all__ = [
    # 'BaseModel',  # Comentado temporariamente
    'User',
    'CompanyProfile',
    'CustomerProfile',
    'Role',
    'Auction',
    'Bid',
    'PointsTransaction',
    'FrozenPoints',
    'PointToken',
    'TxType',
    'PrizeType',
    'PrizeRedemption',
    'Notification',
    'NotificationType',
    'BonusTransaction',
    'CompanySubscription',
    'CustomerSubscription',
]