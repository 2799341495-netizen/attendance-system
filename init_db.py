from app import app
from models import db, User, Department, Shift, Holiday, Announcement, AttendanceRecord, LeaveRequest, OvertimeRecord, Notification, Schedule
from datetime import datetime, date, time, timedelta
import random

with app.app_context():
    db.create_all()

    # 如果数据库已有数据则跳过初始化
    if User.query.first() is not None:
        print('数据库已存在，跳过初始化')
        exit(0)

    # 创建部门
    departments = [
        Department(name='总经办'),
        Department(name='技术部'),
        Department(name='产品部'),
        Department(name='市场部'),
        Department(name='人事部'),
    ]
    for d in departments:
        db.session.add(d)
    db.session.flush()

    # 创建管理员
    admin = User(username='admin', name='系统管理员', employee_id='A001',
                 phone='13800000000', email='admin@company.com', role='admin',
                 department_id=departments[0].id)
    admin.set_password('admin123')
    db.session.add(admin)

    # 创建部门主管
    managers = []
    manager_data = [
        ('zhangsan', '张三', 'M001', '技术部经理', departments[1].id),
        ('lisi', '李四', 'M002', '产品部经理', departments[2].id),
        ('wangwu', '王五', 'M003', '市场部经理', departments[3].id),
    ]
    for username, name, emp_id, title, dept_id in manager_data:
        m = User(username=username, name=name, employee_id=emp_id,
                 phone=f'1380000{emp_id[1:]}', email=f'{username}@company.com',
                 role='manager', department_id=dept_id)
        m.set_password('123456')
        db.session.add(m)
        managers.append(m)
    db.session.flush()

    # 更新部门经理
    departments[1].manager_id = managers[0].id
    departments[2].manager_id = managers[1].id
    departments[3].manager_id = managers[2].id

    # 创建普通员工
    employees = []
    employee_data = [
        ('emp01', '赵六', 'E001', departments[1].id),
        ('emp02', '钱七', 'E002', departments[1].id),
        ('emp03', '孙八', 'E003', departments[2].id),
        ('emp04', '周九', 'E004', departments[2].id),
        ('emp05', '吴十', 'E005', departments[3].id),
        ('emp06', '郑十一', 'E006', departments[3].id),
        ('emp07', '冯十二', 'E007', departments[4].id),
        ('emp08', '陈十三', 'E008', departments[1].id),
    ]
    for username, name, emp_id, dept_id in employee_data:
        e = User(username=username, name=name, employee_id=emp_id,
                 phone=f'1390000{emp_id[1:]}', email=f'{username}@company.com',
                 role='employee', department_id=dept_id)
        e.set_password('123456')
        db.session.add(e)
        employees.append(e)
    db.session.flush()

    # 创建班次
    shifts = [
        Shift(name='早班', start_time=time(9, 0), end_time=time(18, 0), late_minutes=10, early_minutes=10),
        Shift(name='晚班', start_time=time(14, 0), end_time=time(22, 0), late_minutes=10, early_minutes=10),
        Shift(name='弹性班', start_time=time(10, 0), end_time=time(19, 0), late_minutes=30, early_minutes=30),
    ]
    for s in shifts:
        db.session.add(s)
    db.session.flush()

    # 创建演示打卡记录（最近一个月）
    today = date.today()
    all_users = [admin] + managers + employees
    for i in range(30):
        d = today - timedelta(days=i)
        if d.weekday() >= 5:  # 跳过周末
            continue
        for user in all_users:
            status = random.choices(
                ['normal', 'late', 'early_leave', 'normal', 'normal'],
                weights=[70, 10, 5, 10, 5]
            )[0]
            clock_in = datetime.combine(d, time(9 + random.randint(-1, 1), random.randint(0, 59)))
            clock_out = datetime.combine(d, time(18 + random.randint(-1, 1), random.randint(0, 59)))

            record = AttendanceRecord(
                user_id=user.id, date=d,
                clock_in=clock_in, clock_out=clock_out,
                clock_in_location='公司', clock_out_location='公司',
                status=status
            )
            db.session.add(record)

    # 创建演示请假记录
    leave1 = LeaveRequest(
        user_id=employees[0].id, leave_type='personal',
        start_date=today - timedelta(days=5), end_date=today - timedelta(days=5),
        reason='家里有事', status='approved', approver_id=managers[0].id
    )
    leave2 = LeaveRequest(
        user_id=employees[2].id, leave_type='sick',
        start_date=today + timedelta(days=2), end_date=today + timedelta(days=3),
        reason='感冒发烧', status='pending'
    )
    db.session.add(leave1)
    db.session.add(leave2)

    # 创建演示加班记录
    ot1 = OvertimeRecord(
        user_id=employees[1].id, date=today - timedelta(days=3),
        start_time=time(19, 0), end_time=time(22, 0),
        reason='紧急项目上线', status='approved', approver_id=managers[0].id
    )
    db.session.add(ot1)

    # 创建公告
    ann1 = Announcement(
        title='关于2024年年假安排的通知',
        content='各位同事：\n\n根据公司安排，2024年年假安排如下：\n1. 请各部门合理安排年假计划\n2. 年假需提前3天申请\n3. 未休年假不跨年累计\n\n请各部门经理配合安排。人事部',
        publisher_id=admin.id
    )
    ann2 = Announcement(
        title='新员工入职培训通知',
        content='本周五下午2点将举行新员工入职培训，请新入职同事准时参加。',
        publisher_id=admin.id
    )
    db.session.add(ann1)
    db.session.add(ann2)

    # 创建通知
    for user in employees:
        notif = Notification(
            user_id=user.id,
            title='欢迎使用考勤系统',
            content='您好，欢迎使用考勤系统！请每日按时打卡，如有疑问请联系人事部。',
            type='system'
        )
        db.session.add(notif)

    db.session.commit()
    print('数据库初始化完成！')
    print('管理员账号：admin / admin123')
    print('员工账号：emp01 / 123456（或其他 emp02-emp08）')
    print('主管账号：zhangsan / 123456（或 lisi, wangwu）')
