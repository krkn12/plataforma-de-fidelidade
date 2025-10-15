"""
Webhooks para integração com Mercado Pago
Substituindo os webhooks do Stripe
"""
import json
from flask import Blueprint, request, current_app
from .mercadopago_integration import get_mp_integration

webhooks_bp = Blueprint("webhooks", __name__)


@webhooks_bp.route("/mercadopago", methods=["POST"])
def mercadopago_webhook():
    """
    Webhook para processar notificações do Mercado Pago
    """
    try:
        # Verificar se é uma requisição JSON válida
        if not request.is_json:
            current_app.logger.warning("Webhook MP: Requisição não é JSON")
            return "Invalid content type", 400

        request_data = request.get_json()
        current_app.logger.info(f"Webhook MP recebido: {json.dumps(request_data)}")

        # Processar a notificação
        mp = get_mp_integration()
        result = mp.process_webhook_notification(request_data)

        if result["status"] == "success":
            current_app.logger.info("Webhook MP processado com sucesso")
            return "OK", 200
        else:
            current_app.logger.error(f"Erro no processamento do webhook MP: {result.get('message')}")
            return "Error", 500

    except Exception as e:
        current_app.logger.error(f"Erro geral no webhook MP: {e}")
        return "Internal server error", 500


@webhooks_bp.route("/mercadopago/test", methods=["GET", "POST"])
def test_mercadopago_webhook():
    """
    Endpoint de teste para webhooks do Mercado Pago
    """
    if request.method == "GET":
        return {
            "status": "active",
            "service": "Mercado Pago Webhooks",
            "message": "Webhook endpoint ativo. Use POST para testar notificações."
        }

    try:
        # Simular uma notificação de pagamento aprovado
        test_notification = {
            "id": "123456789",
            "live_mode": False,
            "type": "payment",
            "date_created": "2025-01-01T00:00:00.000Z",
            "application_id": "123456789",
            "user_id": "987654321",
            "version": 1,
            "data": {
                "id": "1234567890"
            }
        }

        # Simular dados de pagamento aprovado
        test_payment = {
            "id": 1234567890,
            "status": "approved",
            "status_detail": "accredited",
            "payment_type_id": "credit_card",
            "date_created": "2025-01-01T00:00:00.000Z",
            "date_approved": "2025-01-01T00:01:00.000Z",
            "money_release_date": "2025-01-02T00:00:00.000Z",
            "currency_id": "BRL",
            "transaction_amount": 100.00,
            "transaction_details": {
                "net_received_amount": 95.00,
                "total_paid_amount": 100.00,
                "installment_amount": 100.00,
                "overpaid_amount": 0.00
            },
            "fee_details": [
                {
                    "type": "mercadopago_fee",
                    "amount": 5.00,
                    "fee_payer": "collector"
                }
            ],
            "external_reference": "company_points_1_100",
            "payment_method_id": "visa",
            "payment_method": {
                "id": "visa",
                "type": "credit_card",
                "issuer_id": "1",
                "installments": 1
            }
        }

        # Processar pagamento de teste (função removida - apenas para API)
        # process_successful_payment(test_payment, "test_preference_123")

        return {
            "status": "success",
            "message": "Webhook de teste processado com sucesso",
            "test_payment": test_payment
        }

    except Exception as e:
        current_app.logger.error(f"Erro no teste do webhook MP: {e}")
        return {
            "status": "error",
            "message": str(e)
        }, 500