"""
Serviço avançado de analytics e relatórios
Métricas, gráficos e relatórios detalhados para empresas e administradores
"""
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy import func, and_, or_, text
from flask import current_app
from . import db
from .models import User, CompanyProfile, CustomerProfile, Auction, Bid, PointsTransaction, TxType


class AnalyticsService:
    """Serviço completo de analytics"""

    @staticmethod
    def get_platform_overview(start_date: datetime = None, end_date: datetime = None) -> dict:
        """
        Retorna visão geral da plataforma

        Args:
            start_date: Data inicial (opcional)
            end_date: Data final (opcional)

        Returns:
            dict: Métricas gerais da plataforma
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=30)
        if end_date is None:
            end_date = datetime.utcnow()

        # Usuários ativos no período
        active_users = User.query.filter(
            User.created_at.between(start_date, end_date)
        ).count()

        # Empresas ativas
        active_companies = CompanyProfile.query.filter(
            CompanyProfile.user.has(User.created_at.between(start_date, end_date))
        ).count()

        # Clientes ativos
        active_customers = CustomerProfile.query.filter(
            CustomerProfile.user.has(User.created_at.between(start_date, end_date))
        ).count()

        # Leilões criados no período
        auctions_created = Auction.query.filter(
            Auction.company_id.isnot(None),
            Auction.created_at.between(start_date, end_date)  # Assuming Auction has created_at
        ).count()

        # Leilões finalizados
        auctions_finalized = Auction.query.filter(
            Auction.finalized == True,
            Auction.finalized_at.between(start_date, end_date)
        ).count()

        # Volume de pontos movimentados
        points_volume = PointsTransaction.query.filter(
            PointsTransaction.created_at.between(start_date, end_date)
        ).with_entities(func.sum(PointsTransaction.points)).scalar() or 0

        # Valor financeiro (estimado)
        financial_volume = PointsTransaction.query.filter(
            PointsTransaction.created_at.between(start_date, end_date),
            PointsTransaction.price_per_point > 0
        ).with_entities(func.sum(PointsTransaction.total_value)).scalar() or 0

        # Tokens gerados
        tokens_generated = current_app.models.PointToken.query.filter(
            current_app.models.PointToken.created_at.between(start_date, end_date)
        ).count()

        # Tokens resgatados
        tokens_redeemed = current_app.models.PointToken.query.filter(
            current_app.models.PointToken.redeemed_at.between(start_date, end_date)
        ).count()

        return {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'days': (end_date - start_date).days
            },
            'users': {
                'total_active': active_users,
                'companies': active_companies,
                'customers': active_customers,
                'growth_rate': 0  # Calcular baseado no período anterior
            },
            'auctions': {
                'created': auctions_created,
                'finalized': auctions_finalized,
                'success_rate': (auctions_finalized / auctions_created * 100) if auctions_created > 0 else 0
            },
            'transactions': {
                'points_volume': points_volume,
                'financial_volume': round(financial_volume, 2),
                'estimated_revenue': round(financial_volume * 0.1, 2)  # 10% margem estimada
            },
            'tokens': {
                'generated': tokens_generated,
                'redeemed': tokens_redeemed,
                'redemption_rate': (tokens_redeemed / tokens_generated * 100) if tokens_generated > 0 else 0
            }
        }

    @staticmethod
    def get_company_analytics(company_id: int, start_date: datetime = None, end_date: datetime = None) -> dict:
        """
        Analytics detalhados para empresa específica

        Args:
            company_id: ID da empresa
            start_date: Data inicial
            end_date: Data final

        Returns:
            dict: Analytics da empresa
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=90)
        if end_date is None:
            end_date = datetime.utcnow()

        company = CompanyProfile.query.get(company_id)
        if not company:
            return None

        # Leilões da empresa
        auctions = Auction.query.filter_by(company_id=company_id).all()

        # Leilões ativos
        active_auctions = [a for a in auctions if a.status == 'active']

        # Leilões finalizados
        finalized_auctions = [a for a in auctions if a.finalized]

        # Estatísticas de leilões
        total_auctions = len(auctions)
        successful_auctions = len([a for a in finalized_auctions if a.winner_customer_id])

        # Volume de pontos dos leilões
        total_auction_points = sum(
            auction.highest_bid.amount if auction.highest_bid else 0
            for auction in finalized_auctions
        )

        # Transações da empresa
        company_transactions = PointsTransaction.query.filter_by(company_id=company_id).all()

        # Pontos comprados pela empresa
        points_purchased = sum(
            tx.points for tx in company_transactions
            if tx.type == TxType.purchase_company.value
        )

        # Tokens gerados
        tokens_generated = current_app.models.PointToken.query.filter_by(company_id=company_id).count()

        # Receita estimada (baseado nos leilões ganhos)
        estimated_revenue = total_auction_points * 0.05  # Empresa recebe 5 centavos por ponto

        # Análise temporal
        daily_auctions = AnalyticsService._get_daily_auctions(company_id, start_date, end_date)
        daily_revenue = AnalyticsService._get_daily_revenue(company_id, start_date, end_date)

        return {
            'company': {
                'id': company.id,
                'name': company.user.name,
                'approved': company.approved,
                'subscription_status': company.subscription_status
            },
            'overview': {
                'total_auctions': total_auctions,
                'active_auctions': len(active_auctions),
                'successful_auctions': successful_auctions,
                'success_rate': (successful_auctions / total_auctions * 100) if total_auctions > 0 else 0,
                'total_auction_points': total_auction_points,
                'estimated_revenue': round(estimated_revenue, 2),
                'points_purchased': points_purchased,
                'tokens_generated': tokens_generated
            },
            'trends': {
                'daily_auctions': daily_auctions,
                'daily_revenue': daily_revenue,
                'growth_rate': AnalyticsService._calculate_growth_rate(daily_auctions)
            },
            'performance': {
                'average_bid_amount': round(total_auction_points / successful_auctions, 2) if successful_auctions > 0 else 0,
                'top_auction_value': max(
                    (auction.highest_bid.amount for auction in finalized_auctions if auction.highest_bid),
                    default=0
                ),
                'auctions_per_week': total_auctions / max(((end_date - start_date).days / 7), 1)
            }
        }

    @staticmethod
    def get_customer_analytics(customer_id: int, start_date: datetime = None, end_date: datetime = None) -> dict:
        """
        Analytics detalhados para cliente específico

        Args:
            customer_id: ID do cliente
            start_date: Data inicial
            end_date: Data final

        Returns:
            dict: Analytics do cliente
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=90)
        if end_date is None:
            end_date = datetime.utcnow()

        customer = CustomerProfile.query.get(customer_id)
        if not customer:
            return None

        # Lances do cliente
        bids = Bid.query.filter_by(customer_id=customer_id).all()

        # Lances vencedores
        winning_bids = [bid for bid in bids if bid.is_winning]

        # Leilões participados
        participated_auctions = len(set(bid.auction_id for bid in bids))

        # Pontos gastos
        points_spent = sum(bid.amount for bid in bids)

        # Pontos ganhos (vitórias)
        points_won = sum(bid.amount for bid in winning_bids)

        # Tokens resgatados
        tokens_redeemed = current_app.models.PointToken.query.filter_by(customer_id=customer_id).count()

        # Transações do cliente
        transactions = PointsTransaction.query.filter_by(customer_id=customer_id).all()

        # Pontos comprados
        points_purchased = sum(
            tx.points for tx in transactions
            if tx.type == TxType.purchase_customer.value
        )

        # Bônus recebidos
        bonus_received = sum(
            tx.points for tx in transactions
            if tx.type.startswith('bonus_')
        )

        # Análise de atividade
        daily_bids = AnalyticsService._get_daily_bids(customer_id, start_date, end_date)
        bid_success_rate = AnalyticsService._get_bid_success_rate(customer_id, start_date, end_date)

        return {
            'customer': {
                'id': customer.id,
                'name': customer.user.name,
                'unique_id': customer.unique_id,
                'subscription_status': customer.subscription.status if customer.subscription else 'none'
            },
            'activity': {
                'total_bids': len(bids),
                'winning_bids': len(winning_bids),
                'participated_auctions': participated_auctions,
                'win_rate': (len(winning_bids) / len(bids) * 100) if bids else 0,
                'points_spent': points_spent,
                'points_won': points_won,
                'tokens_redeemed': tokens_redeemed,
                'points_purchased': points_purchased,
                'bonus_received': bonus_received
            },
            'trends': {
                'daily_bids': daily_bids,
                'bid_success_rate': bid_success_rate,
                'activity_level': AnalyticsService._calculate_activity_level(daily_bids)
            },
            'insights': {
                'average_bid_amount': round(points_spent / len(bids), 2) if bids else 0,
                'favorite_auction_types': AnalyticsService._get_favorite_auction_types(customer_id),
                'loyalty_score': AnalyticsService._calculate_loyalty_score(customer_id, start_date, end_date)
            }
        }

    @staticmethod
    def get_auction_analytics(auction_id: int) -> dict:
        """
        Analytics detalhados para leilão específico

        Args:
            auction_id: ID do leilão

        Returns:
            dict: Analytics do leilão
        """
        auction = Auction.query.get(auction_id)
        if not auction:
            return None

        # Lances do leilão
        bids = Bid.query.filter_by(auction_id=auction_id).order_by(Bid.amount.desc()).all()

        # Estatísticas básicas
        total_bids = len(bids)
        unique_bidders = len(set(bid.customer_id for bid in bids))

        if bids:
            highest_bid = bids[0].amount
            lowest_bid = bids[-1].amount
            average_bid = sum(bid.amount for bid in bids) / total_bids

            # Análise de incremento
            bid_increments = []
            for i in range(1, len(bids)):
                increment = bids[i-1].amount - bids[i].amount
                bid_increments.append(increment)

            avg_increment = sum(bid_increments) / len(bid_increments) if bid_increments else 0
        else:
            highest_bid = lowest_bid = average_bid = avg_increment = 0

        # Análise temporal
        auction_duration = (auction.ends_at - auction.created_at).total_seconds() / 3600  # horas
        time_to_first_bid = None
        time_to_highest_bid = None

        if bids:
            time_to_first_bid = (bids[-1].created_at - auction.created_at).total_seconds() / 3600
            time_to_highest_bid = (bids[0].created_at - auction.created_at).total_seconds() / 3600

        return {
            'auction': {
                'id': auction.id,
                'title': auction.title,
                'status': auction.status,
                'starting_bid': auction.starting_bid,
                'highest_bid': highest_bid,
                'created_at': auction.created_at.isoformat(),
                'ends_at': auction.ends_at.isoformat(),
                'duration_hours': auction_duration
            },
            'bidding_activity': {
                'total_bids': total_bids,
                'unique_bidders': unique_bidders,
                'highest_bid': highest_bid,
                'lowest_bid': lowest_bid,
                'average_bid': round(average_bid, 2),
                'average_increment': round(avg_increment, 2),
                'bid_frequency': total_bids / max(auction_duration, 1)  # lances por hora
            },
            'timing': {
                'time_to_first_bid_hours': time_to_first_bid,
                'time_to_highest_bid_hours': time_to_highest_bid,
                'auction_velocity': AnalyticsService._calculate_auction_velocity(bids, auction_duration)
            },
            'participants': [
                {
                    'customer_id': bid.customer_id,
                    'bid_count': len([b for b in bids if b.customer_id == bid.customer_id]),
                    'total_bid_amount': sum(b.amount for b in bids if b.customer_id == bid.customer_id),
                    'is_winner': bid.customer_id == auction.winner_customer_id
                }
                for bid in bids[:10]  # Top 10 participantes
            ]
        }

    @staticmethod
    def get_revenue_report(start_date: datetime = None, end_date: datetime = None) -> dict:
        """
        Relatório de receita e financeiro

        Args:
            start_date: Data inicial
            end_date: Data final

        Returns:
            dict: Relatório financeiro
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=30)
        if end_date is None:
            end_date = datetime.utcnow()

        # Receita por tipo de transação
        revenue_by_type = db.session.query(
            PointsTransaction.type,
            func.sum(PointsTransaction.total_value).label('total'),
            func.count(PointsTransaction.id).label('count')
        ).filter(
            PointsTransaction.created_at.between(start_date, end_date),
            PointsTransaction.total_value > 0
        ).group_by(PointsTransaction.type).all()

        # Receita por empresa
        company_revenue = db.session.query(
            CompanyProfile.id,
            CompanyProfile.user_id,
            func.sum(PointsTransaction.total_value).label('revenue'),
            func.count(PointsTransaction.id).label('transactions')
        ).join(PointsTransaction).filter(
            PointsTransaction.created_at.between(start_date, end_date),
            PointsTransaction.company_id.isnot(None)
        ).group_by(CompanyProfile.id, CompanyProfile.user_id).all()

        # Projeção de receita futura
        daily_revenue = AnalyticsService._get_daily_financial_data(start_date, end_date)
        projected_revenue = AnalyticsService._project_revenue(daily_revenue)

        return {
            'period': {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat()
            },
            'summary': {
                'total_revenue': sum(item.total for item in revenue_by_type),
                'total_transactions': sum(item.count for item in revenue_by_type),
                'average_transaction_value': sum(item.total for item in revenue_by_type) / max(sum(item.count for item in revenue_by_type), 1)
            },
            'breakdown': {
                'by_type': [
                    {
                        'type': item.type,
                        'revenue': round(item.total, 2),
                        'transactions': item.count,
                        'percentage': round(item.total / sum(i.total for i in revenue_by_type) * 100, 2) if sum(i.total for i in revenue_by_type) > 0 else 0
                    }
                    for item in revenue_by_type
                ],
                'by_company': [
                    {
                        'company_id': item.id,
                        'company_name': User.query.get(item.user_id).name,
                        'revenue': round(item.revenue, 2),
                        'transactions': item.transactions
                    }
                    for item in company_revenue if item.revenue > 0
                ]
            },
            'trends': {
                'daily_revenue': daily_revenue,
                'growth_rate': AnalyticsService._calculate_growth_rate([
                    {'date': k, 'value': v} for k, v in daily_revenue.items()
                ])
            },
            'projections': {
                'next_30_days': projected_revenue.get('next_30_days', 0),
                'next_90_days': projected_revenue.get('next_90_days', 0),
                'confidence_level': projected_revenue.get('confidence', 0)
            }
        }

    # Métodos auxiliares privados
    @staticmethod
    def _get_daily_auctions(company_id: int, start_date: datetime, end_date: datetime) -> dict:
        """Dados diários de leilões"""
        auctions = Auction.query.filter(
            Auction.company_id == company_id,
            Auction.created_at.between(start_date, end_date)
        ).all()

        daily_data = defaultdict(int)
        for auction in auctions:
            date_key = auction.created_at.date().isoformat()
            daily_data[date_key] += 1

        return dict(daily_data)

    @staticmethod
    def _get_daily_revenue(company_id: int, start_date: datetime, end_date: datetime) -> dict:
        """Receita diária da empresa"""
        transactions = PointsTransaction.query.filter(
            PointsTransaction.company_id == company_id,
            PointsTransaction.created_at.between(start_date, end_date)
        ).all()

        daily_revenue = defaultdict(float)
        for tx in transactions:
            date_key = tx.created_at.date().isoformat()
            daily_revenue[date_key] += tx.total_value

        return {k: round(v, 2) for k, v in daily_revenue.items()}

    @staticmethod
    def _get_daily_bids(customer_id: int, start_date: datetime, end_date: datetime) -> dict:
        """Lances diários do cliente"""
        bids = Bid.query.filter(
            Bid.customer_id == customer_id,
            Bid.created_at.between(start_date, end_date)
        ).all()

        daily_bids = defaultdict(int)
        for bid in bids:
            date_key = bid.created_at.date().isoformat()
            daily_bids[date_key] += 1

        return dict(daily_bids)

    @staticmethod
    def _get_bid_success_rate(customer_id: int, start_date: datetime, end_date: datetime) -> dict:
        """Taxa de sucesso de lances por período"""
        # Implementar análise de taxa de sucesso ao longo do tempo
        return {'overall': 0, 'trend': 'stable'}

    @staticmethod
    def _calculate_growth_rate(data: list) -> float:
        """Calcula taxa de crescimento baseada em dados históricos"""
        if len(data) < 2:
            return 0.0

        # Calcular crescimento baseado nos últimos 7 dias vs período anterior
        recent_data = data[-7:] if len(data) >= 7 else data
        older_data = data[-14:-7] if len(data) >= 14 else data[:len(data)//2]

        if not older_data:
            return 0.0

        recent_avg = sum(item.get('value', 0) for item in recent_data) / len(recent_data)
        older_avg = sum(item.get('value', 0) for item in older_data) / len(older_data)

        if older_avg > 0:
            return round(((recent_avg - older_avg) / older_avg) * 100, 2)

        return 0.0

    @staticmethod
    def _calculate_activity_level(daily_data: dict) -> str:
        """Calcula nível de atividade baseado em dados diários"""
        if not daily_data:
            return 'inactive'

        total_days = len(daily_data)
        active_days = sum(1 for count in daily_data.values() if count > 0)

        activity_rate = active_days / total_days

        if activity_rate >= 0.8:
            return 'very_high'
        elif activity_rate >= 0.6:
            return 'high'
        elif activity_rate >= 0.4:
            return 'moderate'
        elif activity_rate >= 0.2:
            return 'low'
        else:
            return 'very_low'

    @staticmethod
    def _calculate_auction_velocity(bids: list, duration_hours: float) -> dict:
        """Calcula velocidade do leilão"""
        if not bids or duration_hours <= 0:
            return {'bids_per_hour': 0, 'intensity': 'low'}

        bids_per_hour = len(bids) / duration_hours

        if bids_per_hour >= 10:
            intensity = 'very_high'
        elif bids_per_hour >= 5:
            intensity = 'high'
        elif bids_per_hour >= 2:
            intensity = 'moderate'
        elif bids_per_hour >= 0.5:
            intensity = 'low'
        else:
            intensity = 'very_low'

        return {
            'bids_per_hour': round(bids_per_hour, 2),
            'intensity': intensity
        }

    @staticmethod
    def _get_favorite_auction_types(customer_id: int) -> list:
        """Categorias favoritas do cliente"""
        # Implementar análise de preferências
        return []

    @staticmethod
    def _calculate_loyalty_score(customer_id: int, start_date: datetime, end_date: datetime) -> float:
        """Calcula pontuação de fidelidade"""
        # Implementar cálculo de fidelidade
        return 0.0

    @staticmethod
    def _get_daily_financial_data(start_date: datetime, end_date: datetime) -> dict:
        """Dados financeiros diários"""
        transactions = PointsTransaction.query.filter(
            PointsTransaction.created_at.between(start_date, end_date),
            PointsTransaction.total_value > 0
        ).all()

        daily_data = defaultdict(float)
        for tx in transactions:
            date_key = tx.created_at.date().isoformat()
            daily_data[date_key] += tx.total_value

        return {k: round(v, 2) for k, v in daily_data.items()}

    @staticmethod
    def _project_revenue(daily_revenue: dict) -> dict:
        """Projetar receita futura baseada em tendências"""
        if not daily_revenue:
            return {'next_30_days': 0, 'next_90_days': 0, 'confidence': 0}

        # Calcular média móvel dos últimos 7 dias
        recent_values = list(daily_revenue.values())[-7:]
        avg_daily = sum(recent_values) / len(recent_values) if recent_values else 0

        # Projetar para próximos períodos
        next_30_days = avg_daily * 30
        next_90_days = avg_daily * 90

        # Calcular nível de confiança baseado na variabilidade
        if len(recent_values) >= 3:
            variance = sum((x - avg_daily) ** 2 for x in recent_values) / len(recent_values)
            confidence = max(0, 100 - (variance / avg_daily * 100) if avg_daily > 0 else 0)
        else:
            confidence = 50

        return {
            'next_30_days': round(next_30_days, 2),
            'next_90_days': round(next_90_days, 2),
            'confidence': round(confidence, 2)
        }