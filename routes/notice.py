from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, Announcement, Notification
from utils.auth import login_required, admin_required

bp = Blueprint('notice', __name__)


@bp.route('/announcements')
@login_required
def announcements():
    page = request.args.get('page', 1, type=int)
    pagination = Announcement.query.order_by(Announcement.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('notice/list.html', pagination=pagination)


@bp.route('/announcements/<int:id>')
@login_required
def detail(id):
    ann = db.session.get(Announcement, id)
    if not ann:
        flash('公告不存在', 'danger')
        return redirect(url_for('notice.announcements'))
    return render_template('notice/detail.html', announcement=ann)


@bp.route('/announcements/publish', methods=['GET', 'POST'])
@admin_required
def publish():
    if request.method == 'POST':
        ann = Announcement(
            title=request.form.get('title', '').strip(),
            content=request.form.get('content', '').strip(),
            publisher_id=g.user.id,
        )
        db.session.add(ann)
        db.session.commit()

        # 通知所有员工
        from models import User
        users = User.query.filter_by(is_active=True).all()
        for user in users:
            notif = Notification(
                user_id=user.id,
                title=f'新公告：{ann.title}',
                content=ann.content[:100] + '...' if len(ann.content) > 100 else ann.content,
                type='system'
            )
            db.session.add(notif)
        db.session.commit()

        flash('公告已发布', 'success')
        return redirect(url_for('notice.announcements'))
    return render_template('notice/publish.html')


@bp.route('/notifications')
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=g.user.id).order_by(Notification.created_at.desc()).limit(50).all()
    return render_template('notice/notifications.html', notifications=notifs)


@bp.route('/notifications/read/<int:id>', methods=['POST'])
@login_required
def read_notification(id):
    notif = db.session.get(Notification, id)
    if notif and notif.user_id == g.user.id:
        notif.is_read = True
        db.session.commit()
    return '', 204


@bp.route('/notifications/read-all', methods=['POST'])
@login_required
def read_all():
    Notification.query.filter_by(user_id=g.user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    flash('所有通知已标记为已读', 'success')
    return redirect(url_for('notice.notifications'))
