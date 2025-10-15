"""
Módulo de validações de segurança e sanitização de dados
"""

import re
from typing import Optional

def sanitize_input(text: str, max_length: int = 1000) -> str:
    """Sanitiza entrada de texto removendo caracteres potencialmente perigosos"""
    if not text:
        return ""

    # Remove caracteres de controle e limita tamanho
    sanitized = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]', '', text)
    return sanitized[:max_length].strip()

def validate_email(email: str) -> bool:
    """Valida formato de email"""
    if not email or len(email) > 254:
        return False

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))

def validate_cpf(cpf: str) -> bool:
    """
    Valida CPF usando algoritmo oficial
    Remove caracteres não numéricos automaticamente
    """
    if not cpf:
        return False

    # Remove caracteres não numéricos
    cpf = re.sub(r'\D', '', cpf)

    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    # Calcula primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digito1 = (soma * 10) % 11
    if digito1 == 10:
        digito1 = 0

    # Calcula segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digito2 = (soma * 10) % 11
    if digito2 == 10:
        digito2 = 0

    return int(cpf[9]) == digito1 and int(cpf[10]) == digito2

def validate_cnpj(cnpj: str) -> bool:
    """
    Valida CNPJ usando algoritmo oficial
    Remove caracteres não numéricos automaticamente
    """
    if not cnpj:
        return False

    # Remove caracteres não numéricos
    cnpj = re.sub(r'\D', '', cnpj)

    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False

    # Calcula primeiro dígito verificador
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(cnpj[i]) * pesos[i] for i in range(12))
    digito1 = soma % 11
    if digito1 < 2:
        digito1 = 0
    else:
        digito1 = 11 - digito1

    # Calcula segundo dígito verificador
    pesos.insert(0, 6)
    soma = sum(int(cnpj[i]) * pesos[i] for i in range(13))
    digito2 = soma % 11
    if digito2 < 2:
        digito2 = 0
    else:
        digito2 = 11 - digito2

    return int(cnpj[12]) == digito1 and int(cnpj[13]) == digito2

def validate_phone(phone: str) -> bool:
    """Valida formato de telefone brasileiro"""
    if not phone:
        return False

    # Remove caracteres não numéricos
    phone = re.sub(r'\D', '', phone)

    # Aceita celular (11 dígitos) ou fixo (10 dígitos)
    return len(phone) in [10, 11] and phone not in ['0' * len(phone)]

def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Valida força da senha
    Retorna (válido, mensagem de erro)
    """
    if not password:
        return False, "Senha é obrigatória"

    if len(password) < 8:
        return False, "Senha deve ter pelo menos 8 caracteres"

    if len(password) > 128:
        return False, "Senha deve ter no máximo 128 caracteres"

    # Verifica se tem pelo menos uma letra minúscula
    if not re.search(r'[a-z]', password):
        return False, "Senha deve conter pelo menos uma letra minúscula"

    # Verifica se tem pelo menos uma letra maiúscula
    if not re.search(r'[A-Z]', password):
        return False, "Senha deve conter pelo menos uma letra maiúscula"

    # Verifica se tem pelo menos um dígito
    if not re.search(r'\d', password):
        return False, "Senha deve conter pelo menos um número"

    # Verifica se tem pelo menos um caractere especial
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Senha deve conter pelo menos um caractere especial"

    return True, "Senha válida"

def format_cpf_display(cpf: str) -> str:
    """Formata CPF para exibição"""
    cpf = re.sub(r'\D', '', cpf)
    if len(cpf) == 11:
        return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    return cpf

def format_cnpj_display(cnpj: str) -> str:
    """Formata CNPJ para exibição"""
    cnpj = re.sub(r'\D', '', cnpj)
    if len(cnpj) == 14:
        return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    return cnpj

def format_phone_display(phone: str) -> str:
    """Formata telefone para exibição"""
    phone = re.sub(r'\D', '', phone)
    if len(phone) == 11:
        return f"({phone[:2]}) {phone[2:7]}-{phone[7:]}"
    elif len(phone) == 10:
        return f"({phone[:2]}) {phone[2:6]}-{phone[6:]}"
    return phone

def sanitize_filename(filename: str) -> str:
    """Sanitiza nome de arquivo removendo caracteres inválidos"""
    if not filename:
        return "file"

    # Remove caracteres inválidos para nomes de arquivo
    sanitized = re.sub(r'[<>:"/\\|?*]', '', filename)
    sanitized = sanitized.strip()

    # Remove pontos do início e fim
    sanitized = sanitized.strip('.')

    # Limita tamanho
    if len(sanitized) > 100:
        name, ext = sanitized.rsplit('.', 1) if '.' in sanitized else (sanitized, '')
        sanitized = name[:96] + ('.' + ext if ext else '')

    return sanitized or "file"