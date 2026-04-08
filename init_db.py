import random
from app import app
from extensions import db
from models import Employee, Attendance
from datetime import datetime, timedelta


# Daftar nama untuk diacak
FIRST_NAMES = ["Andi", "Budi", "Citra", "Dewi", "Eko", "Fajar", "Gita", "Hadi", "Indra", "Joko", "Rina", "Siti", "Tari", "Wahyu", "Yudi"]
LAST_NAMES = ["Pratama", "Santoso", "Kirana", "Lestari", "Supriyanto", "Nugraha", "Wijaya", "Kusuma", "Setiawan", "Hidayat"]
DEPARTMENTS = ["IT", "HR", "Finance", "Marketing", "Operations", "Sales"]

def seed_database():
    with app.app_context():
        print("Menghapus database lama...")
        db.drop_all()
        print("Membuat tabel baru...")
        db.create_all()

        print("Membuat akun Admin default...")
        from models import Admin
        admin_user = Admin(username="admin")
        admin_user.set_password("admin123") # Password default: admin123
        db.session.add(admin_user)
        db.session.commit()

        print("Generate 50 Karyawan...")
        employees = []
        for i in range(1, 51):
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            dept = random.choice(DEPARTMENTS)
            emp = Employee(uid=i, name=f"{name} {i}", department=dept)
            employees.append(emp)
        
        db.session.add_all(employees)
        db.session.commit()

        print("Generate Data Absensi untuk 7 Hari Terakhir...")
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Loop 7 hari ke belakang (mulai dari H-6 sampai Hari Ini)
        for day_offset in range(6, -1, -1):
            current_date = today - timedelta(days=day_offset)
            
            # Hari Sabtu/Minggu libur (opsional, tapi kita buat ada yang masuk sedikit agar grafik tetap jalan)
            is_weekend = current_date.weekday() >= 5 
            attendance_rate = 0.3 if is_weekend else 0.95 # 30% hadir saat weekend, 95% saat weekday

            for emp in employees:
                # Cek probabilitas karyawan hadir pada hari tersebut
                if random.random() <= attendance_rate:
                    # Tentukan status kedisiplinan (random)
                    # 70% Tertib (07:30 - 08:00)
                    # 20% Kurang Tertib (08:31 - 09:00 -> telat > 30 mnt)
                    # 10% Tidak Tertib (09:01 - 10:00 -> telat > 1 jam)
                    
                    status_rand = random.random()
                    if status_rand <= 0.70:
                        in_hour, in_minute = 7, random.randint(30, 59)
                    elif status_rand <= 0.90:
                        in_hour, in_minute = 8, random.randint(31, 59)
                    else:
                        in_hour, in_minute = 9, random.randint(1, 59)
                    
                    check_in_time = current_date + timedelta(hours=in_hour, minutes=in_minute)
                    db.session.add(Attendance(uid=emp.uid, timestamp=check_in_time, punch_type=0))

                    # Tentukan jam pulang (16:00 - 19:30)
                    out_hour = random.randint(16, 19)
                    out_minute = random.randint(0, 59)
                    check_out_time = current_date + timedelta(hours=out_hour, minutes=out_minute)
                    db.session.add(Attendance(uid=emp.uid, timestamp=check_out_time, punch_type=1))

        db.session.commit()
        print("Sukses! 50 Karyawan dan 7 hari log absensi telah dibuat.")

if __name__ == '__main__':
    seed_database()