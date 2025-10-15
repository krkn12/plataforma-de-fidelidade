"""
Módulo de criptografia para dados sensíveis
"""
import os
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from base64 import urlsafe_b64encode, urlsafe_b64decode

class DataEncryptor:
    """
    Classe para criptografia e descriptografia de dados sensíveis
    Usa PBKDF2 com 100.000 iterações para derivar chave de criptografia
    """

    def __init__(self):
        self.encryption_secret = os.environ.get('ENCRYPTION_SECRET')
        self.encryption_salt = os.environ.get('ENCRYPTION_SALT')

        if not self.encryption_secret or not self.encryption_salt:
            raise ValueError("ENCRYPTION_SECRET e ENCRYPTION_SALT são obrigatórios")

        # Deriva chave usando PBKDF2
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.encryption_salt.encode(),
            iterations=100000,
        )
        key = urlsafe_b64encode(kdf.derive(self.encryption_secret.encode()))
        self.fernet = Fernet(key)

    def encrypt(self, data: str) -> str:
        """Criptografa dados sensíveis"""
        if not isinstance(data, str):
            data = str(data)
        return self.fernet.encrypt(data.encode()).decode()

    def decrypt(self, encrypted_data: str) -> str:
        """Descriptografa dados sensíveis"""
        try:
            return self.fernet.decrypt(encrypted_data.encode()).decode()
        except Exception as e:
            raise ValueError(f"Erro ao descriptografar dados: {str(e)}")

# Instância global do encriptador
_encryptor = None

def get_encryptor() -> DataEncryptor:
    """Retorna instância do encriptador"""
    global _encryptor
    if _encryptor is None:
        _encryptor = DataEncryptor()
    return _encryptor

def encrypt_data(data: str) -> str:
    """Função auxiliar para criptografar dados"""
    return get_encryptor().encrypt(data)

def decrypt_data(encrypted_data: str) -> str:
    """Função auxiliar para descriptografar dados"""
    return get_encryptor().decrypt(encrypted_data)

def hash_password(password: str) -> str:
    """Gera hash de senha usando SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verifica se a senha corresponde ao hash"""
    return hash_password(password) == hashed