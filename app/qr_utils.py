"""
Utilitários para geração e processamento de QR Codes
"""
import qrcode
import io
import json
import hmac
import hashlib
from datetime import datetime, timedelta
from flask import current_app


def generate_qr_signature(data: str) -> str:
    """Gera assinatura HMAC para dados do QR Code"""
    secret_key = current_app.config.get("QR_CODE_SECRET", "qr-code-secret-key-change-in-production")
    return hmac.new(
        secret_key.encode(),
        data.encode(),
        hashlib.sha256
    ).hexdigest()


def validate_qr_signature(data: str, signature: str) -> bool:
    """Valida assinatura HMAC do QR Code"""
    try:
        expected_signature = generate_qr_signature(data)
        return hmac.compare_digest(expected_signature, signature)
    except Exception as e:
        print(f"Erro ao validar assinatura QR: {e}")
        return False


def is_qr_code_expired(timestamp_str: str) -> bool:
    """Verifica se o QR Code expirou"""
    try:
        qr_timestamp = datetime.fromisoformat(timestamp_str)
        timeout_minutes = current_app.config.get("QR_CODE_TIMEOUT_MINUTES", 5)
        return datetime.utcnow() - qr_timestamp > timedelta(minutes=timeout_minutes)
    except (ValueError, TypeError):
        return True


def generate_customer_qr_payload(customer_unique_id: str) -> dict:
    """Gera payload seguro para QR Code do cliente"""
    timestamp = datetime.utcnow().isoformat()
    data = f"{customer_unique_id}:{timestamp}"
    signature = generate_qr_signature(data)
    
    return {
        "customer_unique_id": customer_unique_id,
        "timestamp": timestamp,
        "signature": signature,
        "type": "customer_qr"
    }


def validate_customer_qr_payload(payload: dict) -> tuple[bool, str]:
    """
    Valida payload do QR Code do cliente
    
    Returns:
        tuple[bool, str]: (is_valid, error_message)
    """
    try:
        # Verificar estrutura básica
        required_fields = ["customer_unique_id", "timestamp", "signature", "type"]
        for field in required_fields:
            if field not in payload:
                return False, f"Campo obrigatório ausente: {field}"
        
        if payload.get("type") != "customer_qr":
            return False, "Tipo de QR Code inválido"
        
        # Verificar assinatura
        data = f"{payload['customer_unique_id']}:{payload['timestamp']}"
        if not validate_qr_signature(data, payload["signature"]):
            return False, "Assinatura inválida"
        
        # Verificar expiração
        if is_qr_code_expired(payload["timestamp"]):
            return False, "QR Code expirado"
        
        return True, "QR Code válido"
        
    except Exception as e:
        return False, f"Erro na validação: {str(e)}"


def generate_qr_code_image(payload: dict) -> bytes:
    """Gera imagem PNG do QR Code a partir do payload"""
    payload_json = json.dumps(payload)
    
    # Criar QR Code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(payload_json)
    qr.make(fit=True)
    
    # Gerar imagem
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Salvar em buffer de memória
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return img_buffer.getvalue()


def parse_qr_code_data(qr_data: str) -> tuple[bool, dict, str]:
    """
    Parse e valida dados do QR Code escaneado

    Args:
        qr_data: String JSON do QR Code

    Returns:
        tuple[bool, dict, str]: (is_valid, payload, error_message)
    """
    try:
        payload = json.loads(qr_data)
        is_valid, message = validate_customer_qr_payload(payload)
        return is_valid, payload, message
    except json.JSONDecodeError:
        return False, {}, "QR Code com formato inválido"
    except Exception as e:
        return False, {}, f"Erro ao processar QR Code: {str(e)}"


def generate_token_qr_payload(token_code: str, points: int, company_name: str, expires_at: str = None) -> dict:
    """Gera payload seguro para QR Code de token empresarial"""
    timestamp = datetime.utcnow().isoformat()
    data = f"{token_code}:{points}:{company_name}:{timestamp}"
    signature = generate_qr_signature(data)

    return {
        "token_code": token_code,
        "points": points,
        "company_name": company_name,
        "timestamp": timestamp,
        "signature": signature,
        "type": "token_qr",
        "expires_at": expires_at
    }


def validate_token_qr_payload(payload: dict) -> tuple[bool, str]:
    """
    Valida payload do QR Code de token

    Returns:
        tuple[bool, str]: (is_valid, error_message)
    """
    try:
        # Verificar estrutura básica
        required_fields = ["token_code", "points", "company_name", "timestamp", "signature", "type"]
        for field in required_fields:
            if field not in payload:
                return False, f"Campo obrigatório ausente: {field}"

        if payload.get("type") != "token_qr":
            return False, "Tipo de QR Code inválido"

        # Verificar assinatura
        data = f"{payload['token_code']}:{payload['points']}:{payload['company_name']}:{payload['timestamp']}"
        if not validate_qr_signature(data, payload["signature"]):
            return False, "Assinatura inválida"

        # Verificar expiração
        if is_qr_code_expired(payload["timestamp"]):
            return False, "QR Code expirado"

        return True, "QR Code de token válido"

    except Exception as e:
        return False, f"Erro na validação: {str(e)}"


def generate_token_qr_code_image(token_code: str, points: int, company_name: str, expires_at: str = None) -> bytes:
    """Gera imagem PNG do QR Code para um token específico"""
    payload = generate_token_qr_payload(token_code, points, company_name, expires_at)
    return generate_qr_code_image(payload)


def parse_token_qr_code_data(qr_data: str) -> tuple[bool, dict, str]:
    """
    Parse e valida dados do QR Code de token

    Args:
        qr_data: String JSON do QR Code

    Returns:
        tuple[bool, dict, str]: (is_valid, payload, error_message)
    """
    try:
        payload = json.loads(qr_data)
        is_valid, message = validate_token_qr_payload(payload)
        return is_valid, payload, message
    except json.JSONDecodeError:
        return False, {}, "QR Code com formato inválido"
    except Exception as e:
        return False, {}, f"Erro ao processar QR Code: {str(e)}"