from datetime import datetime, timedelta
import secrets
import string
from flask import abort
from . import db
from .models import CompanyProfile, CustomerProfile, PointsTransaction, TxType, Auction, Bid, PointToken, FrozenPoints, PrizeType, BonusTransaction

COMPANY_POINT_COST = 0.05  # BRL per point
CUSTOMER_POINT_COST = 0.07  # BRL per point
CUSTOMER_MIN_PURCHASE_BRL = 70.0






def customer_purchase_points(customer: CustomerProfile, amount_brl: float):
    if amount_brl < CUSTOMER_MIN_PURCHASE_BRL:
        abort(400, f"Minimum purchase is R$ {CUSTOMER_MIN_PURCHASE_BRL:.2f}")
    points = int(amount_brl / CUSTOMER_POINT_COST)
    if points <= 0:
        abort(400, "Amount too low for at least 1 point")
    
    # Adicionar bônus percentual se cliente tiver assinatura ativa
    bonus_points = calculate_purchase_bonus(customer, points)
    total_points = points + bonus_points
    
    customer.points_balance += total_points
    
    # Transação principal
    tx = PointsTransaction(
        type=TxType.purchase_customer.value,
        points=points,
        price_per_point=CUSTOMER_POINT_COST,
        total_value=round(points * CUSTOMER_POINT_COST, 2),
        customer_id=customer.id,
    )
    db.session.add(tx)
    
    # Transação de bônus se houver
    if bonus_points > 0 and customer.subscription:
        bonus_tx = BonusTransaction(
            customer_id=customer.id,
            subscription_id=customer.subscription.id,
            points=bonus_points,
            bonus_type="purchase",
            description=f"Bônus de {int(customer.subscription.plan.bonus_percentage * 100)}% na compra"
        )
        db.session.add(bonus_tx)
        
        # Transação de pontos para o bônus
        bonus_points_tx = PointsTransaction(
            type=TxType.bonus_purchase.value,
            points=bonus_points,
            customer_id=customer.id,
            price_per_point=0.0,
            total_value=0.0
        )
        db.session.add(bonus_points_tx)
    
    db.session.commit()
    return tx, total_points


def place_bid(customer: CustomerProfile, auction: Auction, bid_amount: float):
    now = datetime.utcnow()
    if auction.status != 'active' or auction.ends_at <= now:
        abort(400, "Leilão não está ativo")
    if auction.finalized:
        abort(400, "Leilão já finalizado")
    if bid_amount <= 0:
        abort(400, "Valor do lance deve ser positivo")

    # Encontra o maior lance atual
    highest_bid = Bid.query.filter_by(auction_id=auction.id).order_by(Bid.amount.desc()).first()

    if highest_bid:
        # Se houver lances, o mínimo é o maior lance + incremento
        current_min_bid = highest_bid.amount + auction.min_bid_increment
    else:
        # Se não houver lances, usa o preço inicial
        current_min_bid = auction.starting_bid

    if bid_amount < current_min_bid:
        abort(400, f"Lance mínimo é R$ {current_min_bid:.2f}")

    # Verifica se o cliente tem pontos suficientes (incluindo pontos congelados)
    total_available_points = customer.points_balance + get_frozen_points_total(customer, auction)
    if total_available_points < bid_amount:
        abort(400, "Pontos insuficientes")

    # Congela os pontos em vez de deduzir
    frozen_points = FrozenPoints(
        customer_id=customer.id,
        auction_id=auction.id,
        points=int(bid_amount)
    )

    bid = Bid(auction_id=auction.id, customer_id=customer.id, amount=bid_amount, points=int(bid_amount))

    db.session.add_all([frozen_points, bid])
    db.session.commit()

    # Notificar sobre o lance
    try:
        from .services_notifications import NotificationEvents
        NotificationEvents.on_bid_placed(bid, auction)
    except Exception as e:
        print(f"Erro ao enviar notificação de lance: {e}")

    return bid


