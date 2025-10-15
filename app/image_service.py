"""
Serviço avançado de gerenciamento de imagens
Suporte para upload, processamento, otimização e múltiplos formatos
"""
import os
import uuid
import secrets
from datetime import datetime, timedelta
from PIL import Image, ImageOps
from flask import current_app, url_for, abort
# import magic  # Desabilitado por problemas de dependências do sistema
from werkzeug.utils import secure_filename
from . import db
from .models import Auction


class ImageService:
    """Serviço completo para gerenciamento de imagens"""

    # Tamanhos de thumbnail disponíveis
    THUMBNAIL_SIZES = {
        'xs': (64, 64),      # Extra small
        'sm': (128, 128),    # Small
        'md': (256, 256),    # Medium
        'lg': (512, 512),    # Large
        'xl': (1024, 1024),  # Extra large
    }

    # Qualidade de compressão por formato
    QUALITY_SETTINGS = {
        'jpeg': 85,
        'jpg': 85,
        'png': 9,  # PNG usa compressão 1-9 (9 = sem compressão)
        'webp': 80,
    }

    # Tipos MIME permitidos
    ALLOWED_MIME_TYPES = {
        'image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'image/gif'
    }

    # Tamanho máximo de arquivo (5MB)
    MAX_FILE_SIZE = 5 * 1024 * 1024

    def __init__(self):
        self.upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        self.static_folder = os.path.join(current_app.static_folder, 'images')

        # Criar diretórios se não existirem
        for folder in [self.upload_folder, self.static_folder]:
            if not os.path.exists(folder):
                os.makedirs(folder, exist_ok=True)

    def validate_image(self, file) -> dict:
        """
        Valida arquivo de imagem

        Args:
            file: Arquivo enviado

        Returns:
            dict: Informações da validação

        Raises:
            Exception: Se imagem for inválida
        """
        if not file:
            abort(400, "Arquivo não enviado")

        # Verificar tamanho do arquivo
        file.seek(0, 2)  # Ir para o final
        file_size = file.tell()
        file.seek(0)  # Voltar ao início

        if file_size > self.MAX_FILE_SIZE:
            abort(400, f"Arquivo muito grande. Máximo: {self.MAX_FILE_SIZE / (1024*1024):.1f}MB")

        if file_size == 0:
            abort(400, "Arquivo vazio")

        # Verificar extensão do arquivo (alternativa ao magic)
        filename = getattr(file, 'filename', '')
        if not filename:
            abort(400, "Nome do arquivo não fornecido")

        ext = os.path.splitext(filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
            abort(400, f"Extensão de arquivo não permitida: {ext}")

        # Mapear extensão para tipo MIME
        mime_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif'
        }
        mime_type = mime_map.get(ext, 'application/octet-stream')

        if mime_type not in self.ALLOWED_MIME_TYPES:
            abort(400, f"Tipo de arquivo não permitido: {mime_type}")

        # Verificar se é realmente uma imagem
        try:
            with Image.open(file) as img:
                img.verify()
                file.seek(0)  # Reset file pointer

                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'mime_type': mime_type,
                    'file_size': file_size
                }
        except Exception as e:
            abort(400, f"Arquivo não é uma imagem válida: {str(e)}")

    def generate_filename(self, original_filename: str, format: str = None) -> str:
        """
        Gera nome único para arquivo

        Args:
            original_filename: Nome original do arquivo
            format: Formato desejado (opcional)

        Returns:
            str: Nome único do arquivo
        """
        # Gerar ID único
        unique_id = str(uuid.uuid4())

        # Obter extensão
        if format:
            ext = format.lower()
        else:
            ext = os.path.splitext(original_filename)[1].lstrip('.').lower() or 'jpg'

        # Garantir extensão válida
        if ext not in ['jpg', 'jpeg', 'png', 'webp']:
            ext = 'jpg'

        return f"{unique_id}.{ext}"

    def save_original(self, file, filename: str) -> str:
        """
        Salva imagem original

        Args:
            file: Arquivo enviado
            filename: Nome do arquivo

        Returns:
            str: Caminho relativo do arquivo salvo
        """
        filepath = os.path.join(self.upload_folder, 'originals', filename)

        # Criar subdiretório se necessário
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        # Salvar arquivo
        file.save(filepath)

        # Retornar caminho relativo
        return os.path.relpath(filepath, current_app.root_path)

    def create_thumbnails(self, original_path: str, filename: str) -> dict:
        """
        Cria thumbnails em vários tamanhos

        Args:
            original_path: Caminho da imagem original
            filename: Nome base do arquivo

        Returns:
            dict: Dicionário com caminhos dos thumbnails
        """
        full_path = os.path.join(current_app.root_path, original_path)
        thumbnails = {}

        try:
            with Image.open(full_path) as img:
                # Converter para RGB se necessário (para JPEG)
                if img.mode in ('RGBA', 'LA', 'P'):
                    # Manter transparência para PNG
                    if img.mode == 'RGBA':
                        # Criar background branco para thumbnails
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1])  # Usar canal alpha como máscara
                        img = background
                    else:
                        img = img.convert('RGB')

                # Criar thumbnails para cada tamanho
                for size_name, size in self.THUMBNAIL_SIZES.items():
                    # Redimensionar mantendo proporção
                    img.thumbnail(size, Image.Resampling.LANCZOS)

                    # Criar diretório se necessário
                    thumb_dir = os.path.join(self.upload_folder, 'thumbnails', size_name)
                    os.makedirs(thumb_dir, exist_ok=True)

                    # Nome do arquivo thumbnail
                    name, ext = os.path.splitext(filename)
                    thumb_filename = f"{name}_{size_name}.{ext or 'jpg'}"
                    thumb_path = os.path.join(thumb_dir, thumb_filename)

                    # Salvar com qualidade otimizada
                    format = 'JPEG' if ext.lower() in ['.jpg', '.jpeg'] else 'PNG'
                    quality = self.QUALITY_SETTINGS.get(format.lower(), 85)

                    if format == 'JPEG':
                        img.save(thumb_path, format, quality=quality, optimize=True)
                    else:
                        img.save(thumb_path, format)

                    # Caminho relativo
                    rel_path = os.path.relpath(thumb_path, current_app.root_path)
                    thumbnails[size_name] = rel_path

        except Exception as e:
            current_app.logger.error(f"Erro ao criar thumbnails: {e}")
            # Não falhar completamente se thumbnails não puderem ser criados

        return thumbnails

    def upload_auction_image(self, file, auction_id: int) -> dict:
        """
        Upload e processamento de imagem para leilão

        Args:
            file: Arquivo enviado
            auction_id: ID do leilão

        Returns:
            dict: Informações da imagem processada
        """
        # Validar imagem
        image_info = self.validate_image(file)

        # Gerar nome único
        filename = self.generate_filename(
            getattr(file, 'filename', 'auction_image.jpg'),
            image_info['format']
        )

        # Salvar original
        original_path = self.save_original(file, filename)

        # Criar thumbnails
        thumbnails = self.create_thumbnails(original_path, filename)

        # Informações completas da imagem
        image_data = {
            'id': str(uuid.uuid4()),
            'auction_id': auction_id,
            'original_filename': secure_filename(getattr(file, 'filename', 'auction_image.jpg')),
            'filename': filename,
            'original_path': original_path,
            'thumbnails': thumbnails,
            'file_size': image_info['file_size'],
            'width': image_info['width'],
            'height': image_info['height'],
            'format': image_info['format'],
            'mime_type': image_info['mime_type'],
            'uploaded_at': datetime.utcnow(),
            'processing_time': datetime.utcnow()  # Para medição futura
        }

        return image_data

    def get_image_url(self, image_path: str, size: str = None) -> str:
        """
        Gera URL para imagem

        Args:
            image_path: Caminho relativo da imagem
            size: Tamanho do thumbnail (opcional)

        Returns:
            str: URL completa da imagem
        """
        if size and size in self.THUMBNAIL_SIZES:
            # Para thumbnails, construir caminho
            path_parts = image_path.split('/')
            if 'originals' in path_parts:
                idx = path_parts.index('originals')
                name = path_parts[-1]
                thumb_path = f"/static/images/thumbnails/{size}/{name}"
                return thumb_path

        return url_for('static', filename=image_path.replace('uploads/', 'images/'))

    def delete_image(self, image_path: str) -> bool:
        """
        Remove imagem e todos os seus thumbnails

        Args:
            image_path: Caminho relativo da imagem

        Returns:
            bool: True se removido com sucesso
        """
        try:
            full_path = os.path.join(current_app.root_path, image_path)

            # Remover arquivo original se existir
            if os.path.exists(full_path):
                os.remove(full_path)

            # Remover thumbnails
            for size_name in self.THUMBNAIL_SIZES.keys():
                thumb_path = full_path.replace('/originals/', f'/thumbnails/{size_name}/')
                if os.path.exists(thumb_path):
                    os.remove(thumb_path)

            return True

        except Exception as e:
            current_app.logger.error(f"Erro ao remover imagem {image_path}: {e}")
            return False

    def cleanup_unused_images(self, days_old: int = 30) -> int:
        """
        Remove imagens não utilizadas há muitos dias

        Args:
            days_old: Dias para considerar imagem como velha

        Returns:
            int: Número de imagens removidas
        """
        removed_count = 0
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        try:
            # Listar arquivos no diretório de uploads
            for root, dirs, files in os.walk(self.upload_folder):
                for file in files:
                    filepath = os.path.join(root, file)

                    # Verificar data de modificação
                    if os.path.getmtime(filepath) < cutoff_date.timestamp():
                        # Verificar se imagem está sendo usada
                        rel_path = os.path.relpath(filepath, current_app.root_path)

                        # Verificar no banco de dados se está sendo usada
                        if not self.is_image_in_use(rel_path):
                            os.remove(filepath)
                            removed_count += 1

        except Exception as e:
            current_app.logger.error(f"Erro na limpeza de imagens: {e}")

        return removed_count

    def is_image_in_use(self, image_path: str) -> bool:
        """
        Verifica se imagem está sendo usada

        Args:
            image_path: Caminho relativo da imagem

        Returns:
            bool: True se estiver em uso
        """
        # Verificar se está associada a algum leilão
        auctions_with_image = Auction.query.filter(
            Auction.image_path == image_path
        ).count()

        return auctions_with_image > 0

    def optimize_image(self, input_path: str, output_path: str, quality: int = None) -> bool:
        """
        Otimiza imagem para web

        Args:
            input_path: Caminho da imagem de entrada
            output_path: Caminho da imagem de saída
            quality: Qualidade (0-100)

        Returns:
            bool: True se otimizado com sucesso
        """
        try:
            with Image.open(input_path) as img:
                # Usar qualidade padrão se não especificada
                if quality is None:
                    format = img.format.lower() if img.format else 'jpeg'
                    quality = self.QUALITY_SETTINGS.get(format, 85)

                # Converter para RGB se necessário
                if img.mode in ('RGBA', 'LA', 'P'):
                    if img.mode == 'RGBA':
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1])
                        img = background
                    else:
                        img = img.convert('RGB')

                # Salvar com otimização
                if img.format in ['JPEG', 'JPG']:
                    img.save(output_path, 'JPEG', quality=quality, optimize=True)
                elif img.format == 'PNG':
                    img.save(output_path, 'PNG', compress_level=9)
                else:
                    img.save(output_path)

                return True

        except Exception as e:
            current_app.logger.error(f"Erro ao otimizar imagem: {e}")
            return False

    def get_image_info(self, image_path: str) -> dict:
        """
        Obtém informações detalhadas de uma imagem

        Args:
            image_path: Caminho relativo da imagem

        Returns:
            dict: Informações da imagem
        """
        full_path = os.path.join(current_app.root_path, image_path)

        try:
            with Image.open(full_path) as img:
                stat = os.stat(full_path)

                return {
                    'path': image_path,
                    'size': stat.st_size,
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'created': datetime.fromtimestamp(stat.st_ctime),
                    'modified': datetime.fromtimestamp(stat.st_mtime),
                    'exists': True
                }
        except Exception as e:
            return {
                'path': image_path,
                'error': str(e),
                'exists': False
            }

    def batch_process_images(self, image_paths: list, operation: str = 'optimize') -> dict:
        """
        Processa múltiplas imagens em lote

        Args:
            image_paths: Lista de caminhos das imagens
            operation: Operação a realizar ('optimize', 'resize', etc.)

        Returns:
            dict: Resultado do processamento em lote
        """
        results = {
            'processed': 0,
            'failed': 0,
            'errors': []
        }

        for image_path in image_paths:
            try:
                if operation == 'optimize':
                    output_path = image_path.replace('originals', 'optimized')
                    os.makedirs(os.path.dirname(output_path), exist_ok=True)

                    if self.optimize_image(image_path, output_path):
                        results['processed'] += 1
                    else:
                        results['failed'] += 1
                        results['errors'].append(f"Falha ao otimizar {image_path}")

                # Outras operações podem ser adicionadas aqui

            except Exception as e:
                results['failed'] += 1
                results['errors'].append(f"Erro em {image_path}: {str(e)}")

        return results


def init_image_service(app):
    """Inicializa serviço de imagens na aplicação"""
    # Configurações específicas da aplicação
    app.config.setdefault('UPLOAD_FOLDER', 'uploads')
    app.config.setdefault('MAX_CONTENT_LENGTH', 5 * 1024 * 1024)  # 5MB

    # Criar instância do serviço com contexto da aplicação
    image_service = ImageService()
    image_service.upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')

    return image_service