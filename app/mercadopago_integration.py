"""
Integração completa com Mercado Pago
Substituindo a integração anterior com Stripe
"""
import os
import json
from datetime import datetime, timedelta
from decimal import Decimal
from flask import current_app
import mercadopago
from . import db
from .models import CompanyProfile, CustomerProfile, PointsTransaction, TxType
from .models_subscription import CompanySubscription, CustomerSubscription, SubscriptionPayment, CustomerSubscriptionPayment


class MercadoPagoIntegration:
    """Classe principal para integração com Mercado Pago"""

    def __init__(self):
        self.sdk = None
        self.access_token = os.environ.get('MP_ACCESS_TOKEN')
        self.public_key = os.environ.get('MP_PUBLIC_KEY')

        if not self.access_token:
            current_app.logger.warning("MP_ACCESS_TOKEN não configurado")

        if not self.public_key:
            current_app.logger.warning("MP_PUBLIC_KEY não configurado")

        # Configurar SDK se token disponível
        if self.access_token:
            self.sdk = mercadopago.SDK(self.access_token)

    def get_sdk(self):
        """Retorna instância configurada do SDK"""
        if not self.sdk:
            raise RuntimeError("Mercado Pago não configurado. Configure MP_ACCESS_TOKEN")
        return self.sdk

    def create_preference(self, items, payer_info=None, external_reference=None, notification_url=None):
        """
        Cria uma preferência de pagamento

        Args:
            items: Lista de itens para pagamento
            payer_info: Informações do pagador (opcional)
            external_reference: Referência externa para identificar o pagamento
            notification_url: URL para notificações (opcional)
        """
        try:
            sdk = self.get_sdk()

            preference_data = {
                "items": items,
                "auto_return": "approved",
                # URLs de redirecionamento removidas - API REST only
                # "back_urls": {
                #     "success": url_for('payments.payment_success', _external=True),
                #     "failure": url_for('payments.payment_failure', _external=True),
                #     "pending": url_for('payments.payment_pending', _external=True)
                # },
                "external_reference": external_reference or "no_ref"
            }

            if payer_info:
                preference_data["payer"] = payer_info

            if notification_url:
                preference_data["notification_url"] = notification_url

            # Configurações específicas para pagamentos únicos
            preference_data.update({
                "payment_methods": {
                    "excluded_payment_methods": [],
                    "excluded_payment_types": [],
                    "installments": 12,
                    "default_installments": 1
                },
                "expires": True,
                "expiration_date_to": (datetime.now() + timedelta(hours=24)).isoformat()
            })

            preference_response = sdk.preference().create(preference_data)
            return preference_response

        except Exception as e:
            current_app.logger.error(f"Erro ao criar preferência: {e}")
            raise

    def get_payment_info(self, payment_id):
        """Obtém informações de um pagamento"""
        try:
            sdk = self.get_sdk()
            payment_response = sdk.payment().get(payment_id)
            return payment_response
        except Exception as e:
            current_app.logger.error(f"Erro ao obter pagamento {payment_id}: {e}")
            raise

    def process_webhook_notification(self, request_data, signature=None):
        """
        Processa notificações de webhook do Mercado Pago

        Args:
            request_data: Dados da requisição do webhook
            signature: Assinatura para verificação (opcional)
        """
        try:
            if request_data.get('type') == 'payment':
                payment_id = request_data.get('data', {}).get('id')
                if payment_id:
                    payment_info = self.get_payment_info(payment_id)

                    if payment_info['status'] == 200:
                        payment = payment_info['response']
                        self._handle_payment_update(payment)

            return {"status": "success"}

        except Exception as e:
            current_app.logger.error(f"Erro ao processar webhook: {e}")
            return {"status": "error", "message": str(e)}

    def _handle_payment_update(self, payment):
        """Processa atualização de pagamento"""
        try:
            external_reference = payment.get('external_reference')
            status = payment.get('status')
            payment_id = payment.get('id')

            current_app.logger.info(f"Processando pagamento MP {payment_id}: {status}")

            # Buscar transação relacionada
            transaction = PointsTransaction.query.filter_by(
                external_reference=external_reference
            ).first()

            if not transaction:
                current_app.logger.warning(f"Transação não encontrada para ref: {external_reference}")
                return

            # Atualizar status baseado no status do Mercado Pago
            if status == 'approved':
                self._approve_transaction(transaction, payment)
            elif status == 'rejected':
                self._reject_transaction(transaction, payment)
            elif status == 'cancelled':
                self._cancel_transaction(transaction, payment)

        except Exception as e:
            current_app.logger.error(f"Erro ao processar atualização de pagamento: {e}")
            raise

    def _approve_transaction(self, transaction, payment):
        """Aprova transação e credita pontos"""
        try:
            if transaction.type == TxType.purchase_customer.value:
                # Crédito de pontos para cliente
                customer = CustomerProfile.query.get(transaction.customer_id)
                if customer:
                    customer.points_balance += transaction.points
                    transaction.status = 'completed'

            elif transaction.type == TxType.purchase_company.value:
                # Crédito de pontos para empresa
                company = CompanyProfile.query.get(transaction.company_id)
                if company:
                    company.points_balance += transaction.points
                    transaction.status = 'completed'

            db.session.commit()
            current_app.logger.info(f"Pagamento aprovado: {transaction.points} pontos creditados")

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Erro ao aprovar transação: {e}")
            raise

    def _reject_transaction(self, transaction, payment):
        """Rejeita transação"""
        try:
            transaction.status = 'failed'
            db.session.commit()
            current_app.logger.warning(f"Pagamento rejeitado: {payment.get('id')}")

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Erro ao rejeitar transação: {e}")
            raise

    def _cancel_transaction(self, transaction, payment):
        """Cancela transação"""
        try:
            transaction.status = 'cancelled'
            db.session.commit()
            current_app.logger.info(f"Pagamento cancelado: {payment.get('id')}")

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Erro ao cancelar transação: {e}")
            raise


# Instância global
mp_integration = MercadoPagoIntegration()


def get_mp_integration():
    """Retorna instância da integração com Mercado Pago"""
    return mp_integration