def get_frozen_points_total(customer: CustomerProfile, auction: Auction) -> int:
    """Retorna o total de pontos congelados do cliente neste leilão"""
    frozen_points = FrozenPoints.query.filter_by(
        customer_id=customer.id,
        auction_id=auction.id,
        released_at=None
    ).all()
    
    return sum(fp.points for fp in frozen_points)


def release_frozen_points(customer: CustomerProfile, auction: Auction):
    """Libera todos os pontos congelados do cliente neste leilão"""
    frozen_points = FrozenPoints.query.filter_by(
        customer_id=customer.id,
        auction_id=auction.id,
        released_at=None
    ).all()
    
    for fp in frozen_points:
        fp.released_at = datetime.utcnow()
    
    db.session.commit()


def finalize_auction(auction: Auction):
    """Finaliza um leilão, determina o vencedor e deduz pontos apenas do vencedor"""
    if auction.finalized:
        return  # Já finalizado

    now = datetime.utcnow()
    if auction.ends_at > now and auction.status == 'active':
        abort(400, "Leilão ainda está ativo")

    # Encontra o lance vencedor (maior lance)
    winning_bid = Bid.query.filter_by(auction_id=auction.id).order_by(Bid.amount.desc()).first()

    if winning_bid:
        # Define o vencedor
        auction.winner_customer_id = winning_bid.customer_id
        auction.finalized = True
        auction.finalized_at = now
        auction.status = 'ended'

        # Deduz pontos apenas do vencedor
        winner_customer = CustomerProfile.query.get(winning_bid.customer_id)
        if winner_customer:
            # Libera todos os pontos congelados do vencedor
            release_frozen_points(winner_customer, auction)

            # Deduz os pontos do lance vencedor
            winner_customer.points_balance -= int(winning_bid.amount)

            # Cria transação de vitória
            win_tx = PointsTransaction(
                type=TxType.auction_win.value,
                points=int(winning_bid.amount),
                customer_id=winning_bid.customer_id,
                auction_id=auction.id
            )
            db.session.add(win_tx)

        # Libera pontos congelados dos perdedores
        losing_bids = Bid.query.filter(
            Bid.auction_id == auction.id,
            Bid.id != winning_bid.id
        ).all()

        for bid in losing_bids:
            customer = CustomerProfile.query.get(bid.customer_id)
            if customer:
                release_frozen_points(customer, auction)

    else:
        # Nenhum lance - apenas finaliza
        auction.finalized = True
        auction.finalized_at = now
        auction.status = 'ended'

    db.session.commit()

    # Notificar sobre finalização do leilão
    try:
        from .services_notifications import NotificationEvents
        if winning_bid and winner_customer:
            NotificationEvents.on_auction_won(winner_customer, auction)
    except Exception as e:
        print(f"Erro ao enviar notificação de finalização: {e}")


def check_and_finalize_expired_auctions():
    """Verifica e finaliza leilões expirados"""
    try:
        now = datetime.utcnow()
        expired_auctions = Auction.query.filter(
            Auction.ends_at <= now,
            Auction.active == True,
            Auction.finalized == False
        ).all()

        for auction in expired_auctions:
            try:
                finalize_auction(auction)
            except Exception as e:
                print(f"Erro ao finalizar leilao {auction.id}: {e}")
                import traceback
                traceback.print_exc()
    except Exception as e:
        print(f"Erro geral no agendador: {e}")


def generate_point_tokens(company: CompanyProfile, quantity: int, points_per_token: int):
    """Gera tokens de pontos para uma empresa"""
    if quantity <= 0 or points_per_token <= 0:
        abort(400, "Quantidade e pontos por token devem ser positivos")
    
    total_points = quantity * points_per_token
    
    # Cria transação de geração de tokens (apenas para registro)
    tx = PointsTransaction(
        type=TxType.token_generation.value,
        points=total_points,
        company_id=company.id,
        price_per_point=0.0,
        total_value=0.0
    )
    db.session.add(tx)
    
    tokens = []
    for _ in range(quantity):
        # Gera token único (12 caracteres alfanuméricos)
        token = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))
        
        point_token = PointToken(
            token=token,
            points=points_per_token,
            company_id=company.id,
            expires_at=datetime.utcnow() + timedelta(days=365)  # Expira em 1 ano
        )
        tokens.append(point_token)
        db.session.add(point_token)
    
    db.session.commit()
    return tokens


