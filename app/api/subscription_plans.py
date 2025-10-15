"""
API REST para planos de assinatura
"""
from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from ..models import Role
from ..models_subscription import SubscriptionPlan

subscription_plans_api_bp = Blueprint("subscription_plans_api", __name__)

@subscription_plans_api_bp.route("/", methods=["GET"])
@login_required
def get_subscription_plans():
    """Obter planos de assinatura disponíveis"""
    # Se for cliente, retornar apenas planos para clientes
    if current_user.role == Role.customer.value:
        plans = SubscriptionPlan.query.filter_by(
            for_customers=True,
            active=True
        ).all()
    else:
        # Para outros papéis, retornar todos os planos ativos
        plans = SubscriptionPlan.query.filter_by(active=True).all()
    
    plans_data = []
    for plan in plans:
        plan_data = {
            'id': plan.id,
            'name': plan.name,
            'description': plan.description,
            'price_monthly': float(plan.price_monthly),
            'max_auctions': plan.max_auctions,
            'max_bids': plan.max_bids,
            'discounts': float(plan.discounts) if plan.discounts else 0,
            'monthly_bonus_points': plan.monthly_bonus_points,
            'bonus_percentage': float(plan.bonus_percentage) if plan.bonus_percentage else 0,
            'loyalty_bonus_points': plan.loyalty_bonus_points,
            'bonus_active': plan.bonus_active,
            'for_customers': plan.for_customers,
            'analytics_access': plan.analytics_access,
            'priority_support': plan.priority_support
        }
        plans_data.append(plan_data)
    
    return {'plans': plans_data}, 200