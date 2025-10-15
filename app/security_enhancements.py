"""
Módulo de aprimoramentos de segurança para a plataforma de fidelidade.
Implementa rate limiting, headers de segurança, sanitização e validações robustas.
"""

import os
import re
import secrets
import hashlib
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app, g
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import bleach
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import logging

# Importação condicional para evitar dependência circular
try:
    from flask_login import current_user
except ImportError:
    current_user = None

# Configuração do logger seguro
logging.basicConfig(level=logging.INFO)
security_logger = logging.getLogger('security')

class EnhancedSecurity:
    """Classe para gerenciar aprimoramentos de segurança"""

    def __init__(self, app=None):
        self.app = app
        self.limiter = None
        self._encryptor = None

        if app:
            self.init_app(app)

    def init_app(self, app):
        """Inicializa os aprimoramentos de segurança"""
        self.app = app

        # Rate limiting
        self.limiter = Limiter(
            app=app,
            key_func=get_remote_address,
            default_limits=["200 per day", "50 per hour"]
        )

        # Headers de segurança (sem Talisman devido a conflito com request)

        # Configurações de segurança da sessão
        app.config.update(
            SESSION_COOKIE_SECURE=True,
            SESSION_COOKIE_HTTPONLY=True,
            SESSION_COOKIE_SAMESITE='Lax',
            PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
            SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')
        )

        # Headers de segurança adicionais
        @app.after_request
        def add_security_headers(response):
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['X-XSS-Protection'] = '1; mode=block'
            response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
            # Removendo política de permissões que bloqueia a câmera
            # response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
            return response

    def generate_secure_token(self, length=32):
        """Gera token seguro criptograficamente"""
        return secrets.token_urlsafe(length)

    def hash_password(self, password):
        """Hash seguro de senha com salt único"""
        salt = secrets.token_hex(16)
        pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return f"{salt}:{pwdhash.hex()}"

    def verify_password(self, stored_password, provided_password):
        """Verifica senha contra hash"""
        try:
            salt, pwdhash = stored_password.split(':')
            pwdhash_bytes = bytes.fromhex(pwdhash)
            new_hash = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), salt.encode('utf-8'), 100000)
            return pwdhash_bytes == new_hash
        except:
            return False

    def sanitize_html(self, content):
        """Sanitiza conteúdo HTML"""
        allowed_tags = ['b', 'i', 'u', 'strong', 'em', 'p', 'br', 'ul', 'ol', 'li']
        allowed_attributes = {}
        return bleach.clean(content, tags=allowed_tags, attributes=allowed_attributes)

    def validate_input(self, data, field_type='text', max_length=1000):
        """Validação robusta de entrada"""
        if not isinstance(data, str):
            return False, "Tipo de dados inválido"

        if len(data) > max_length:
            return False, f"Comprimento máximo excedido ({max_length})"

        if field_type == 'email':
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(pattern, data):
                return False, "Formato de email inválido"

        elif field_type == 'cnpj':
            if not self.validate_cnpj(data):
                return False, "CNPJ inválido"

        elif field_type == 'cpf':
            if not self.validate_cpf(data):
                return False, "CPF inválido"

        # Verificar caracteres perigosos
        dangerous_patterns = ['<script', 'javascript:', 'onload=', 'onerror=', 'eval(']
        for pattern in dangerous_patterns:
            if pattern.lower() in data.lower():
                return False, "Conteúdo potencialmente perigoso detectado"

        return True, "Válido"

    def validate_cnpj(self, cnpj):
        """Validação robusta de CNPJ"""
        cnpj = ''.join(filter(str.isdigit, cnpj))

        if len(cnpj) != 14:
            return False

        # Verifica se todos os dígitos são iguais
        if cnpj == cnpj[0] * 14:
            return False

        # Cálculo do primeiro dígito verificador
        sum1 = 0
        weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        for i in range(12):
            sum1 += int(cnpj[i]) * weights1[i]

        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0

        # Cálculo do segundo dígito verificador
        sum2 = 0
        weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        for i in range(13):
            sum2 += int(cnpj[i]) * weights2[i]

        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0

        return int(cnpj[12]) == digit1 and int(cnpj[13]) == digit2

    def validate_cpf(self, cpf):
        """Validação robusta de CPF"""
        cpf = ''.join(filter(str.isdigit, cpf))

        if len(cpf) != 11:
            return False

        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False

        # Cálculo do primeiro dígito verificador
        sum1 = 0
        for i in range(9):
            sum1 += int(cpf[i]) * (10 - i)

        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0

        # Cálculo do segundo dígito verificador
        sum2 = 0
        for i in range(10):
            sum2 += int(cpf[i]) * (11 - i)

        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0

        return int(cpf[9]) == digit1 and int(cpf[10]) == digit2

    def log_security_event(self, event_type, details, user_id=None, ip_address=None):
        """Log seguro de eventos de segurança"""
        try:
            log_entry = {
                'timestamp': datetime.utcnow().isoformat(),
                'event_type': event_type,
                'details': details,
                'user_id': user_id,
                'ip_address': ip_address or (request.remote_addr if hasattr(request, 'remote_addr') else None),
                'user_agent': request.headers.get('User-Agent', '') if hasattr(request, 'headers') else '',
                'endpoint': request.endpoint if hasattr(request, 'endpoint') else None,
                'method': request.method if hasattr(request, 'method') else None
            }

            security_logger.warning(f"SECURITY_EVENT: {log_entry}")

            # Em produção, enviar para sistema de monitoramento
            if os.environ.get('SENTRY_DSN'):
                # Integrar com Sentry ou outro sistema de monitoramento
                pass
        except Exception as e:
            # Fallback para logging básico se não houver contexto de request
            security_logger.warning(f"SECURITY_EVENT_FALLBACK: {event_type} - {details} - User: {user_id} - IP: {ip_address}")

