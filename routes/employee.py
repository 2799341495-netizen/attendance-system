from flask import Blueprint, render_template, request, redirect, url_for, flash, g
from models import db, User, Department
from utils.auth import login_required, admin_required

bp = Blueprint('employee', __name__)


@bp.route('/')
@login_required
def list_employees():
    dept_id = request.args.get('dept_id', type=int)
    keyword = request.args.get('keyword', '').strip()

    query = User.query
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    if keyword:
        query = query.filter(
            (User.name.contains(keyword)) |
            (User.employee_id.contains(keyword)) |
            (User.phone.contains(keyword))
        )

    employees = query.order_by(User.id).all()
    departments = Department.query.all()
    return render_template('employee/list.html', employees=employees,
                           departments=departments, dept_id=dept_id, keyword=keyword)


@bp.route('/add', methods=['GET', 'POST'])
@admin_required
def add():
    departments = Department.query.all()
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return redirect(url_for('employee.add'))

        user = User(
            username=username,
            name=request.form.get('name', '').strip(),
            employee_id=request.form.get('employee_id', '').strip() or None,
            phone=request.form.get('phone', ''),
            email=request.form.get('email', ''),
            department_id=request.form.get('department_id', type=int) or None,
            role=request.form.get('role', 'employee'),
        )
        user.set_password(request.form.get('password', '123456'))
        db.session.add(user)
        db.session.commit()
        flash(f'员工 {user.name} 添加成功', 'success')
        return redirect(url_for('employee.list_employees'))
    return render_template('employee/form.html', departments=departments, employee=None)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def edit(id):
    employee = db.session.get(User, id)
    if not employee:
        flash('员工不存在', 'danger')
        return redirect(url_for('employee.list_employees'))

    departments = Department.query.all()
    if request.method == 'POST':
        employee.name = request.form.get('name', '').strip()
        employee.phone = request.form.get('phone', '')
        employee.email = request.form.get('email', '')
        employee.department_id = request.form.get('department_id', type=int) or None
        employee.role = request.form.get('role', 'employee')
        employee.is_active = request.form.get('is_active') == 'on'
        new_password = request.form.get('password', '')
        if new_password:
            employee.set_password(new_password)
        db.session.commit()
        flash('员工信息已更新', 'success')
        return redirect(url_for('employee.list_employees'))
    return render_template('employee/form.html', departments=departments, employee=employee)


@bp.route('/<int:id>/toggle')
@admin_required
def toggle(id):
    employee = db.session.get(User, id)
    if employee:
        employee.is_active = not employee.is_active
        db.session.commit()
        status = '启用' if employee.is_active else '禁用'
        flash(f'已{status}员工 {employee.name}', 'success')
    return redirect(url_for('employee.list_employees'))
