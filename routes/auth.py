from flask import Blueprint, request, jsonify
from models import Admin

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"status": "error", "message": "Username dan password wajib diisi!"}), 400

    admin = Admin.query.filter_by(username=username).first()
    
    if admin and admin.check_password(password):
        # Dalam aplikasi enterprise sungguhan, kita biasanya mengembalikan Token JWT di sini.
        # Untuk MVP ini, kita kembalikan status success agar React bisa menyimpan sesinya.
        return jsonify({
            "status": "success", 
            "message": "Login berhasil", 
            "username": admin.username
        })
    else:
        return jsonify({"status": "error", "message": "Username atau password salah!"}), 401