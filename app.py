import os
from flask import Flask, render_template, redirect, request, url_for, flash, send_from_directory, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY','cambiar_por_una_clave_segura')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'guandacol.db')
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

ALLOWED_EXT = {'pdf','png','jpg','jpeg','gif'}

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# -----------------------
# MODELOS
# -----------------------
class Area(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)

    def __repr__(self):
        return f'<Area {self.nombre}>'

class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120))
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(30), default='empleado')  # admin / empleado
    area_id = db.Column(db.Integer, db.ForeignKey('area.id'), nullable=True)

    @property
    def password(self):
        raise AttributeError('password not readable')

    @password.setter
    def password(self, plain):
        self.password_hash = generate_password_hash(plain)

    def check_password(self, plain):
        return check_password_hash(self.password_hash, plain)

class Expediente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(50), unique=True, nullable=False)
    asunto = db.Column(db.String(255))
    area_actual = db.Column(db.Integer, db.ForeignKey('area.id'))
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(30), default='abierto')

class Movimiento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expediente_id = db.Column(db.Integer, db.ForeignKey('expediente.id'), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    area_origen = db.Column(db.Integer, db.ForeignKey('area.id'), nullable=True)
    area_destino = db.Column(db.Integer, db.ForeignKey('area.id'), nullable=True)
    descripcion = db.Column(db.Text)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)

class Archivo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expediente_id = db.Column(db.Integer, db.ForeignKey('expediente.id'), nullable=False)
    nombre_archivo = db.Column(db.String(255))
    ruta = db.Column(db.String(255))
    mime_type = db.Column(db.String(100))
    fecha_subida = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

# -----------------------
# UTILidades
# -----------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXT

# -----------------------
# RUTAS
# -----------------------
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = Usuario.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Credenciales inválidas','danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    expedientes = Expediente.query.order_by(Expediente.fecha_creacion.desc()).all()
    return render_template('dashboard.html', expedientes=expedientes)

# Areas CRUD
@app.route('/areas')
@login_required
def areas_list():
    areas = Area.query.all()
    return render_template('areas_list.html', areas=areas)

@app.route('/areas/nuevo', methods=['GET','POST'])
@login_required
def areas_nuevo():
    if current_user.rol != 'admin':
        abort(403)
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        if nombre:
            a = Area(nombre=nombre)
            db.session.add(a)
            db.session.commit()
            flash('Área creada','success')
            return redirect(url_for('areas_list'))
    return render_template('areas_form.html')

@app.route('/areas/editar/<int:area_id>', methods=['GET','POST'])
@login_required
def areas_editar(area_id):
    if current_user.rol != 'admin':
        abort(403)
    area = Area.query.get_or_404(area_id)
    if request.method == 'POST':
        area.nombre = request.form.get('nombre')
        db.session.commit()
        flash('Área actualizada','success')
        return redirect(url_for('areas_list'))
    return render_template('areas_form.html', area=area)

@app.route('/areas/eliminar/<int:area_id>', methods=['POST'])
@login_required
def areas_eliminar(area_id):
    if current_user.rol != 'admin':
        abort(403)
    area = Area.query.get_or_404(area_id)
    db.session.delete(area)
    db.session.commit()
    flash('Área eliminada','success')
    return redirect(url_for('areas_list'))

# Expedientes
@app.route('/expediente/nuevo', methods=['GET','POST'])
@login_required
def expediente_nuevo():
    if request.method == 'POST':
        numero = request.form.get('numero')
        asunto = request.form.get('asunto')
        area = request.form.get('area')
        e = Expediente(numero=numero, asunto=asunto, area_actual=area)
        db.session.add(e)
        db.session.commit()
        flash('Expediente creado','success')
        return redirect(url_for('dashboard'))
    areas = Area.query.all()
    return render_template('expediente_form.html', areas=areas)

@app.route('/expediente/<int:exp_id>', methods=['GET','POST'])
@login_required
def expediente_ver(exp_id):
    exp = Expediente.query.get_or_404(exp_id)
    movimientos = Movimiento.query.filter_by(expediente_id=exp_id).order_by(Movimiento.fecha_hora.desc()).all()
    archivos = Archivo.query.filter_by(expediente_id=exp_id).all()
    areas = Area.query.all()
    if request.method == 'POST':
        # derivar expediente
        destino = request.form.get('destino')
        descripcion = request.form.get('descripcion')
        mov = Movimiento(expediente_id=exp.id, usuario_id=current_user.id,
                          area_origen=exp.area_actual, area_destino=destino,
                          descripcion=descripcion)
        exp.area_actual = destino
        db.session.add(mov)
        db.session.commit()
        flash('Expediente derivado','success')
        return redirect(url_for('expediente_ver', exp_id=exp.id))
    return render_template('expediente_view.html', exp=exp, movimientos=movimientos, archivos=archivos, areas=areas)

# File upload
@app.route('/expediente/<int:exp_id>/upload', methods=['POST'])
@login_required
def expediente_upload(exp_id):
    exp = Expediente.query.get_or_404(exp_id)
    if 'file' not in request.files:
        flash('No file part','danger')
        return redirect(url_for('expediente_ver', exp_id=exp.id))
    file = request.files['file']
    if file.filename == '':
        flash('No selected file','danger')
        return redirect(url_for('expediente_ver', exp_id=exp.id))
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        ar = Archivo(expediente_id=exp.id, nombre_archivo=filename, ruta=save_path, mime_type=file.mimetype)
        db.session.add(ar)
        db.session.commit()
        flash('Archivo subido','success')
    else:
        flash('Tipo de archivo no permitido','danger')
    return redirect(url_for('expediente_ver', exp_id=exp.id))

@app.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Reports (PDF simple)
@app.route('/report/expedientes.pdf')
@login_required
def report_expedientes():
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    p.setFont('Helvetica', 12)
    y = 800
    p.drawString(50, y, 'Reporte de Expedientes - Delegación Guandacol')
    y -= 30
    expedientes = Expediente.query.order_by(Expediente.fecha_creacion.desc()).all()
    for e in expedientes:
        line = f'Nº {e.numero} | {e.asunto} | Área: {e.area_actual} | Estado: {e.estado}'
        p.drawString(50, y, line[:100])
        y -= 20
        if y < 50:
            p.showPage()
            y = 800
    p.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name='expedientes_report.pdf', mimetype='application/pdf')

from flask import send_file

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # create default admin if not exists
        if not Usuario.query.filter_by(email='admin@guandacol.local').first():
            admin = Usuario(nombre='Admin', email='admin@guandacol.local', rol='admin')
            admin.password = 'admin123'  # CHANGE AFTER FIRST LOGIN
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)
