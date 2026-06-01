from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, LeaveRequest, Notification
from utils.auth import login_required, manager_required
from datetime import datetime

bp = Blueprint('leave', __name__)


@bp.route('/apply', methods=['GET', 'POST'])
@login_required
def apply():
    if request.method == 'POST':
        leave = LeaveRequest(
            user_id=g.user.id,
            leave_type=request.form.get('leave_type', 'personal'),
            start_date=datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date(),
            end_date=datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date(),
            reason=request.form.get('reason', ''),
        )
        db.session.add(leave)
        db.session.commit()

        # 通知管理员
        from models import User
        admins = User.query.filter(User.role.in_(['admin', 'manager']), User.is_active == True).all()
        for admin in admins:
            notif = Notification(
                user_id=admin.id,
                title=f'新请假申请 - {g.user.name}',
                content=f'{g.user.name} 申请了 {leave.type_label}，时间：{leave.start_date} 至 {leave.end_date}',
                type='approval'
            )
            db.session.add(notif)
        db.session.commit()

        flash('请假申请已提交', 'success')
        return redirect(url_for('leave.my_list'))
    return render_template('leave/apply.html')


@bp.route('/my')
@login_required
def my_list():
    leaves = LeaveRequest.query.filter_by(user_id=g.user.id).order_by(LeaveRequest.created_at.desc()).all()
    return render_template('leave/list.html', leaves=leaves)


@bp.route('/pending')
@manager_required
def pending():
    leaves = LeaveRequest.query.filter_by(status='pending').order_by(LeaveRequest.created_at.desc()).all()
    return render_template('leave/approve.html', leaves=leaves, page='pending')


@bp.route('/all')
@manager_required
def all_list():
    leaves = LeaveRequest.query.order_by(LeaveRequest.created_at.desc()).all()
    return render_template('leave/approve.html', leaves=leaves, page='all')


@bp.route('/<int:id>/approve', methods=['POST'])
@manager_required
def approve(id):
    leave = db.session.get(LeaveRequest, id)
    if not leave:
        flash('申请不存在', 'danger')
        return redirect(url_for('leave.pending'))

    action = request.form.get('action')
    comment = request.form.get('comment', '')
    leave.approver_id = g.user.id
    leave.comment = comment

    if action == 'approve':
        leave.status = 'approved'
        msg = '已通过'
    else:
        leave.status = 'rejected'
        msg = '已拒绝'

    db.session.commit()

    # 通知申请人
    status_text = '通过' if leave.status == 'approved' else '拒绝'
    notif = Notification(
        user_id=leave.user_id,
        title=f'请假申请{status_text}',
        content=f'您的{leave.type_label}申请（{leave.start_date} 至 {leave.end_date}）已被{status_text}。{("审批意见：" + comment) if comment else ""}',
        type='approval'
    )
    db.session.add(notif)
    db.session.commit()

    flash(f'请假申请{msg}', 'success')
    return redirect(url_for('leave.pending'))