def calculate_token_redemption_bonus(customer: CustomerProfile, token_points: int) -> int:
    """
    Calcula bônus adicional no resgate de tokens para clientes com assinatura ativa

    Args:
        customer: Cliente que está resgatando o token
        token_points: Pontos originais do token

    Returns:
        int: Pontos de bônus adicionais (0 se não houver assinatura ou bônus)
    """
    # Verificar se cliente tem assinatura ativa
    if not customer.subscription or not customer.subscription.is_active:
        return 0

    # Verificar se o plano permite bônus
    if not customer.subscription.plan.bonus_active:
        return 0

    # Calcular bônus percentual
    bonus_percentage = customer.subscription.plan.bonus_percentage
    bonus_points = int(token_points * bonus_percentage)

    return bonus_points


def redeem_point_token(customer: CustomerProfile, token_code: str):
    """Resgata um token de pontos para um cliente"""
    print(f"🔍 [DEBUG] ===== INICIANDO RESGATE DE TOKEN =====")
    print(f"🔍 [DEBUG] Cliente: {customer.user.name} (ID: {customer.id})")
    print(f"🔍 [DEBUG] Token procurado: {token_code}")

    token = PointToken.query.filter_by(token=token_code, status='active').first()

    if not token:
        print(f"❌ [DEBUG] Token não encontrado: {token_code}")
        abort(400, "Token inválido ou já resgatado")

    print(f"✅ [DEBUG] Token encontrado: {token.token}")
    print(f"🔍 [DEBUG] Detalhes do token:")
    print(f"   - Pontos: {token.points}")
    print(f"   - Empresa: {token.company.user.name}")
    print(f"   - Expira em: {token.expires_at}")
    print(f"   - Status: {token.status}")
    print(f"   - Já resgatado por cliente ID: {token.customer_id}")
    print(f"   - Data de resgate: {token.redeemed_at}")

    # Verificar se já expirou
    current_time = datetime.utcnow()
    if token.expires_at and token.expires_at < current_time:
        print(f"❌ [DEBUG] Token expirado! Data atual: {current_time}, Expiração: {token.expires_at}")
        abort(400, "Token expirado")

    print(f"✅ [DEBUG] Token ainda válido")

    # Verificar se já foi resgatado
    if token.customer_id and token.customer_id != customer.id:
        print(f"❌ [DEBUG] Token já resgatado por outro cliente (ID: {token.customer_id})")
        abort(400, "Token já foi resgatado por outro cliente")

    print(f"✅ [DEBUG] Token disponível para resgate")

    # Calcular bônus adicional se cliente tiver assinatura ativa
    base_points = token.points
    bonus_points = calculate_token_redemption_bonus(customer, base_points)

    print(f"🔍 [DEBUG] Cliente tem assinatura ativa: {customer.subscription.is_active if customer.subscription else False}")
    print(f"🔍 [DEBUG] Pontos base do token: {base_points}")
    print(f"🔍 [DEBUG] Pontos de bônus adicionais: {bonus_points}")

    # Saldo antes da transação
    old_balance = customer.points_balance
    total_points = base_points + bonus_points
    print(f"🔍 [DEBUG] Saldo atual do cliente: {old_balance} pontos")
    print(f"🔍 [DEBUG] Total a creditar: {base_points} + {bonus_points} = {total_points}")

    # Credita pontos ao cliente (base + bônus)
    customer.points_balance += total_points
    new_balance = customer.points_balance
    print(f"🔍 [DEBUG] Atualizando saldo: {old_balance} + {total_points} = {new_balance}")

    # Atualiza status do token
    token.status = 'redeemed'
    token.redeemed_at = datetime.utcnow()
    token.customer_id = customer.id
    print(f"🔍 [DEBUG] Marcando token como resgatado por cliente ID: {customer.id}")

    # Cria transação principal (pontos do token)
    tx = PointsTransaction(
        type=TxType.token_redemption.value,
        points=base_points,
        customer_id=customer.id,
        price_per_point=0.0,
        total_value=0.0
    )
    print(f"🔍 [DEBUG] Criando transação de {base_points} pontos (token)")
    db.session.add(tx)

    # Cria transação de bônus se houver
    if bonus_points > 0 and customer.subscription:
        bonus_tx = BonusTransaction(
            customer_id=customer.id,
            subscription_id=customer.subscription.id,
            points=bonus_points,
            bonus_type="token_redemption",
            description=f"Bônus de {int(customer.subscription.plan.bonus_percentage * 100)}% no resgate de token"
        )
        db.session.add(bonus_tx)

        # Transação adicional para os pontos de bônus
        bonus_points_tx = PointsTransaction(
            type=TxType.bonus_token_redemption.value,
            points=bonus_points,
            customer_id=customer.id,
            price_per_point=0.0,
            total_value=0.0
        )
        db.session.add(bonus_points_tx)

        print(f"🔍 [DEBUG] Criando transação de bônus: {bonus_points} pontos")

    print(f"🔍 [DEBUG] Efetuando commit no banco...")
    db.session.commit()

    # Notificar sobre resgate de token
    try:
        from .services_notifications import NotificationEvents
        NotificationEvents.on_token_redeemed(customer, base_points, bonus_points)
    except Exception as e:
        print(f"Erro ao enviar notificação de token: {e}")

    print(f"✅ [DEBUG] ===== RESGATE CONCLUÍDO COM SUCESSO =====")
    print(f"✅ [DEBUG] Cliente: {customer.user.name}")
    print(f"✅ [DEBUG] Pontos do token: {base_points}")
    print(f"✅ [DEBUG] Pontos de bônus: {bonus_points}")
    print(f"✅ [DEBUG] Total creditado: {total_points}")
    print(f"✅ [DEBUG] Saldo anterior: {old_balance}")
    print(f"✅ [DEBUG] Saldo atual: {new_balance}")
    print(f"✅ [DEBUG] Token: {token.token}")

    return token, total_points, bonus_points


