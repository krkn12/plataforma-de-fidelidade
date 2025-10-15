"""
Script para criar planos de assinatura padrão
"""
from app.models_subscription import SubscriptionPlan

def create_default_plans():
    """Cria planos de assinatura padrão no banco"""

    # Plano gratuito (apenas visualização)
    free_plan = SubscriptionPlan(
        name="Gratuito",
        description="Visualização de leilões e participação básica",
        price_monthly=0.00,
        max_auctions=0,
        max_customers=0,
        analytics_access=False,
        priority_support=False,
        active=True
    )

    # Plano básico
    basic_plan = SubscriptionPlan(
        name="Básico",
        description="Permite solicitar criação de leilões com aprovação do admin",
        price_monthly=99.99,
        max_auctions=5,
        max_customers=100,
        analytics_access=False,
        priority_support=False,
        active=True
    )

    # Plano premium
    premium_plan = SubscriptionPlan(
        name="Premium",
        description="Leilões ilimitados com analytics básico",
        price_monthly=199.99,
        max_auctions=0,  # ilimitado
        max_customers=1000,
        analytics_access=True,
        priority_support=False,
        active=True
    )

    # Plano enterprise
    enterprise_plan = SubscriptionPlan(
        name="Enterprise",
        description="Solução completa com suporte prioritário",
        price_monthly=499.99,
        max_auctions=0,  # ilimitado
        max_customers=0,  # ilimitado
        analytics_access=True,
        priority_support=True,
        active=True
    )

    # Planos para clientes
    basic_client_plan = SubscriptionPlan(
        name="Básico Cliente",
        description="Mais lances por dia e 5% desconto em compras de pontos",
        price_monthly=19.99,
        max_bids=50,
        discounts=0.05,
        analytics_access=False,
        priority_support=False,
        for_customers=True,
        active=True
    )

    premium_client_plan = SubscriptionPlan(
        name="Premium Cliente",
        description="Lances ilimitados, 10% desconto e suporte prioritário",
        price_monthly=49.99,
        max_bids=0,  # ilimitado
        discounts=0.10,
        analytics_access=True,
        priority_support=True,
        for_customers=True,
        active=True
    )

    # Adicionar ao banco
    plans = [free_plan, basic_plan, premium_plan, enterprise_plan, basic_client_plan, premium_client_plan]

    from app.models import db
    for plan in plans:
        db.session.add(plan)

    db.session.commit()
    print(f"✅ {len(plans)} planos de assinatura criados com sucesso!")