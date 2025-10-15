"""
Funções auxiliares e utilitários gerais
"""
import os
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

def generate_unique_id(length: int = 8) -> str:
    """Gera ID único alfanumérico"""
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def generate_token(length: int = 12) -> str:
    """Gera token alfanumérico para pontos"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def format_currency(value: float, currency: str = 'BRL') -> str:
    """Formata valor como moeda"""
    return f"R$ {value:,.2f}"

def format_points(points: int) -> str:
    """Formata pontos para exibição"""
    return f"{points:,}"," pontos"

def calculate_percentage(part: float, total: float) -> float:
    """Calcula percentual"""
    if total == 0:
        return 0
    return (part / total) * 100

def get_file_extension(filename: str) -> str:
    """Extrai extensão de arquivo"""
    return os.path.splitext(filename)[1].lower()

def is_image_file(filename: str) -> bool:
    """Verifica se arquivo é imagem"""
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'}
    return get_file_extension(filename) in image_extensions

def generate_filename(original_filename: str, prefix: str = '') -> str:
    """Gera nome único para arquivo"""
    from ..security.validation import sanitize_filename

    timestamp = int(datetime.now().timestamp())
    random_suffix = generate_unique_id(6)
    name, ext = os.path.splitext(original_filename)

    sanitized_name = sanitize_filename(name)
    sanitized_ext = sanitize_filename(ext) or '.bin'

    if prefix:
        return f"{prefix}_{timestamp}_{random_suffix}{sanitized_ext}"

    return f"{sanitized_name}_{timestamp}_{random_suffix}{sanitized_ext}"

def safe_int(value: Any, default: int = 0) -> int:
    """Converte valor para int com segurança"""
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default

def safe_float(value: Any, default: float = 0.0) -> float:
    """Converte valor para float com segurança"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_str(value: Any, default: str = '') -> str:
    """Converte valor para string com segurança"""
    if value is None:
        return default
    return str(value).strip()

def chunk_list(items: list, chunk_size: int) -> list:
    """Divide lista em pedaços menores"""
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]

def get_nested_value(data: Dict, path: str, default: Any = None):
    """Busca valor aninhado em dicionário usando notação de ponto"""
    keys = path.split('.')
    current = data

    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default

    return current

def set_nested_value(data: Dict, path: str, value: Any):
    """Define valor aninhado em dicionário usando notação de ponto"""
    keys = path.split('.')
    current = data

    for i, key in enumerate(keys[:-1]):
        if key not in current:
            current[key] = {}
        current = current[key]

    current[keys[-1]] = value

def format_duration(seconds: int) -> str:
    """Formata duração em segundos para formato legível"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"

def validate_date_range(start_date: datetime, end_date: datetime) -> bool:
    """Valida se range de datas é válido"""
    return start_date < end_date

def get_date_range(days: int) -> tuple[datetime, datetime]:
    """Retorna range de datas (hoje - days até hoje)"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date

def mask_sensitive_data(text: str, visible_chars: int = 4) -> str:
    """Máscara dados sensíveis mostrando apenas alguns caracteres"""
    if not text or len(text) <= visible_chars:
        return text

    return text[:visible_chars] + '*' * (len(text) - visible_chars)

def pluralize(word: str, count: int) -> str:
    """Retorna palavra no plural se necessário"""
    if count == 1:
        return word
    return word + 's'