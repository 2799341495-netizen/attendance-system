from flask import Blueprint, render_template, g
from models import db, AttendanceRecord, LeaveRequest, OvertimeRecord, Announcement, Notification
from utils.auth import login_required
from datetime import date, timedelta

bp = Blueprint('main', __name__)


@bp.route('/')
@login_required
def dashboard():
    today = date.today()
    today_record = AttendanceRecord.query.filter_by(user_id=g.user.id, date=today).first()

    # 本月统计
    month_start = today.replace(day=1)
    if today.month == 12:
        month_end = date(today.year + 1, 1, 1) - timedelta(days=1)
    else:
        month_end = date(today.year, today.month + 1, 1) - timedelta(days=1)

    month_records = AttendanceRecord.query.filter(
        AttendanceRecord.user_id == g.user.id,
        AttendanceRecord.date >= month_start,
        AttendanceRecord.date <= month_end
    ).all()

    normal_count = sum(1 for r in month_records if r.status == 'normal')
    late_count = sum(1 for r in month_records if r.status == 'late')
    early_count = sum(1 for r in month_records if r.status == 'early_leave')
    absent_count = sum(1 for r in month_records if r.status == 'absent')
    fieldwork_count = sum(1 for r in month_records if r.status == 'fieldwork')

    # 本月请假
    leave_count = LeaveRequest.query.filter(
        LeaveRequest.user_id == g.user.id,
        LeaveRequest.status == 'approved',
        LeaveRequest.end_date >= month_start,
        LeaveRequest.start_date <= month_end
    ).count()

    # 本月加班
    overtime_count = OvertimeRecord.query.filter(
        OvertimeRecord.user_id == g.user.id,
        OvertimeRecord.status == 'approved',
        OvertimeRecord.date >= month_start,
        OvertimeRecord.date <= month_end
    ).count()

    # 待审批数量（管理员/主管）
    pending_leaves = 0
    pending_overtimes = 0
    if g.user.is_manager:
        pending_leaves = LeaveRequest.query.filter_by(status='pending').count()
        pending_overtimes = OvertimeRecord.query.filter_by(status='pending').count()

    # 未读通知
    unread_notifications = Notification.query.filter_by(
        user_id=g.user.id, is_read=False
    ).count()

    # 最新公告
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()

    return render_template('dashboard.html',
                           today=today,
                           today_record=today_record,
                           normal_count=normal_count,
                           late_count=late_count,
                           early_count=early_count,
                           absent_count=absent_count,
                           fieldwork_count=fieldwork_count,
                           leave_count=leave_count,
                           overtime_count=overtime_count,
                           pending_leaves=pending_leaves,
                           pending_overtimes=pending_overtimes,
                           unread_notifications=unread_notifications,
                           announcements=announcements)
