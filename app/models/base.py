from datetime import datetime

# Importação adiada para evitar circular import
def _get_db():
    from . import db
    return db

class BaseModel:
    """Modelo base com campos comuns"""

    __abstract__ = True

    id = _get_db().Column(_get_db().Integer, primary_key=True)
    created_at = _get_db().Column(_get_db().DateTime, default=datetime.utcnow)
    updated_at = _get_db().Column(_get_db().DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def save(self):
        """Salva o modelo no banco"""
        db = _get_db()
        db.session.add(self)
        db.session.commit()
        return self

    def update(self, **kwargs):
        """Atualiza campos do modelo"""
        db = _get_db()
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return self

    def delete(self):
        """Remove o modelo do banco"""
        db = _get_db()
        db.session.delete(self)
        db.session.commit()
        return self

    @classmethod
    def get_by_id(cls, id):
        """Busca modelo por ID"""
        db = _get_db()
        return cls.query.get(id)

    @classmethod
    def get_all(cls):
        """Busca todos os registros"""
        db = _get_db()
        return cls.query.all()

    def to_dict(self):
        """Converte modelo para dicionário"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                result[column.name] = value.isoformat()
            else:
                result[column.name] = value
        return result