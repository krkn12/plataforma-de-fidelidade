#!/usr/bin/env python3
"""
Arquivo principal para deploy no Vercel
Converte a aplicação Flask para funcionar em ambiente serverless
"""
import os
from app import create_app

# Criar aplicação Flask
app = create_app()

# Configurações específicas para Vercel
if os.environ.get('VERCEL'):
    # Em produção (Vercel), usar configurações de produção
    app.config.update(
        FLASK_ENV='production',
        TESTING=False,
        SECRET_KEY=os.environ.get('SECRET_KEY', 'fallback-secret-key'),
    )

# Handler principal para Vercel
def handler(environ, start_response):
    """Handler WSGI para Vercel"""
    return app(environ, start_response)

# Para desenvolvimento local
if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))