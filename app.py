from flask import Flask
from config import Config
from models import db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    # 注册路由蓝图
    from routes.auth import bp as auth_bp
    from routes.main import bp as main_bp
    from routes.attendance import bp as attendance_bp
    from routes.employee import bp as employee_bp
    from routes.department import bp as department_bp
    from routes.leave import bp as leave_bp
    from routes.overtime import bp as overtime_bp
    from routes.schedule import bp as schedule_bp
    from routes.report import bp as report_bp
    from routes.notice import bp as notice_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(attendance_bp, url_prefix='/attendance')
    app.register_blueprint(employee_bp, url_prefix='/employee')
    app.register_blueprint(department_bp, url_prefix='/department')
    app.register_blueprint(leave_bp, url_prefix='/leave')
    app.register_blueprint(overtime_bp, url_prefix='/overtime')
    app.register_blueprint(schedule_bp, url_prefix='/schedule')
    app.register_blueprint(report_bp, url_prefix='/report')
    app.register_blueprint(notice_bp, url_prefix='/notice')

    # 模板全局变量
    @app.context_processor
    def inject_globals():
        from datetime import date
        from models import Notification
        from flask import session
        unread = 0
        if 'user_id' in session:
            unread = Notification.query.filter_by(user_id=session['user_id'], is_read=False).count()
        return {'current_date': date.today(), 'unread_count': unread}

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
