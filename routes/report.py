from flask import Blueprint, render_template, request, redirect, url_for, flash, g, Response
from models import db, AttendanceRecord, LeaveRequest, OvertimeRecord, User, Department
from utils.auth import login_required, manager_required
from datetime import date, timedelta
import json

bp = Blueprint('report', __name__)


@bp.route('/personal')
@login_required
def personal():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)

    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)

    records = AttendanceRecord.query.filter(
        AttendanceRecord.user_id == g.user.id,
        AttendanceRecord.date >= start,
        AttendanceRecord.date <= end
    ).all()

    stats = {
        'total_days': len(records),
        'normal': sum(1 for r in records if r.status == 'normal'),
        'late': sum(1 for r in records if r.status == 'late'),
        'early_leave': sum(1 for r in records if r.status == 'early_leave'),
        'absent': sum(1 for r in records if r.status == 'absent'),
        'fieldwork': sum(1 for r in records if r.status == 'fieldwork'),
    }

    approved_leaves = LeaveRequest.query.filter(
        LeaveRequest.user_id == g.user.id,
        LeaveRequest.status == 'approved',
        LeaveRequest.end_date >= start,
        LeaveRequest.start_date <= end
    ).all()
    stats['leave_days'] = sum(l.days for l in approved_leaves)

    approved_overtime = OvertimeRecord.query.filter(
        OvertimeRecord.user_id == g.user.id,
        OvertimeRecord.status == 'approved',
        OvertimeRecord.date >= start,
        OvertimeRecord.date <= end
    ).all()
    stats['overtime_hours'] = sum(o.hours for o in approved_overtime)

    chart_data = json.dumps({
        'labels': ['正常', '迟到', '早退', '缺卡', '外勤'],
        'data': [stats['normal'], stats['late'], stats['early_leave'], stats['absent'], stats['fieldwork']]
    })

    return render_template('report/personal.html', stats=stats, year=year, month=month, chart_data=chart_data)


@bp.route('/department')
@manager_required
def department():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)
    dept_id = request.args.get('dept_id', type=int)

    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)

    departments = Department.query.all()

    query = User.query.filter_by(is_active=True)
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    employees = query.all()

    employee_stats = []
    for emp in employees:
        records = AttendanceRecord.query.filter(
            AttendanceRecord.user_id == emp.id,
            AttendanceRecord.date >= start,
            AttendanceRecord.date <= end
        ).all()
        leave_count = LeaveRequest.query.filter(
            LeaveRequest.user_id == emp.id,
            LeaveRequest.status == 'approved',
            LeaveRequest.end_date >= start,
            LeaveRequest.start_date <= end
        ).count()
        stat = {
            'employee': emp,
            'normal': sum(1 for r in records if r.status == 'normal'),
            'late': sum(1 for r in records if r.status == 'late'),
            'early_leave': sum(1 for r in records if r.status == 'early_leave'),
            'absent': sum(1 for r in records if r.status == 'absent'),
            'fieldwork': sum(1 for r in records if r.status == 'fieldwork'),
            'leave_count': leave_count,
        }
        employee_stats.append(stat)

    return render_template('report/department.html',
                           employee_stats=employee_stats,
                           departments=departments,
                           dept_id=dept_id, year=year, month=month)


@bp.route('/export')
@manager_required
def export():
    from openpyxl import Workbook
    from io import BytesIO

    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)
    dept_id = request.args.get('dept_id', type=int)

    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)

    query = User.query.filter_by(is_active=True)
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    employees = query.all()

    wb = Workbook()
    ws = wb.active
    ws.title = '考勤报表'
    ws.append(['姓名', '工号', '部门', '正常', '迟到', '早退', '缺卡', '外勤', '请假天数'])

    for emp in employees:
        records = AttendanceRecord.query.filter(
            AttendanceRecord.user_id == emp.id,
            AttendanceRecord.date >= start,
            AttendanceRecord.date <= end
        ).all()
        leave_count = LeaveRequest.query.filter(
            LeaveRequest.user_id == emp.id,
            LeaveRequest.status == 'approved',
            LeaveRequest.end_date >= start,
            LeaveRequest.start_date <= end
        ).count()
        dept_name = emp.department.name if emp.department else '未分配'
        ws.append([
            emp.name, emp.employee_id or '', dept_name,
            sum(1 for r in records if r.status == 'normal'),
            sum(1 for r in records if r.status == 'late'),
            sum(1 for r in records if r.status == 'early_leave'),
            sum(1 for r in records if r.status == 'absent'),
            sum(1 for r in records if r.status == 'fieldwork'),
            leave_count
        ])

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename=attendance_{year}_{month}.xlsx'}
    )
