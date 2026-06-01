import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'attendance-system-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f'sqlite:///{os.path.join(BASE_DIR, "attendance.db")}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # 考勤时间设置
    WORK_START_TIME = '09:00'
    WORK_END_TIME = '18:00'
    LATE_THRESHOLD_MINUTES = 10  # 容许迟到分钟数
    EARLY_THRESHOLD_MINUTES = 10  # 容许早退分钟数
