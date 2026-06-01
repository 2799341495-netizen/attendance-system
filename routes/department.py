from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, Department, User
from utils.auth import login_required, admin_required

bp = Blueprint('department', __name__)


@bp.route('/')
@login_required
def list_departments():
    departments = Department.query.all()
    # 构建部门树
    dept_map = {d.id: d for d in departments}
    roots = [d for d in departments if d.parent_id is None]
    return render_template('department/list.html', departments=departments, roots=roots, dept_map=dept_map)


@bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add():
    departments = Department.query.all()
    managers = User.query.filter(User.role.in_(['admin', 'manager']), User.is_active == True).all()
    if request.method == 'POST':
        dept = Department(
            name=request.form.get('name', '').strip(),
            parent_id=request.form.get('parent_id', type=int) or None,
            manager_id=request.form.get('manager_id', type=int) or None,
        )
        db.session.add(dept)
        db.session.commit()
        flash(f'部门 {dept.name} 创建成功', 'success')
        return redirect(url_for('department.list_departments'))
    return render_template('department/form.html', departments=departments, managers=managers, dept=None)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def edit(id):
    dept = db.session.get(Department, id)
    if not dept:
        flash('部门不存在', 'danger')
        return redirect(url_for('department.list_departments'))

    departments = Department.query.filter(Department.id != id).all()
    managers = User.query.filter(User.role.in_(['admin', 'manager']), User.is_active == True).all()
    if request.method == 'POST':
        dept.name = request.form.get('name', '').strip()
        dept.parent_id = request.form.get('parent_id', type=int) or None
        dept.manager_id = request.form.get('manager_id', type=int) or None
        db.session.commit()
        flash('部门信息已更新', 'success')
        return redirect(url_for('department.list_departments'))
    return render_template('department/form.html', departments=departments, managers=managers, dept=dept)


@bp.route('/<int:id>/delete', methods=['POST'])
@admin_required
def delete(id):
    dept = db.session.get(Department, id)
    if not dept:
        flash('部门不存在', 'danger')
    elif dept.employees:
        flash('该部门下有员工，无法删除', 'danger')
    elif dept.children:
        flash('该部门下有子部门，无法删除', 'danger')
    else:
        db.session.delete(dept)
        db.session.commit()
        flash(f'部门 {dept.name} 已删除', 'success')
    return redirect(url_for('department.list_departments'))
