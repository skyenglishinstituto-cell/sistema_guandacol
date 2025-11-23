from app import db
from datetime import datetime

class Area(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120))
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(30), default='empleado')
    area_id = db.Column(db.Integer, db.ForeignKey('area.id'), nullable=True)

class Expediente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(50), unique=True, nullable=False)
    asunto = db.Column(db.String(255))
    area_actual = db.Column(db.Integer, db.ForeignKey('area.id'))
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(30), default='abierto')
