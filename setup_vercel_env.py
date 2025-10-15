#!/usr/bin/env python3
"""
Script para configurar variáveis de ambiente no Vercel automaticamente
"""
import subprocess
import sys

# Variáveis do .env
env_vars = {
    'FLASK_ENV': 'production',
    'SECRET_KEY': 'your-super-secret-key-here-change-this-in-production-123456789',
    'ENCRYPTION_SECRET': '1234567890123456789012345678901234567890123456789012345678901234',
    'ENCRYPTION_SALT': '1234567890123456',
    'QR_CODE_SECRET': 'qr-code-secret-key-change-in-production-12345678901234567890',
    'RATE_LIMIT_PER_MINUTE': '60',
    'RATE_LIMIT_AUTH_PER_MINUTE': '5',
    'SECURITY_HEADERS_ENABLED': 'true',
    'ADMIN_EMAIL': 'admin@gmail.com',
    'ADMIN_PASSWORD': '32588589'
}

def run_command(cmd):
    """Executa comando e retorna resultado"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def setup_env_vars():
    """Configura todas as variáveis de ambiente"""
    print("🚀 Configurando variáveis de ambiente no Vercel...")

    for key, value in env_vars.items():
        print(f"📝 Configurando {key}...")

        # Comando para adicionar variável
        cmd = f'vercel env add {key} production'
        success, stdout, stderr = run_command(cmd)

        if not success:
            print(f"❌ Erro ao configurar {key}: {stderr}")
            return False
        else:
            print(f"✅ {key} configurada com sucesso")

    print("🎉 Todas as variáveis foram configuradas!")
    return True

if __name__ == "__main__":
    success = setup_env_vars()
    sys.exit(0 if success else 1)