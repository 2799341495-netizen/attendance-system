from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, OvertimeRecord, Notification
from utils.auth import login_required, manager_required
from datetime import datetime, date

bp = Blueprint('overtime', __name__)


@bp.route('/apply', methods=['GET', 'POST'])
@login_required
def apply():
    if request.method == 'POST':
        ot = OvertimeRecord(
            user_id=g.user.id,
            date=datetime.strptime(request.form.get('date'), '%Y-%m-%d').date(),
            start_time=datetime.strptime(request.form.get('start_time'), '%H:%M').time(),
            end_time=datetime.strptime(request.form.get('end_time'), '%H:%M').time(),
            reason=request.form.get('reason', ''),
        )
        db.session.add(ot)
        db.session.commit()

        from models import User
        admins = User.query.filter(User.role.in_(['admin', 'manager']), User.is_active == True).all()
        for admin in admins:
            notif = Notification(
                user_id=admin.id,
                title=f'新加班申请 - {g.user.name}',
                content=f'{g.user.name} 申请加班，日期：{ot.date}，时间：{ot.start_time.strftime("%H:%M")} - {ot.end_time.strftime("%H:%M")}',
                type='approval'
            )
            db.session.add(notif)
        db.session.commit()

        flash('加班申请已提交', 'success')
        return redirect(url_for('overtime.my_list'))
    return render_template('overtime/apply.html')


@bp.route('/my')
@login_required
def my_list():
    records = OvertimeRecord.query.filter_by(user_id=g.user.id).order_by(OvertimeRecord.created_at.desc()).all()
    return render_template('overtime/list.html', records=records, is_admin=False)


@bp.route('/pending')
@manager_required
def pending():
    records = OvertimeRecord.query.filter_by(status='pending').order_by(OvertimeRecord.created_at.desc()).all()
    return render_template('overtime/list.html', records=records, is_admin=True, page='pending')


@bp.route('/all')
@manager_required
def all_list():
    records = OvertimeRecord.query.order_by(OvertimeRecord.created_at.desc()).all()
    return render_template('overtime/list.html', records=records, is_admin=True, page='all')


@bp.route('/<int:id>/approve', methods=['POST'])
@manager_required
def approve(id):
    ot = db.session.get(OvertimeRecord, id)
    if not ot:
        flash('记录不存在', 'danger')
        return redirect(url_for('overtime.pending'))

    action = request.form.get('action')
    comment = request.form.get('comment', '')
    ot.approver_id = g.user.id
    ot.comment = comment

    if action == 'approve':
        ot.status = 'approved'
        msg = '已通过'
    else:
        ot.status = 'rejected'
        msg = '已拒绝'

    db.session.commit()

    status_text = '通过' if ot.status == 'approved' else '拒绝'
    notif = Notification(
        user_id=ot.user_id,
        title=f'加班申请{status_text}',
        content=f'您的加班申请（{ot.date} {ot.start_time.strftime("%H:%M")}-{ot.end_time.strftime("%H:%M")}）已被{status_text}',
        type='approval'
    )
    db.session.add(notif)
    db.session.commit()

    flash(f'加班申请{msg}', 'success')
    return redirect(url_for('overtime.pending'))
