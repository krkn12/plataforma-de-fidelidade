"""
Modelos para sistema de avaliações e reputação
"""
from datetime import datetime, timedelta
from sqlalchemy import func, text
from . import db


class RatingType:
    """Tipos de avaliação disponíveis"""
    COMPANY_TO_CUSTOMER = "company_to_customer"  # Empresa avalia cliente
    CUSTOMER_TO_COMPANY = "customer_to_company"  # Cliente avalia empresa
    AUCTION_EXPERIENCE = "auction_experience"    # Experiência no leilão
    PRIZE_DELIVERY = "prize_delivery"           # Entrega do prêmio


class ReputationLevel:
    """Níveis de reputação baseados na pontuação"""
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"
    DIAMOND = "diamond"

    @staticmethod
    def get_level(score: float) -> str:
        """Determina nível baseado na pontuação"""
        if score >= 95:
            return ReputationLevel.DIAMOND
        elif score >= 85:
            return ReputationLevel.PLATINUM
        elif score >= 75:
            return ReputationLevel.GOLD
        elif score >= 60:
            return ReputationLevel.SILVER
        else:
            return ReputationLevel.BRONZE

    @staticmethod
    def get_benefits(level: str) -> dict:
        """Retorna benefícios por nível"""
        benefits = {
            ReputationLevel.BRONZE: {
                'bonus_percentage': 0,
                'priority_support': False,
                'featured_listings': False,
                'reduced_fees': 0,
                'max_auctions': 5
            },
            ReputationLevel.SILVER: {
                'bonus_percentage': 2,
                'priority_support': False,
                'featured_listings': False,
                'reduced_fees': 5,
                'max_auctions': 10
            },
            ReputationLevel.GOLD: {
                'bonus_percentage': 5,
                'priority_support': True,
                'featured_listings': True,
                'reduced_fees': 10,
                'max_auctions': 25
            },
            ReputationLevel.PLATINUM: {
                'bonus_percentage': 8,
                'priority_support': True,
                'featured_listings': True,
                'reduced_fees': 15,
                'max_auctions': 50
            },
            ReputationLevel.DIAMOND: {
                'bonus_percentage': 12,
                'priority_support': True,
                'featured_listings': True,
                'reduced_fees': 20,
                'max_auctions': float('inf')  # ilimitado
            }
        }
        return benefits.get(level, benefits[ReputationLevel.BRONZE])


class Rating(db.Model):
    """Modelo para avaliações entre usuários"""
    id = db.Column(db.Integer, primary_key=True)
    rater_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)  # Quem avaliou
    rated_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)  # Quem foi avaliado
    rating_type = db.Column(db.String(50), nullable=False)  # Tipo de avaliação
    score = db.Column(db.Integer, nullable=False)  # 1-5 estrelas
    comment = db.Column(db.Text)  # Comentário opcional
    auction_id = db.Column(db.Integer, db.ForeignKey("auction.id"))  # Leilão relacionado (opcional)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relacionamentos
    rater = db.relationship("User", foreign_keys=[rater_id], backref="given_ratings")
    rated = db.relationship("User", foreign_keys=[rated_id], backref="received_ratings")
    auction = db.relationship("Auction", backref="ratings")

    def __init__(self, rater_id: int, rated_id: int, rating_type: str, score: int, comment: str = None, auction_id: int = None):
        self.rater_id = rater_id
        self.rated_id = rated_id
        self.rating_type = rating_type

        if not (1 <= score <= 5):
            raise ValueError("Score deve estar entre 1 e 5")
        self.score = score

        self.comment = comment
        self.auction_id = auction_id

    @staticmethod
    def can_rate(rater_id: int, rated_id: int, rating_type: str, auction_id: int = None) -> bool:
        """Verifica se usuário pode fazer avaliação"""
        # Não pode avaliar a si mesmo
        if rater_id == rated_id:
            return False

        # Verificar se já avaliou neste contexto
        existing_rating = Rating.query.filter_by(
            rater_id=rater_id,
            rated_id=rated_id,
            rating_type=rating_type,
            auction_id=auction_id
        ).first()

        return existing_rating is None

    @staticmethod
    def get_user_rating(user_id: int, as_rater: bool = False) -> dict:
        """Calcula reputação de um usuário"""
        if as_rater:
            # Como avaliador - baseado nas avaliações que deu
            ratings = Rating.query.filter_by(rater_id=user_id).all()
        else:
            # Como avaliado - baseado nas avaliações que recebeu
            ratings = Rating.query.filter_by(rated_id=user_id).all()

        if not ratings:
            return {
                'total_ratings': 0,
                'average_score': 0.0,
                'level': ReputationLevel.BRONZE,
                'benefits': ReputationLevel.get_benefits(ReputationLevel.BRONZE)
            }

        total_ratings = len(ratings)
        average_score = sum(r.score for r in ratings) / total_ratings

        # Peso por tipo de avaliação
        weighted_score = average_score

        # Bônus por volume de avaliações (mínimo 5 avaliações)
        if total_ratings >= 5:
            volume_bonus = min(total_ratings / 100, 5)  # Máx 5 pontos
            weighted_score += volume_bonus

        # Cap em 100
        weighted_score = min(weighted_score, 100)

        level = ReputationLevel.get_level(weighted_score)

        return {
            'total_ratings': total_ratings,
            'average_score': round(average_score, 2),
            'weighted_score': round(weighted_score, 2),
            'level': level,
            'benefits': ReputationLevel.get_benefits(level),
            'breakdown': {
                'excellent': len([r for r in ratings if r.score >= 5]),
                'good': len([r for r in ratings if r.score == 4]),
                'average': len([r for r in ratings if r.score == 3]),
                'poor': len([r for r in ratings if r.score <= 2])
            }
        }

    def to_dict(self) -> dict:
        """Converte avaliação para dicionário"""
        return {
            'id': self.id,
            'rater_id': self.rater_id,
            'rated_id': self.rated_id,
            'rating_type': self.rating_type,
            'score': self.score,
            'comment': self.comment,
            'auction_id': self.auction_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'rater_name': self.rater.name if self.rater else None,
            'rated_name': self.rated.name if self.rated else None
        }


