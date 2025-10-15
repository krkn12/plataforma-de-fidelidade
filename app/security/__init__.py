# Módulos de segurança organizados

from .encryption import DataEncryptor, get_encryptor, encrypt_data, decrypt_data, hash_password, verify_password
from .validation import (
    sanitize_input, validate_email, validate_cpf, validate_cnpj, validate_phone,
    validate_password_strength, format_cpf_display, format_cnpj_display,
    format_phone_display, sanitize_filename
)

# Importações do arquivo security.py original (para compatibilidade)
# Comentado para evitar import circular - funções serão adicionadas diretamente aqui se necessário
# from ..security import encrypt_cnpj, encrypt_cpf, decrypt_cnpj, decrypt_cpf

# Funções de criptografia de documentos (copiadas do security.py original)
def encrypt_cnpj(cnpj: str) -> str:
    """Criptografa CNPJ"""
    from .encryption import get_encryptor
    return get_encryptor().encrypt_data(cnpj)

def decrypt_cnpj(encrypted_cnpj: str) -> str:
    """Descriptografa CNPJ"""
    from .encryption import get_encryptor
    return get_encryptor().decrypt_data(encrypted_cnpj)

def encrypt_cpf(cpf: str) -> str:
    """Criptografa CPF"""
    from .encryption import get_encryptor
    return get_encryptor().encrypt_data(cpf)

def decrypt_cpf(encrypted_cpf: str) -> str:
    """Descriptografa CPF"""
    from .encryption import get_encryptor
    return get_encryptor().decrypt_data(encrypted_cpf)

__all__ = [
    'DataEncryptor',
    'get_encryptor',
    'encrypt_data',
    'decrypt_data',
    'hash_password',
    'verify_password',
    'sanitize_input',
    'validate_email',
    'validate_cpf',
    'validate_cnpj',
    'validate_phone',
    'validate_password_strength',
    'format_cpf_display',
    'format_cnpj_display',
    'format_phone_display',
    'sanitize_filename',
    'encrypt_cnpj',
    'encrypt_cpf',
    'decrypt_cnpj',
    'decrypt_cpf',
]