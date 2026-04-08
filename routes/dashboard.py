from flask import Blueprint, jsonify, request
from models import Employee, Attendance
from datetime import datetime, date, timedelta
from sqlalchemy import func
from extensions import db # Import db yang sangat penting untuk CRUD

dashboard_bp = Blueprint('dashboard_bp', __name__)

HARI_INDO = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

# ==========================================
# 1. API UNTUK OVERVIEW DASHBOARD (CHART & CARDS)
# ==========================================
@dashboard_bp.route('/api/dashboard/today', methods=['GET'])
def get_today_stats():
    # --- PERUBAHAN: Menangkap parameter tanggal dari React ---
    date_str = request.args.get('date')
    if date_str:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        target_date = date.today()

    # Menggunakan target_date alih-alih today
    logs_today = Attendance.query.filter(func.date(Attendance.timestamp) == target_date).all()
    
    emp_logs = {}
    for log in logs_today:
        if log.uid not in emp_logs:
            emp_logs[log.uid] = []
        emp_logs[log.uid].append(log)
    
    total_hadir = len(emp_logs)
    late_employees = []
    early_leavers = []
    overtime_employees = []

    for uid, user_logs in emp_logs.items():
        user_logs.sort(key=lambda x: x.timestamp)
        first_punch = user_logs[0] 
        
        emp_name = first_punch.employee.name if first_punch.employee else f"Unknown (UID {uid})"
        
        if first_punch.timestamp.hour >= 8 and first_punch.timestamp.minute > 0:
            late_employees.append({
                "name": emp_name,
                "time": first_punch.timestamp.strftime("%H:%M")
            })

        checkout_logs = [l for l in user_logs if l.punch_type == 1]
        if checkout_logs:
            last_checkout = checkout_logs[-1]
            if last_checkout.timestamp.hour < 17:
                early_leavers.append({
                    "name": emp_name,
                    "time": last_checkout.timestamp.strftime("%H:%M")
                })
            elif last_checkout.timestamp.hour >= 18:
                overtime_employees.append({
                    "name": emp_name,
                    "time": last_checkout.timestamp.strftime("%H:%M")
                })

    chart_trend_data = []
    # Grafik akan otomatis mundur 7 hari dari tanggal yang dipilih!
    for i in range(6, -1, -1):
        loop_date = target_date - timedelta(days=i)
        daily_checkins = Attendance.query.filter(
            func.date(Attendance.timestamp) == loop_date,
            Attendance.punch_type == 0
        ).all()
        
        unique_checkins = {}
        for ci in daily_checkins:
            if ci.uid not in unique_checkins or ci.timestamp < unique_checkins[ci.uid]:
                unique_checkins[ci.uid] = ci.timestamp

        tertib = 0
        kurang_tertib = 0
        tidak_tertib = 0

        for uid, ts in unique_checkins.items():
            if ts.hour < 8 or (ts.hour == 8 and ts.minute <= 0):
                tertib += 1
            elif (ts.hour == 8 and ts.minute > 30) or (ts.hour == 9 and ts.minute == 0):
                kurang_tertib += 1
            elif ts.hour >= 9 and ts.minute > 0:
                tidak_tertib += 1

        chart_trend_data.append({
            "name": HARI_INDO[loop_date.weekday()],
            "tertib": tertib,
            "kurang_tertib": kurang_tertib,
            "tidak_tertib": tidak_tertib
        })

    return jsonify({
        "total_hadir": total_hadir,
        "late_employees": late_employees,
        "early_leavers": early_leavers,
        "overtime_employees": overtime_employees,
        "chart_data": chart_trend_data
    })

