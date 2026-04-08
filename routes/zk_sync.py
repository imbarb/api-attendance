from flask import Blueprint, jsonify, request
from zk import ZK
from models import Employee, Attendance
from extensions import db
from datetime import datetime

zk_bp = Blueprint('zk_bp', __name__)

# Sesuaikan dengan IP Mesin Anda
ZK_IP = '10.3.142.64' 
ZK_PORT = 4370

@zk_bp.route('/api/sync', methods=['POST'])
def sync_data():
    data = request.json or {}
    start_str = data.get('start_date')
    end_str = data.get('end_date')

    start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else None
    end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else None

    zk = ZK(ZK_IP, port=ZK_PORT, timeout=60, password=0, force_udp=False, ommit_ping=False)
    conn = None
    try:
        conn = zk.connect()
        conn.disable_device()
        
        # [PERBAIKAN BUG]: Konversi semua UID dari database ke String (Teks)
        local_employees = Employee.query.all()
        valid_uids = set(str(emp.uid) for emp in local_employees)

        attendances = conn.get_attendance()
        synced_count = 0 

        # [PERBAIKAN BUG]: Konversi juga UID di existing_set ke String
        existing_logs = db.session.query(Attendance.uid, Attendance.timestamp).all()
        existing_set = set((str(log.uid), log.timestamp) for log in existing_logs)

        # Loop data dari mesin
        for att in attendances:
            # Pastikan ID dari mesin dibersihkan dan dipastikan bentuknya String
            mesin_uid = str(att.user_id).strip()

            # FILTER: Lewati jika ID Mesin tidak ada di daftar UID Karyawan Aplikasi
            if mesin_uid not in valid_uids:
                continue

            att_date = att.timestamp.date()

            # Filter Tanggal
            if start_date and att_date < start_date:
                continue
            if end_date and att_date > end_date:
                continue

            # Pengecekan Duplikat menggunakan String ID
            if (mesin_uid, att.timestamp) not in existing_set:
                new_att = Attendance(
                    uid=int(mesin_uid), # Kembalikan ke Integer untuk disimpan ke Database
                    timestamp=att.timestamp,
                    punch_type=att.punch
                )
                db.session.add(new_att)
                synced_count += 1
                existing_set.add((mesin_uid, att.timestamp))
                
        db.session.commit()
        conn.enable_device()
        
        return jsonify({
            "status": "success", 
            "message": f"Sinkronisasi berhasil! ({synced_count} log absensi baru ditambahkan)"
        })
        
    except Exception as e:
        return jsonify({"status": "error", "message": f"Koneksi Mesin Error: {str(e)}"}), 500
    finally:
        if conn:
            conn.disconnect()