def get_customer_bonus_info(customer: CustomerProfile) -> dict:
    """
    Retorna informações consolidadas de bônus do cliente

    Returns:
        dict: Informações de bônus incluindo resgate de tokens
    """
    has_subscription = customer.subscription and customer.subscription.is_active
    subscription_plan = customer.subscription.plan.name if has_subscription else "Nenhum"

    # Calcular bônus em diferentes cenários
    token_bonus_percentage = 0
    if has_subscription and customer.subscription.plan.bonus_active:
        token_bonus_percentage = int(customer.subscription.plan.bonus_percentage * 100)

    return {
        "has_active_subscription": has_subscription,
        "subscription_plan": subscription_plan,
        "subscription_status": customer.subscription.status if customer.subscription else "inactive",
        "monthly_bonus_points": calculate_monthly_bonus(customer),
        "purchase_bonus_percentage": int((customer.subscription.plan.bonus_percentage * 100)) if has_subscription else 0,
        "token_redemption_bonus_percentage": token_bonus_percentage,
        "loyalty_bonus_points": calculate_loyalty_bonus(customer),
        "next_monthly_bonus": None,  # Implementar lógica se necessário
        "token_bonus_available": has_subscription and customer.subscription.plan.bonus_active,
        "description": f"Clientes com assinatura ativa recebem {token_bonus_percentage}% de bônus adicional ao resgatar tokens de pontos das empresas."
    }


