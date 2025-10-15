"""
API REST para pagamentos com Mercado Pago
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import Role, CustomerProfile
from ..models_subscription import SubscriptionPlan, CustomerSubscription
from datetime import datetime, timedelta
import os

payments_api_bp = Blueprint("payments_api", __name__)

# SDK do Mercado Pago será importado quando estiver instalado
try:
    import mercadopago
    # Usar variáveis de ambiente para o ACCESS_TOKEN
    mp_access_token = os.environ.get("MP_ACCESS_TOKEN")
    if not mp_access_token:
        print("AVISO: MP_ACCESS_TOKEN não configurado no .env")
        HAS_MP_SDK = False
    else:
        sdk = mercadopago.SDK(mp_access_token)
        HAS_MP_SDK = True
except ImportError:
    print("AVISO: SDK do Mercado Pago não instalado. Use 'pip install mercadopago' para instalar.")
    HAS_MP_SDK = False

@payments_api_bp.route("/create-preference", methods=["POST"])
@login_required
def create_preference():
    """Criar preferência de pagamento para assinatura"""
    if current_user.role != Role.customer.value:
        return {'error': 'Apenas clientes podem criar assinaturas'}, 403
    
    if not HAS_MP_SDK:
        return {'error': 'SDK do Mercado Pago não instalado. Use "pip install mercadopago" para instalar.'}, 500
    
    profile = current_user.customer_profile
    data = request.get_json()
    
    plan_id = data.get('planId')
    plan = SubscriptionPlan.query.get(plan_id)
    
    if not plan or not plan.for_customers:
        return {'error': 'Plano inválido'}, 400
    
    # Configurar URLs dinamicamente
    frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:5173")
    backend_url = os.environ.get("BACKEND_URL", "http://localhost:5000")
    
    # Criar preferência de pagamento
    preference_data = {
        "items": [
            {
                "title": f"Assinatura {plan.name}",
                "description": plan.description,
                "quantity": 1,
                "currency_id": "BRL",
                "unit_price": float(plan.price_monthly)
            }
        ],
        "payer": {
            "email": current_user.email,
            "name": profile.user.name,
        },
        "back_urls": {
            "success": f"{frontend_url}/payment/success",
            "failure": f"{frontend_url}/payment/failure",
            "pending": f"{frontend_url}/payment/pending"
        },
        "auto_return": "approved",
        "external_reference": f"{profile.id}_{plan_id}",
        "notification_url": f"{backend_url}/api/payments/webhook"
    }
    
    try:
        preference_response = sdk.preference().create(preference_data)
        preference = preference_response["response"]
        
        # Salvar preferência no banco de dados
        # Você pode criar um modelo para isso se necessário
        
        return {
            'preference_id': preference['id'],
            'init_point': preference['init_point']
        }, 201
    except Exception as e:
        return {'error': f'Erro ao criar preferência: {str(e)}'}, 500

@payments_api_bp.route("/webhook", methods=["POST"])
def webhook():
    """Webhook para receber notificações do Mercado Pago"""
    # Validar webhook secreto se disponível
    webhook_secret = os.environ.get("MP_WEBHOOK_SECRET")
    if webhook_secret and request.headers.get("x-signature") != webhook_secret:
        return jsonify({"status": "error", "message": "Assinatura do webhook inválida"}), 401
    
    if not HAS_MP_SDK:
        return jsonify({"status": "error", "message": "SDK do Mercado Pago não instalado"}), 500
    
    data = request.get_json()
    
    # Processar notificação
    if data.get("type") == "payment":
        payment_id = data.get("data", {}).get("id")
        
        # Obter informações do pagamento
        try:
            payment_info = sdk.payment().get(payment_id)
            payment = payment_info["response"]
            
            # Verificar se o pagamento foi aprovado
            if payment.get("status") == "approved":
                # Obter referência externa para identificar o cliente e o plano
                external_reference = payment.get("external_reference")
                if external_reference and "_" in external_reference:
                    customer_id, plan_id = external_reference.split("_")
                    
                    # Verificar se já existe uma assinatura ativa
                    existing_subscription = CustomerSubscription.query.filter_by(
                        customer_id=customer_id,
                        status="active"
                    ).first()
                    
                    if existing_subscription:
                        # Atualizar assinatura existente
                        existing_subscription.plan_id = plan_id
                        existing_subscription.mp_subscription_id = payment_id
                        existing_subscription.current_period_end = datetime.utcnow() + timedelta(days=30)
                    else:
                        # Criar nova assinatura
                        subscription = CustomerSubscription(
                            customer_id=customer_id,
                            plan_id=plan_id,
                            mp_subscription_id=payment_id,
                            status="active",
                            current_period_start=datetime.utcnow(),
                            current_period_end=datetime.utcnow() + timedelta(days=30)
                        )
                        db.session.add(subscription)
                    
                    db.session.commit()
                    return jsonify({"status": "processed"}), 200
        
        except Exception as e:
            print(f"Erro ao processar webhook: {e}")
            return jsonify({"status": "error"}), 500
    
    return jsonify({"status": "received"}), 200

@payments_api_bp.route("/subscription-status/<subscription_id>", methods=["GET"])
@login_required
def get_subscription_status(subscription_id):
    """Obter status da assinatura"""
    if current_user.role != Role.customer.value:
        return {'error': 'Acesso negado'}, 403
    
    if not HAS_MP_SDK:
        return {'error': 'SDK do Mercado Pago não instalado. Use "pip install mercadopago" para instalar.'}, 500
    
    profile = current_user.customer_profile
    subscription = CustomerSubscription.query.filter_by(
        customer_id=profile.id,
        mp_subscription_id=subscription_id
    ).first()
    
    if not subscription:
        return {'error': 'Assinatura não encontrada'}, 404
    
    # Verificar status no Mercado Pago
    try:
        subscription_info = sdk.subscription().get(subscription_id)
        mp_subscription = subscription_info["response"]
        
        return {
            'status': mp_subscription.get("status"),
            'next_payment_date': mp_subscription.get("next_payment_date"),
            'plan': subscription.plan.name
        }, 200
    except Exception as e:
        return {'error': f'Erro ao obter status: {str(e)}'}, 500

@payments_api_bp.route("/cancel-subscription/<subscription_id>", methods=["POST"])
@login_required
def cancel_subscription(subscription_id):
    """Cancelar assinatura"""
    if current_user.role != Role.customer.value:
        return {'error': 'Acesso negado'}, 403
    
    if not HAS_MP_SDK:
        return {'error': 'SDK do Mercado Pago não instalado. Use "pip install mercadopago" para instalar.'}, 500
    
    profile = current_user.customer_profile
    subscription = CustomerSubscription.query.filter_by(
        customer_id=profile.id,
        mp_subscription_id=subscription_id
    ).first()
    
    if not subscription:
        return {'error': 'Assinatura não encontrada'}, 404
    
    # Cancelar no Mercado Pago
    try:
        sdk.subscription().update(subscription_id, {"status": "canceled"})
        
        # Atualizar no banco de dados
        subscription.status = "canceled"
        subscription.canceled_at = datetime.utcnow()
        db.session.commit()
        
        return {'message': 'Assinatura cancelada com sucesso'}, 200
    except Exception as e:
        return {'error': f'Erro ao cancelar assinatura: {str(e)}'}, 500

@payments_api_bp.route("/simulate-payment", methods=["POST"])
@login_required
def simulate_payment():
    """Simular um pagamento para testes (apenas em desenvolvimento)"""
    print(f"[DEBUG] Requisição para simular pagamento recebida")
    
    if current_user.role != Role.customer.value:
        print(f"[DEBUG] Usuário não é cliente: {current_user.role}")
        return {'error': 'Apenas clientes podem simular pagamentos'}, 403
    
    # Verificar se o perfil do cliente existe
    if not hasattr(current_user, 'customer_profile') or not current_user.customer_profile:
        print(f"[DEBUG] Perfil do cliente não encontrado para o usuário: {current_user.id}")
        return {'error': 'Perfil do cliente não encontrado'}, 400
    
    profile = current_user.customer_profile
    
    # Obter dados da requisição
    try:
        data = request.get_json()
        print(f"[DEBUG] Dados recebidos: {data}")
    except Exception as e:
        print(f"[DEBUG] Erro ao obter JSON da requisição: {str(e)}")
        return {'error': 'Dados JSON inválidos'}, 400
    
    if not data:
        print(f"[DEBUG] Dados da requisição estão vazios")
        return {'error': 'Dados da requisição estão vazios'}, 400
    
    plan_id = data.get('planId')
    print(f"[DEBUG] ID do plano: {plan_id}")
    
    if not plan_id:
        print(f"[DEBUG] ID do plano não fornecido")
        return {'error': 'ID do plano é obrigatório'}, 400
    
    try:
        plan_id = int(plan_id)
    except (ValueError, TypeError):
        print(f"[DEBUG] ID do plano inválido: {plan_id}")
        return {'error': 'ID do plano inválido'}, 400
    
    plan = SubscriptionPlan.query.get(plan_id)
    print(f"[DEBUG] Plano encontrado: {plan}")
    
    if not plan:
        print(f"[DEBUG] Plano não encontrado com ID: {plan_id}")
        return {'error': 'Plano não encontrado'}, 400
    
    if not plan.for_customers:
        print(f"[DEBUG] Plano não é para clientes: {plan.for_customers}")
        return {'error': 'Plano inválido para clientes'}, 400
    
    try:
        # Verificar se já existe uma assinatura ativa
        existing_subscription = CustomerSubscription.query.filter_by(
            customer_id=profile.id,
            status="active"
        ).first()
        
        if existing_subscription:
            # Atualizar assinatura existente
            print(f"[DEBUG] Atualizando assinatura existente: {existing_subscription.id}")
            existing_subscription.plan_id = plan_id
            existing_subscription.current_period_end = datetime.utcnow() + timedelta(days=30)
        else:
            # Criar nova assinatura
            print(f"[DEBUG] Criando nova assinatura para o cliente: {profile.id}")
            subscription = CustomerSubscription(
                customer_id=profile.id,
                plan_id=plan_id,
                status="active",
                current_period_start=datetime.utcnow(),
                current_period_end=datetime.utcnow() + timedelta(days=30)
            )
            db.session.add(subscription)
        
        db.session.commit()
        print(f"[DEBUG] Assinatura criada/atualizada com sucesso")
        
        return {
            'message': f'Assinatura do plano {plan.name} simulada com sucesso!',
            'plan': plan.name,
            'status': 'active'
        }, 201
    except Exception as e:
        db.session.rollback()
        print(f"[DEBUG] Erro ao simular pagamento: {str(e)}")
        return {'error': f'Erro ao simular pagamento: {str(e)}'}, 500