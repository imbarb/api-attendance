from app import app
from extensions import db
from models import Employee, Attendance
from datetime import datetime, timedelta

def seed_database():
    with app.app_context():
        # Menghapus database lama jika ada, lalu membuat yang baru
        print("Menghapus database lama...")
        db.drop_all()
        print("Membuat tabel database baru...")
        db.create_all()

       

        print("Sukses! Database attendance.db telah dibuat")

if __name__ == '__main__':
    seed_database()