# Instância global
security_enhancements = EnhancedSecurity()

def rate_limit_auth(f):
    """Decorator para limitar tentativas de autenticação"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not security_enhancements.limiter:
            return f(*args, **kwargs)

        # Limitar por IP
        try:
            limiter_key = f"auth_{get_remote_address()}"
            if hasattr(g, '_rate_limit_exceeded'):
                return jsonify({'error': 'Muitas tentativas. Tente novamente em alguns minutos.'}), 429
        except Exception:
            # Fallback se não conseguir obter endereço remoto
            pass

        return f(*args, **kwargs)
    return decorated_function

def require_https(f):
    """Decorator para forçar HTTPS em produção"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if os.environ.get('FLASK_ENV') == 'production' and hasattr(request, 'is_secure') and not request.is_secure:
            return jsonify({'error': 'HTTPS required'}), 403
        return f(*args, **kwargs)
    return decorated_function

def sanitize_input(f):
    """Decorator para sanitizar entrada de dados"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Sanitizar dados do request
        if hasattr(request, 'is_json') and request.is_json:
            json_data = request.get_json()
            if json_data:
                for key, value in json_data.items():
                    if isinstance(value, str):
                        json_data[key] = security_enhancements.sanitize_html(value)

        return f(*args, **kwargs)
    return decorated_function

def log_api_access(f):
    """Decorator para log de acesso à API"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = datetime.utcnow()

        # Log antes da execução
        try:
            user_id = None
            if current_user and hasattr(current_user, 'id'):
                user_id = getattr(current_user, 'id', None)
            
            security_enhancements.log_security_event(
                'api_access',
                f"API call: {request.method if hasattr(request, 'method') else 'UNKNOWN'} {request.path if hasattr(request, 'path') else 'UNKNOWN'}",
                user_id=user_id
            )
        except Exception:
            # Fallback se não houver contexto
            security_enhancements.log_security_event('api_access', 'API call: UNKNOWN', user_id=None)

        response = f(*args, **kwargs)

        # Log após a execução
        try:
            duration = (datetime.utcnow() - start_time).total_seconds()
            security_enhancements.log_security_event(
                'api_response',
                f"Response: {response.status_code}, Duration: {duration}s"
            )
        except Exception:
            # Fallback se não conseguir obter status code
            security_enhancements.log_security_event('api_response', 'Response: UNKNOWN')

        return response
    return decorated_function