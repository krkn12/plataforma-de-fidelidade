import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

class DataEncryptor:
    def __init__(self):
        self.secret_key = os.environ.get('ENCRYPTION_SECRET')
        self.salt = os.environ.get('ENCRYPTION_SALT')

        if not self.secret_key or not self.salt:
            raise ValueError(
                "ENCRYPTION_SECRET e ENCRYPTION_SALT devem ser definidos no ambiente. "
                "Consulte .env.example para configurar."
            )

        # Validar comprimento mínimo das chaves
        if len(self.secret_key) < 32:
            raise ValueError("ENCRYPTION_SECRET deve ter pelo menos 32 caracteres")

        if len(self.salt) < 16:
            raise ValueError("ENCRYPTION_SALT deve ter pelo menos 16 caracteres")

        self.salt = self.salt.encode()
        self.fernet = self._create_fernet()

    def _create_fernet(self):
        """Cria instância do Fernet usando PBKDF2 para derivar a chave"""
        # Aumentar iterações para 600.000 (recomendação OWASP)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=600000,  # Aumentado de 100k para 600k
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.secret_key.encode()))
        return Fernet(key)
    
    def encrypt_data(self, data: str) -> str:
        """Criptografa dados sensíveis"""
        if not data:
            return data
        encrypted = self.fernet.encrypt(data.encode())
        return encrypted.decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Descriptografa dados sensíveis"""
        if not encrypted_data:
            return encrypted_data
        try:
            decrypted = self.fernet.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as e:
            # Log do erro para debug
            print(f"Erro ao descriptografar dados: {e}")
            # Se falhar na descriptografia, assume que não estava criptografado (para migração)
            return encrypted_data

# Instância global lazy
_encryptor = None

def get_encryptor():
    """Retorna a instância do encryptor, criando se necessário"""
    global _encryptor
    if _encryptor is None:
        _encryptor = DataEncryptor()
    return _encryptor

# Funções de utilidade
def encrypt_cnpj(cnpj: str) -> str:
    """Criptografa CNPJ"""
    return get_encryptor().encrypt_data(cnpj)

def decrypt_cnpj(encrypted_cnpj: str) -> str:
    """Descriptografa CNPJ"""
    return get_encryptor().decrypt_data(encrypted_cnpj)

def encrypt_cpf(cpf: str) -> str:
    """Criptografa CPF"""
    return get_encryptor().encrypt_data(cpf)

def decrypt_cpf(encrypted_cpf: str) -> str:
    """Descriptografa CPF"""
    return get_encryptor().decrypt_data(encrypted_cpf)

# Validações de documentos
def validate_cnpj(cnpj: str) -> bool:
    """Valida CNPJ usando algoritmo oficial"""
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

def validate_cpf(cpf: str) -> bool:
    """Valida CPF usando algoritmo oficial"""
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