from flask import Flask
from flask_cors import CORS
from extensions import db
from routes.zk_sync import zk_bp
from routes.dashboard import dashboard_bp
from routes.auth import auth_bp

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

CORS(app)
db.init_app(app)

# Register Blueprints
app.register_blueprint(zk_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(auth_bp)


if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Buat tabel jika belum ada
    app.run(debug=True, port=5000)