def calculate_months_active(subscription) -> int:
    """Calcula quantos meses a assinatura está ativa"""
    if not subscription.current_period_start:
        return 0
    
    now = datetime.utcnow()
    months_active = (now.year - subscription.current_period_start.year) * 12 + (now.month - subscription.current_period_start.month)
    return max(1, months_active)


def calculate_monthly_bonus(customer: CustomerProfile) -> int:
    """Calcula bônus mensal baseado na assinatura ativa"""
    if not customer.subscription or not customer.subscription.is_active:
        return 0
    
    if not customer.subscription.plan.bonus_active:
        return 0
    
    return customer.subscription.plan.monthly_bonus_points


def calculate_purchase_bonus(customer: CustomerProfile, purchase_points: int) -> int:
    """Calcula bônus percentual em compras"""
    if not customer.subscription or not customer.subscription.is_active:
        return 0
    
    if not customer.subscription.plan.bonus_active:
        return 0
    
    bonus_percentage = customer.subscription.plan.bonus_percentage
    return int(purchase_points * bonus_percentage)


def calculate_loyalty_bonus(customer: CustomerProfile) -> int:
    """Calcula bônus de fidelidade baseado no tempo de assinatura"""
    if not customer.subscription or not customer.subscription.is_active:
        return 0
    
    if not customer.subscription.plan.bonus_active:
        return 0
    
    # Lógica para calcular tempo de assinatura
    months_active = calculate_months_active(customer.subscription)
    return customer.subscription.plan.loyalty_bonus_points * months_active


def credit_bonus_points(customer: CustomerProfile, subscription, points: int, bonus_type: str, description: str = None):
    """Credita pontos bônus ao cliente e registra a transação"""
    if points <= 0:
        return None
    
    # Credita pontos ao cliente
    customer.points_balance += points
    
    # Cria transação de bônus
    bonus_tx = BonusTransaction(
        customer_id=customer.id,
        subscription_id=subscription.id,
        points=points,
        bonus_type=bonus_type,
        description=description or f"Bônus {bonus_type} - {points} pontos"
    )
    db.session.add(bonus_tx)
    
    # Cria transação de pontos regular para histórico
    tx_type = getattr(TxType, f"bonus_{bonus_type}", TxType.bonus_monthly)
    points_tx = PointsTransaction(
        type=tx_type.value,
        points=points,
        customer_id=customer.id,
        price_per_point=0.0,
        total_value=0.0
    )
    db.session.add(points_tx)
    
    db.session.commit()
    return bonus_tx


def distribute_monthly_bonuses():
    """Distribui bônus mensais para todos os clientes com assinatura ativa"""
    try:
        from .models_subscription import CustomerSubscription
        active_subscriptions = CustomerSubscription.query.filter_by(status="active").all()
        
        for subscription in active_subscriptions:
            if subscription.is_active and subscription.customer:
                bonus_points = calculate_monthly_bonus(subscription.customer)
                if bonus_points > 0:
                    credit_bonus_points(
                        subscription.customer,
                        subscription,
                        bonus_points,
                        "monthly",
                        f"Bônus mensal - {bonus_points} pontos"
                    )
                    print(f"✅ Bônus mensal distribuído: {subscription.customer.user.name} - {bonus_points} pontos")
        
        print("✅ Distribuição de bônus mensais concluída")
        
    except Exception as e:
        print(f"❌ Erro na distribuição de bônus mensais: {e}")
        import traceback
        traceback.print_exc()


def cleanup_expired_notifications():
    """Remove notificações expiradas (rodar periodicamente)"""
    try:
        from .models import Notification
        now = datetime.utcnow()
        expired_count = Notification.query.filter(
            Notification.expires_at < now
        ).delete()

        if expired_count > 0:
            db.session.commit()
            print(f"🧹 {expired_count} notificações expiradas removidas")

        return expired_count

    except Exception as e:
        print(f"❌ Erro na limpeza de notificações: {e}")
        import traceback
        traceback.print_exc()
