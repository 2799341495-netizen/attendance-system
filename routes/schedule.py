from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, Shift, Schedule, User
from utils.auth import login_required, admin_required
from datetime import datetime, date, timedelta

bp = Blueprint('schedule', __name__)


@bp.route('/shifts')
@admin_required
def shifts():
    all_shifts = Shift.query.all()
    return render_template('schedule/shift.html', shifts=all_shifts)


@bp.route('/shifts/add', methods=['POST'])
@admin_required
def add_shift():
    shift = Shift(
        name=request.form.get('name', '').strip(),
        start_time=datetime.strptime(request.form.get('start_time'), '%H:%M').time(),
        end_time=datetime.strptime(request.form.get('end_time'), '%H:%M').time(),
        late_minutes=request.form.get('late_minutes', 10, type=int),
        early_minutes=request.form.get('early_minutes', 10, type=int),
    )
    db.session.add(shift)
    db.session.commit()
    flash(f'班次 {shift.name} 创建成功', 'success')
    return redirect(url_for('schedule.shifts'))


@bp.route('/shifts/<int:id>/delete', methods=['POST'])
@admin_required
def delete_shift(id):
    shift = db.session.get(Shift, id)
    if shift:
        db.session.delete(shift)
        db.session.commit()
        flash(f'班次 {shift.name} 已删除', 'success')
    return redirect(url_for('schedule.shifts'))


@bp.route('/calendar')
@login_required
def calendar():
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)
    user_id = request.args.get('user_id', g.user.id, type=int)

    # 管理员可以查看所有人排班
    if not g.user.is_manager:
        user_id = g.user.id

    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)

    schedules = Schedule.query.filter(
        Schedule.user_id == user_id,
        Schedule.date >= start,
        Schedule.date <= end
    ).all()
    schedule_map = {s.date: s for s in schedules}

    shifts = Shift.query.all()
    users = User.query.filter_by(is_active=True).all() if g.user.is_manager else [g.user]

    return render_template('schedule/calendar.html',
                           schedule_map=schedule_map,
                           shifts=shifts, users=users,
                           user_id=user_id, year=year, month=month,
                           start=start, end=end)


@bp.route('/assign', methods=['POST'])
@admin_required
def assign():
    user_id = request.form.get('user_id', type=int)
    shift_id = request.form.get('shift_id', type=int)
    date_str = request.form.get('date')
    assign_date = datetime.strptime(date_str, '%Y-%m-%d').date()

    existing = Schedule.query.filter_by(user_id=user_id, date=assign_date).first()
    if existing:
        existing.shift_id = shift_id
    else:
        schedule = Schedule(user_id=user_id, shift_id=shift_id, date=assign_date)
        db.session.add(schedule)

    db.session.commit()
    flash('排班已更新', 'success')
    return redirect(url_for('schedule.calendar', user_id=user_id, year=assign_date.year, month=assign_date.month))
