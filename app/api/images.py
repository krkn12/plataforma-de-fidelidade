"""
API REST para gerenciamento de imagens
"""
import os
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
# image_service será injetado pelo app
from ..models import Role

images_api_bp = Blueprint("images_api", __name__)

@images_api_bp.route("/upload/auction/<int:auction_id>", methods=["POST"])
@login_required
def upload_auction_image(auction_id):
    """Upload de imagem para leilão"""
    try:
        # Verificar se usuário é empresa e dona do leilão
        if current_user.role != Role.company.value:
            return jsonify({'error': 'Apenas empresas podem fazer upload de imagens'}), 403

        auction = current_app.models.Auction.query.filter_by(
            id=auction_id,
            company_id=current_user.company_profile.id
        ).first()

        if not auction:
            return jsonify({'error': 'Leilão não encontrado ou não pertence à sua empresa'}), 404

        # Verificar se foi enviado arquivo
        if 'image' not in request.files:
            return jsonify({'error': 'Nenhum arquivo enviado'}), 400

        file = request.files['image']

        if file.filename == '':
            return jsonify({'error': 'Nome do arquivo vazio'}), 400

        # Processar imagem
        image_data = current_app.image_service.upload_auction_image(file, auction_id)

        # Atualizar leilão com caminho da imagem
        auction.image_path = image_data['original_path']
        current_app.db.session.commit()

        return jsonify({
            'message': 'Imagem enviada com sucesso',
            'image': {
                'id': image_data['id'],
                'filename': image_data['filename'],
                'original_url': image_service.get_image_url(image_data['original_path']),
                'thumbnails': {
                    size_name: current_app.image_service.get_image_url(path, size_name)
                    for size_name, path in image_data['thumbnails'].items()
                },
                'width': image_data['width'],
                'height': image_data['height'],
                'file_size': image_data['file_size']
            }
        }), 201

    except Exception as e:
        current_app.db.session.rollback()
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/<image_id>", methods=["GET"])
def get_image(image_id):
    """Obtém informações de uma imagem"""
    try:
        # Buscar imagem no banco (simplificado - implementar modelo Image se necessário)
        # Por enquanto, buscar por auction_id
        auction = current_app.models.Auction.query.filter_by(id=image_id).first()

        if not auction or not auction.image_path:
            return jsonify({'error': 'Imagem não encontrada'}), 404

        image_info = image_service.get_image_info(auction.image_path)

        return jsonify({
            'image': {
                'id': image_id,
                'auction_id': auction.id,
                'path': image_info['path'],
                'size': image_info['size'],
                'width': image_info['width'],
                'height': image_info['height'],
                'format': image_info['format'],
                'exists': image_info['exists'],
                'url': image_service.get_image_url(image_info['path']),
                'thumbnails': {
                    size: image_service.get_image_url(image_info['path'], size)
                    for size in image_service.THUMBNAIL_SIZES.keys()
                }
            }
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/<image_id>/thumbnail/<size>", methods=["GET"])
def get_thumbnail(image_id, size):
    """Obtém thumbnail de uma imagem"""
    try:
        if size not in image_service.THUMBNAIL_SIZES:
            return jsonify({'error': 'Tamanho de thumbnail inválido'}), 400

        # Buscar imagem no banco
        auction = current_app.models.Auction.query.filter_by(id=image_id).first()

        if not auction or not auction.image_path:
            return jsonify({'error': 'Imagem não encontrada'}), 404

        # Construir caminho do thumbnail
        original_path = auction.image_path
        path_parts = original_path.split('/')
        if 'originals' in path_parts:
            idx = path_parts.index('originals')
            name = path_parts[-1]
            thumb_path = f"uploads/thumbnails/{size}/{name}"

            full_path = os.path.join(current_app.root_path, thumb_path)

            if os.path.exists(full_path):
                return send_file(full_path)

        return jsonify({'error': 'Thumbnail não encontrado'}), 404

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/<image_id>", methods=["DELETE"])
@login_required
def delete_image(image_id):
    """Remove uma imagem"""
    try:
        # Verificar se usuário é empresa e dona do leilão
        if current_user.role != Role.company.value:
            return jsonify({'error': 'Apenas empresas podem remover imagens'}), 403

        auction = current_app.models.Auction.query.filter_by(
            id=image_id,
            company_id=current_user.company_profile.id
        ).first()

        if not auction or not auction.image_path:
            return jsonify({'error': 'Imagem não encontrada ou não pertence à sua empresa'}), 404

        # Remover imagem
        success = current_app.image_service.delete_image(auction.image_path)

        if success:
            # Remover referência do banco
            auction.image_path = None
            current_app.db.session.commit()

            return jsonify({'message': 'Imagem removida com sucesso'}), 200
        else:
            return jsonify({'error': 'Erro ao remover arquivo'}), 500

    except Exception as e:
        current_app.db.session.rollback()
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/sizes", methods=["GET"])
def get_thumbnail_sizes():
    """Retorna tamanhos disponíveis de thumbnail"""
    return jsonify({
        'sizes': {
            name: {'width': size[0], 'height': size[1]}
            for name, size in image_service.THUMBNAIL_SIZES.items()
        }
    }), 200

@images_api_bp.route("/cleanup", methods=["POST"])
@login_required
def cleanup_unused_images():
    """Remove imagens não utilizadas (apenas admin)"""
    try:
        if current_user.role != Role.admin.value:
            return jsonify({'error': 'Apenas administradores podem fazer limpeza'}), 403

        days_old = request.args.get('days_old', 30, type=int)
        removed_count = current_app.image_service.cleanup_unused_images(days_old)

        return jsonify({
            'message': f'Limpeza concluída. {removed_count} imagens removidas.'
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/batch-process", methods=["POST"])
@login_required
def batch_process_images():
    """Processa múltiplas imagens em lote (apenas admin)"""
    try:
        if current_user.role != Role.admin.value:
            return jsonify({'error': 'Apenas administradores podem processar em lote'}), 403

        data = request.get_json()
        if not data or 'image_paths' not in data:
            return jsonify({'error': 'image_paths é obrigatório'}), 400

        operation = data.get('operation', 'optimize')
        results = current_app.image_service.batch_process_images(data['image_paths'], operation)

        return jsonify({
            'message': f'Processamento em lote concluído',
            'results': results
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@images_api_bp.route("/validate", methods=["POST"])
def validate_image():
    """Valida imagem sem fazer upload"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'Nenhum arquivo enviado'}), 400

        file = request.files['image']

        if file.filename == '':
            return jsonify({'error': 'Nome do arquivo vazio'}), 400

        # Validar imagem
        image_info = current_app.image_service.validate_image(file)

        return jsonify({
            'valid': True,
            'image_info': image_info
        }), 200

    except Exception as e:
        return jsonify({
            'valid': False,
            'error': str(e)
        }), 400