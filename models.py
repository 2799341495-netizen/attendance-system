from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date

db = SQLAlchemy()


class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    parent = db.relationship('Department', remote_side=[id], backref='children')
    manager = db.relationship('User', foreign_keys=[manager_id])
    employees = db.relationship('User', back_populates='department', foreign_keys='User.department_id')


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    employee_id = db.Column(db.String(50), unique=True)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    avatar = db.Column(db.String(256), default='')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    role = db.Column(db.String(20), default='employee')  # admin, manager, employee
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    department = db.relationship('Department', back_populates='employees', foreign_keys=[department_id])
    attendance_records = db.relationship('AttendanceRecord', back_populates='user', lazy='dynamic')
    leave_requests = db.relationship('LeaveRequest', back_populates='user', foreign_keys='LeaveRequest.user_id', lazy='dynamic')
    overtime_records = db.relationship('OvertimeRecord', back_populates='user', foreign_keys='OvertimeRecord.user_id', lazy='dynamic')
    notifications = db.relationship('Notification', back_populates='user', lazy='dynamic')

    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_manager(self):
        return self.role in ('admin', 'manager')


class AttendanceRecord(db.Model):
    __tablename__ = 'attendance_records'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, default=date.today)
    clock_in = db.Column(db.DateTime, nullable=True)
    clock_out = db.Column(db.DateTime, nullable=True)
    clock_in_location = db.Column(db.String(256), default='')
    clock_out_location = db.Column(db.String(256), default='')
    status = db.Column(db.String(20), default='absent')  # normal, late, early_leave, absent, fieldwork
    is_fieldwork = db.Column(db.Boolean, default=False)
    fieldwork_reason = db.Column(db.String(256), default='')

    user = db.relationship('User', back_populates='attendance_records')


class LeaveRequest(db.Model):
    __tablename__ = 'leave_requests'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    leave_type = db.Column(db.String(20), nullable=False)  # personal, sick, annual, compensatory, marriage, maternity
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, default='')
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    comment = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    user = db.relationship('User', back_populates='leave_requests', foreign_keys=[user_id])
    approver = db.relationship('User', foreign_keys=[approver_id])

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1

    @property
    def type_label(self):
        types = {
            'personal': '事假', 'sick': '病假', 'annual': '年假',
            'compensatory': '调休', 'marriage': '婚假', 'maternity': '产假'
        }
        return types.get(self.leave_type, self.leave_type)


class OvertimeRecord(db.Model):
    __tablename__ = 'overtime_records'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    reason = db.Column(db.Text, default='')
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    comment = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', back_populates='overtime_records', foreign_keys=[user_id])
    approver = db.relationship('User', foreign_keys=[approver_id])

    @property
    def hours(self):
        from datetime import datetime as dt
        start = dt.combine(self.date, self.start_time)
        end = dt.combine(self.date, self.end_time)
        return round((end - start).total_seconds() / 3600, 1)


class Shift(db.Model):
    __tablename__ = 'shifts'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    late_minutes = db.Column(db.Integer, default=10)
    early_minutes = db.Column(db.Integer, default=10)


class Schedule(db.Model):
    __tablename__ = 'schedules'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    shift_id = db.Column(db.Integer, db.ForeignKey('shifts.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)

    user = db.relationship('User', foreign_keys=[user_id])
    shift = db.relationship('Shift')


class Holiday(db.Model):
    __tablename__ = 'holidays'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False, unique=True)
    is_workday = db.Column(db.Boolean, default=False)


class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, default='')
    type = db.Column(db.String(20), default='system')  # system, approval, attendance
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', back_populates='notifications')


class Announcement(db.Model):
    __tablename__ = 'announcements'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    publisher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    publisher = db.relationship('User', foreign_keys=[publisher_id])
