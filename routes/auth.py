from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
from models import db, User
from utils.auth import login_required

bp = Blueprint('auth', __name__)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username, is_active=True).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_role'] = user.role
            return redirect(url_for('main.dashboard'))
        flash('用户名或密码错误', 'danger')
    return render_template('login.html')


@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))


@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        g.user.phone = request.form.get('phone', '')
        g.user.email = request.form.get('email', '')
        new_password = request.form.get('new_password', '')
        if new_password:
            if len(new_password) < 6:
                flash('密码长度不能少于6位', 'danger')
                return redirect(url_for('auth.profile'))
            g.user.set_password(new_password)
        db.session.commit()
        flash('个人信息已更新', 'success')
        return redirect(url_for('auth.profile'))
    return render_template('profile.html')