class UserReputation(db.Model):
    """Modelo para armazenar reputação calculada dos usuários"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    total_ratings = db.Column(db.Integer, default=0)
    average_score = db.Column(db.Float, default=0.0)
    weighted_score = db.Column(db.Float, default=0.0)
    reputation_level = db.Column(db.String(20), default=ReputationLevel.BRONZE)
    last_calculated = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamento
    user = db.relationship("User", backref="reputation")

    @classmethod
    def update_reputation(cls, user_id: int) -> 'UserReputation':
        """Atualiza reputação de um usuário"""
        # Calcular nova reputação
        rating_data = Rating.get_user_rating(user_id)

        # Buscar ou criar registro
        reputation = cls.query.filter_by(user_id=user_id).first()
        if not reputation:
            reputation = cls(user_id=user_id)

        # Atualizar dados
        reputation.total_ratings = rating_data['total_ratings']
        reputation.average_score = rating_data['average_score']
        reputation.weighted_score = rating_data['weighted_score']
        reputation.reputation_level = rating_data['level']
        reputation.last_calculated = datetime.utcnow()

        return reputation

    @classmethod
    def get_or_create(cls, user_id: int) -> 'UserReputation':
        """Obtém ou cria reputação para usuário"""
        reputation = cls.query.filter_by(user_id=user_id).first()
        if not reputation:
            reputation = cls(user_id=user_id)
            db.session.add(reputation)
            db.session.commit()
        return reputation

    def get_benefits(self) -> dict:
        """Retorna benefícios baseados no nível atual"""
        return ReputationLevel.get_benefits(self.reputation_level)

    def to_dict(self) -> dict:
        """Converte reputação para dicionário"""
        return {
            'user_id': self.user_id,
            'total_ratings': self.total_ratings,
            'average_score': round(self.average_score, 2),
            'weighted_score': round(self.weighted_score, 2),
            'reputation_level': self.reputation_level,
            'last_calculated': self.last_calculated.isoformat(),
            'benefits': self.get_benefits()
        }


class ReputationEvent(db.Model):
    """Eventos que afetam a reputação"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    event_type = db.Column(db.String(50), nullable=False)  # Tipo do evento
    points = db.Column(db.Integer, default=0)  # Pontos ganhos/perdidos
    description = db.Column(db.String(200))  # Descrição do evento
    reference_id = db.Column(db.Integer)  # ID de referência (auction, etc.)
    reference_type = db.Column(db.String(50))  # Tipo de referência
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamento
    user = db.relationship("User", backref="reputation_events")

    def __init__(self, user_id: int, event_type: str, points: int, description: str,
                 reference_id: int = None, reference_type: str = None):
        self.user_id = user_id
        self.event_type = event_type
        self.points = points
        self.description = description
        self.reference_id = reference_id
        self.reference_type = reference_type

    @staticmethod
    def create_event(user_id: int, event_type: str, points: int, description: str,
                    reference_id: int = None, reference_type: str = None):
        """Cria evento de reputação"""
        event = ReputationEvent(
            user_id=user_id,
            event_type=event_type,
            points=points,
            description=description,
            reference_id=reference_id,
            reference_type=reference_type
        )

        db.session.add(event)
        db.session.commit()

        return event

    def to_dict(self) -> dict:
        """Converte evento para dicionário"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'event_type': self.event_type,
            'points': self.points,
            'description': self.description,
            'reference_id': self.reference_id,
            'reference_type': self.reference_type,
            'created_at': self.created_at.isoformat()
        }


class ReputationService:
    """Serviço para gerenciar reputação"""

    @staticmethod
    def calculate_company_reputation(company_id: int) -> dict:
        """Calcula reputação de empresa baseada em vários fatores"""
        from .models import User, Auction, PointsTransaction, TxType

        # Buscar empresa
        company = User.query.filter_by(id=company_id, role='company').first()
        if not company:
            return None

        score = 100  # Pontuação base

        # Fator 1: Leilões finalizados com sucesso
        successful_auctions = Auction.query.filter_by(
            company_id=company.company_profile.id,
            finalized=True
        ).count()

        # Fator 2: Taxa de sucesso (leilões com vencedor)
        total_auctions = Auction.query.filter_by(company_id=company.company_profile.id).count()
        if total_auctions > 0:
            success_rate = successful_auctions / total_auctions
            score += success_rate * 20  # Até +20 pontos

        # Fator 3: Tempo ativo na plataforma
        days_active = (datetime.utcnow() - company.company_profile.user.created_at).days
        if days_active > 0:
            activity_bonus = min(days_active / 30, 10)  # Máx +10 pontos por mês
            score += activity_bonus

        # Fator 4: Volume de pontos movimentados
        points_volume = PointsTransaction.query.filter_by(
            company_id=company.company_profile.id
        ).with_entities(func.sum(PointsTransaction.points)).scalar() or 0

        if points_volume > 0:
            volume_bonus = min(points_volume / 10000, 15)  # Máx +15 pontos
            score += volume_bonus

        # Aplicar penalidades
        # Fator 5: Reclamações recentes (últimos 30 dias)
        recent_complaints = Rating.query.filter(
            Rating.rated_id == company_id,
            Rating.rating_type == RatingType.CUSTOMER_TO_COMPANY,
            Rating.score <= 2,
            Rating.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()

        penalty = recent_complaints * 5  # -5 pontos por reclamação
        score = max(0, score - penalty)  # Não pode ser negativo

        return {
            'company_id': company_id,
            'score': round(min(score, 100), 2),  # Cap em 100
            'level': ReputationLevel.get_level(min(score, 100)),
            'factors': {
                'successful_auctions': successful_auctions,
                'total_auctions': total_auctions,
                'success_rate': round(successful_auctions / total_auctions * 100, 2) if total_auctions > 0 else 0,
                'days_active': days_active,
                'points_volume': points_volume,
                'recent_complaints': recent_complaints
            }
        }

    @staticmethod
    def calculate_customer_reputation(customer_id: int) -> dict:
        """Calcula reputação de cliente"""
        from .models import User, Bid, PointsTransaction, TxType

        # Buscar cliente
        customer = User.query.filter_by(id=customer_id, role='customer').first()
        if not customer:
            return None

        score = 100  # Pontuação base

        # Fator 1: Participação em leilões
        total_bids = Bid.query.filter_by(customer_id=customer.customer_profile.id).count()
        if total_bids > 0:
            participation_bonus = min(total_bids / 10, 10)  # Máx +10 pontos
            score += participation_bonus

        # Fator 2: Taxa de vitórias
        winning_bids = Bid.query.filter_by(
            customer_id=customer.customer_profile.id,
            is_winning=True
        ).count()

        if total_bids > 0:
            win_rate = winning_bids / total_bids
            score += win_rate * 15  # Até +15 pontos

        # Fator 3: Pontos gastos (compromisso)
        points_spent = PointsTransaction.query.filter(
            PointsTransaction.customer_id == customer.customer_profile.id,
            PointsTransaction.type.in_([
                TxType.auction_win.value,
                TxType.purchase_customer.value
            ])
        ).with_entities(func.sum(PointsTransaction.points)).scalar() or 0

        if points_spent > 0:
            spending_bonus = min(points_spent / 1000, 10)  # Máx +10 pontos
            score += spending_bonus

        # Fator 4: Regularidade (não ficar muito tempo inativo)
        last_bid = Bid.query.filter_by(customer_id=customer.customer_profile.id)\
            .order_by(Bid.created_at.desc()).first()

        if last_bid:
            days_since_last_bid = (datetime.utcnow() - last_bid.created_at).days
            if days_since_last_bid < 7:
                score += 5  # +5 pontos por atividade recente
            elif days_since_last_bid > 90:
                score -= 10  # -10 pontos por inatividade

        # Aplicar penalidades
        # Fator 5: Cancelamentos ou problemas
        # Por enquanto sem penalidades específicas

        return {
            'customer_id': customer_id,
            'score': round(min(score, 100), 2),  # Cap em 100
            'level': ReputationLevel.get_level(min(score, 100)),
            'factors': {
                'total_bids': total_bids,
                'winning_bids': winning_bids,
                'win_rate': round(winning_bids / total_bids * 100, 2) if total_bids > 0 else 0,
                'points_spent': points_spent,
                'days_since_last_bid': days_since_last_bid if last_bid else None
            }
        }