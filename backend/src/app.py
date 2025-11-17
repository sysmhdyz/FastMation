
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime
import os

app = Flask(__name__, static_folder='../frontend')
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, 'fastmation.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Usuario(db.Model):
    usuario_id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    email = db.Column(db.String(150), unique=True)
    password_hash = db.Column(db.String(200))
    rol = db.Column(db.String(20))
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

class Proyecto(db.Model):
    proyecto_id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150))
    descripcion = db.Column(db.Text)
    fecha_inicio = db.Column(db.Date)
    fecha_fin = db.Column(db.Date)
    estado = db.Column(db.String(20))

class Tarea(db.Model):
    tarea_id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200))
    descripcion = db.Column(db.Text)
    estado = db.Column(db.String(20))
    prioridad = db.Column(db.Integer)
    fecha_inicio = db.Column(db.Date)
    fecha_fin = db.Column(db.Date)
    proyecto_id = db.Column(db.Integer, db.ForeignKey('proyecto.proyecto_id'))
    usuario_id_asignado = db.Column(db.Integer, db.ForeignKey('usuario.usuario_id'))

class Asset(db.Model):
    asset_id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(200))
    ruta_storage = db.Column(db.String(300))
    version = db.Column(db.String(50))
    proyecto_id = db.Column(db.Integer, db.ForeignKey('proyecto.proyecto_id'))
    uploader_id = db.Column(db.Integer, db.ForeignKey('usuario.usuario_id'))
    fecha_upload = db.Column(db.DateTime, default=datetime.utcnow)
    comentarios = db.Column(db.Text)

class RenderJob(db.Model):
    job_id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.Integer, db.ForeignKey('asset.asset_id'))
    estado = db.Column(db.String(20))
    nodo_asignado = db.Column(db.String(100))
    tiempo_estimado = db.Column(db.Integer)
    tiempo_real = db.Column(db.Integer)
    fecha_inicio = db.Column(db.DateTime)
    fecha_fin = db.Column(db.DateTime)

class Reporte(db.Model):
    reporte_id = db.Column(db.Integer, primary_key=True)
    proyecto_id = db.Column(db.Integer, db.ForeignKey('proyecto.proyecto_id'))
    tipo = db.Column(db.String(50))
    datos_json = db.Column(db.Text)
    fecha_generacion = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/init-db', methods=['POST'])
def init_db():
    db.create_all()
    return jsonify({"status":"ok","message":"DB initialized"})

@app.route('/health')
def health():
    return jsonify({"status":"ok","time": datetime.utcnow().isoformat()})

@app.route('/api/users', methods=['GET'])
def list_users():
    users = Usuario.query.all()
    out = []
    for u in users:
        out.append({"usuario_id":u.usuario_id,"nombre":u.nombre,"email":u.email,"rol":u.rol})
    return jsonify(out)

@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.json
    u = Usuario(nombre=data.get('nombre'), email=data.get('email'), password_hash=data.get('password', 'pass'), rol=data.get('rol','animator'))
    db.session.add(u); db.session.commit()
    return jsonify({"usuario_id":u.usuario_id, "nombre":u.nombre})

@app.route('/api/projects', methods=['GET'])
def list_projects():
    projs = Proyecto.query.all()
    out = []
    for p in projs:
        out.append({"proyecto_id":p.proyecto_id,"nombre":p.nombre,"estado":p.estado,"fecha_inicio":str(p.fecha_inicio)})
    return jsonify(out)

@app.route('/api/projects', methods=['POST'])
def create_project():
    data = request.json
    p = Proyecto(nombre=data.get('nombre'), descripcion=data.get('descripcion'), fecha_inicio=data.get('fecha_inicio'), fecha_fin=data.get('fecha_fin'), estado=data.get('estado','planning'))
    db.session.add(p); db.session.commit()
    return jsonify({"proyecto_id":p.proyecto_id, "nombre":p.nombre})

@app.route('/api/projects/<int:pid>/tasks', methods=['GET'])
def tasks_for_project(pid):
    tasks = Tarea.query.filter_by(proyecto_id=pid).all()
    out=[]
    for t in tasks:
        out.append({"tarea_id":t.tarea_id,"titulo":t.titulo,"estado":t.estado,"usuario_id_asignado":t.usuario_id_asignado})
    return jsonify(out)

@app.route('/api/projects/<int:pid>/tasks', methods=['POST'])
def create_task(pid):
    data = request.json
    t = Tarea(titulo=data.get('titulo'), descripcion=data.get('descripcion'), estado=data.get('estado','todo'), prioridad=data.get('prioridad',1),
              fecha_inicio=data.get('fecha_inicio'), fecha_fin=data.get('fecha_fin'), proyecto_id=pid, usuario_id_asignado=data.get('usuario_id_asignado'))
    db.session.add(t); db.session.commit()
    return jsonify({"tarea_id":t.tarea_id,"titulo":t.titulo})

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/api/projects/<int:pid>/assets', methods=['POST'])
def upload_asset(pid):
    data = request.json
    nombre = data.get('nombre')
    version = data.get('version','v1')
    uploader_id = data.get('uploader_id')
    ruta = data.get('ruta','/uploads/'+nombre)
    a = Asset(nombre=nombre, ruta_storage=ruta, version=version, proyecto_id=pid, uploader_id=uploader_id)
    db.session.add(a); db.session.commit()
    return jsonify({"asset_id":a.asset_id,"nombre":a.nombre,"ruta":a.ruta_storage})

@app.route('/api/assets', methods=['GET'])
def list_assets():
    assets = Asset.query.all()
    out=[]
    for a in assets:
        out.append({"asset_id":a.asset_id,"nombre":a.nombre,"version":a.version,"proyecto_id":a.proyecto_id})
    return jsonify(out)

@app.route('/api/renderjobs', methods=['POST'])
def create_renderjob():
    data = request.json
    job = RenderJob(asset_id=data.get('asset_id'), estado='queued', nodo_asignado=None, tiempo_estimado=data.get('tiempo_estimado',3600))
    db.session.add(job); db.session.commit()
    return jsonify({"job_id":job.job_id,"estado":job.estado})

@app.route('/api/renderjobs', methods=['GET'])
def list_renderjobs():
    jobs = RenderJob.query.order_by(RenderJob.job_id.desc()).all()
    out=[]
    for j in jobs:
        out.append({"job_id":j.job_id,"asset_id":j.asset_id,"estado":j.estado,"nodo":j.nodo_asignado})
    return jsonify(out)

@app.route('/api/reports/project_summary/<int:pid>', methods=['GET'])
def project_summary(pid):
    total_tasks = Tarea.query.filter_by(proyecto_id=pid).count()
    done_tasks = Tarea.query.filter_by(proyecto_id=pid, estado='done').count()
    total_assets = Asset.query.filter_by(proyecto_id=pid).count()
    data = {"total_tasks": total_tasks, "done_tasks": done_tasks, "total_assets": total_assets}
    r = Reporte(proyecto_id=pid, tipo='summary', datos_json=str(data))
    db.session.add(r); db.session.commit()
    return jsonify(data)

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    frontend_dir = os.path.abspath(os.path.join(BASE_DIR, '..', 'frontend'))
    if path != "" and os.path.exists(os.path.join(frontend_dir, path)):
        return send_from_directory(frontend_dir, path)
    else:
        return send_from_directory(frontend_dir, 'index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
