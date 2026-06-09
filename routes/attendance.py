from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, AttendanceRecord, Shift, Schedule
from utils.auth import login_required
from config import Config
from datetime import datetime, date, timedelta

bp = Blueprint('attendance', __name__)


@bp.route('/clock', methods=['GET', 'POST'])
@login_required
def clock():
    today = date.today()
    record = AttendanceRecord.query.filter_by(user_id=g.user.id, date=today).first()

    # 获取今天的排班
    schedule = Schedule.query.filter_by(user_id=g.user.id, date=today).first()
    shift = schedule.shift if schedule else None

    if request.method == 'POST':
        action = request.form.get('action')
        location = request.form.get('location', '')
        is_fieldwork = request.form.get('is_fieldwork') == 'on'
        fieldwork_reason = request.form.get('fieldwork_reason', '')

        now = datetime.now()

        if action == 'clock_in':
            if record and record.clock_in:
                flash('今日已打过上班卡', 'warning')
                return redirect(url_for('attendance.clock'))

            status = 'normal'
            if is_fieldwork:
                status = 'fieldwork'
            else:
                work_start = Config.WORK_START_TIME
                late_threshold = Config.LATE_THRESHOLD_MINUTES
                if shift:
                    work_start = shift.start_time.strftime('%H:%M')
                    late_threshold = shift.late_minutes
                late_time = datetime.strptime(f'{today} {work_start}', '%Y-%m-%d %H:%M')
                late_time += timedelta(minutes=late_threshold)
                if now > late_time:
                    status = 'late'

            if record:
                record.clock_in = now
                record.clock_in_location = location
                record.status = status
                record.is_fieldwork = is_fieldwork
                record.fieldwork_reason = fieldwork_reason
            else:
                record = AttendanceRecord(
                    user_id=g.user.id,
                    date=today,
                    clock_in=now,
                    clock_in_location=location,
                    status=status,
                    is_fieldwork=is_fieldwork,
                    fieldwork_reason=fieldwork_reason
                )
                db.session.add(record)

            db.session.commit()
            flash('上班打卡成功', 'success')

        elif action == 'clock_out':
            if not record or not record.clock_in:
                flash('请先打上班卡', 'warning')
                return redirect(url_for('attendance.clock'))
            if record.clock_out:
                flash('今日已打过下班卡', 'warning')
                return redirect(url_for('attendance.clock'))

            record.clock_out = now
            record.clock_out_location = location

            # 判断早退
            if not record.is_fieldwork:
                work_end = Config.WORK_END_TIME
                early_threshold = Config.EARLY_THRESHOLD_MINUTES
                if shift:
                    work_end = shift.end_time.strftime('%H:%M')
                    early_threshold = shift.early_minutes
                early_time = datetime.strptime(f'{today} {work_end}', '%Y-%m-%d %H:%M')
                early_time -= timedelta(minutes=early_threshold)
                if now < early_time:
                    if record.status == 'normal':
                        record.status = 'early_leave'

            db.session.commit()
            flash('下班打卡成功', 'success')

        return redirect(url_for('attendance.clock'))

    return render_template('attendance/clock.html', record=record, shift=shift, today=today)


@bp.route('/records')
@login_required
def records():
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
    ).order_by(AttendanceRecord.date.desc()).all()

    return render_template('attendance/records.html', records=records, year=year, month=month)