# ==========================================
# 2. API UNTUK TABEL STAFF LOGS (ABSENSI DETAIL)
# ==========================================
@dashboard_bp.route('/api/staff-logs', methods=['GET'])
def get_staff_logs():
    date_str = request.args.get('date')
    if date_str:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        target_date = date.today()

    # [PERBAIKAN 1]: Menggunakan Range Waktu (Sangat aman untuk SQLite)
    start_time = datetime.combine(target_date, datetime.min.time())
    end_time = datetime.combine(target_date, datetime.max.time())

    employees = Employee.query.all()
    logs_data = []

    # [PERBAIKAN 2]: Fallback jika Tabel Karyawan kosong namun ada data masuk dari mesin
    if not employees:
        orphan_logs = Attendance.query.filter(
            Attendance.timestamp >= start_time,
            Attendance.timestamp <= end_time
        ).all()
        
        if orphan_logs:
            unique_uids = set(log.uid for log in orphan_logs)
            for uid in unique_uids:
                user_logs = [l for l in orphan_logs if l.uid == uid]
                user_logs.sort(key=lambda x: x.timestamp)
                
                logs_data.append({
                    "date": target_date.strftime('%d %b %Y'),
                    "employee": f"Unknown (UID {uid})",
                    "department": "Belum Terdaftar",
                    "status": "Check Data",
                    "check_in": user_logs[0].timestamp.strftime('%H:%M'),
                    "check_out": user_logs[-1].timestamp.strftime('%H:%M') if len(user_logs) > 1 else "-",
                    "hours": "-"
                })
            return jsonify(logs_data)

    # Proses normal jika tabel karyawan memiliki data
    for emp in employees:
        # Menggunakan filter Range Waktu alih-alih func.date()
        emp_atts = Attendance.query.filter(
            Attendance.uid == emp.uid,
            Attendance.timestamp >= start_time,
            Attendance.timestamp <= end_time
        ).order_by(Attendance.timestamp).all()

        if not emp_atts:
            logs_data.append({
                "date": target_date.strftime('%d %b %Y'),
                "employee": emp.name,
                "department": emp.department,
                "status": "Absent",
                "check_in": "-",
                "check_out": "-",
                "hours": "-"
            })
            continue

        # [PERBAIKAN 3]: Cek Absen Masuk & Keluar yang lebih adaptif terhadap error ZKTeco
        first_punch = emp_atts[0]
        out_punches = [a for a in emp_atts if a.punch_type == 1]
        last_punch = out_punches[-1] if out_punches else (emp_atts[-1] if len(emp_atts) > 1 else None)

        check_in_time = first_punch.timestamp
        check_out_time = last_punch.timestamp if last_punch else None

        status = "On Time"
        if check_in_time.hour >= 8 and check_in_time.minute > 0:
            status = "Late"

        hours_worked = "-"
        if check_out_time:
            diff = check_out_time - check_in_time
            total_seconds = diff.total_seconds()
            h = int(total_seconds // 3600)
            m = int((total_seconds % 3600) // 60)
            hours_worked = f"{h}h {m}m"

            if check_out_time.hour < 17:
                status = "Early Out"
            elif check_out_time.hour >= 18:
                status = "Overtime"

        logs_data.append({
            "date": target_date.strftime('%d %b %Y'),
            "employee": emp.name,
            "department": emp.department,
            "status": status,
            "check_in": check_in_time.strftime('%H:%M'),
            "check_out": check_out_time.strftime('%H:%M') if check_out_time else "-",
            "hours": hours_worked
        })

    return jsonify(logs_data)

# ==========================================
# 3. API UNTUK CRUD EMPLOYEE (TAMBAH & LIHAT)
# ==========================================
@dashboard_bp.route('/api/employees', methods=['GET', 'POST'])
def manage_employees():
    if request.method == 'GET':
        emps = Employee.query.all()
        return jsonify([{"uid": e.uid, "name": e.name, "department": e.department} for e in emps])
    
    elif request.method == 'POST':
        data = request.json
        if Employee.query.get(data['uid']):
            return jsonify({"status": "error", "message": "UID karyawan sudah terdaftar!"}), 400
        
        new_emp = Employee(
            uid=data['uid'], 
            name=data['name'], 
            department=data.get('department', 'General')
        )
        db.session.add(new_emp)
        db.session.commit()
        return jsonify({"status": "success", "message": "Karyawan berhasil ditambahkan"})

# ==========================================
# 4. API UNTUK CRUD EMPLOYEE (EDIT & HAPUS)
# ==========================================
@dashboard_bp.route('/api/employees/<int:uid>', methods=['PUT', 'DELETE'])
def modify_employee(uid):
    emp = Employee.query.get_or_404(uid)
    
    if request.method == 'PUT':
        data = request.json
        emp.name = data.get('name', emp.name)
        emp.department = data.get('department', emp.department)
        db.session.commit()
        return jsonify({"status": "success", "message": "Data karyawan berhasil diupdate"})
        
    elif request.method == 'DELETE':
        Attendance.query.filter_by(uid=uid).delete()
        db.session.delete(emp)
        db.session.commit()
        return jsonify({"status": "success", "message": "Karyawan berhasil dihapus"})