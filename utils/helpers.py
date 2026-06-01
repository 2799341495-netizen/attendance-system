from datetime import datetime, date, timedelta


def get_month_range(year=None, month=None):
    if year is None or month is None:
        today = date.today()
        year, month = today.year, today.month
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end


def format_datetime(dt, fmt='%Y-%m-%d %H:%M'):
    if dt is None:
        return '--'
    return dt.strftime(fmt)


def format_time(t, fmt='%H:%M'):
    if t is None:
        return '--'
    return t.strftime(fmt)


LEAVE_TYPES = {
    'personal': '事假',
    'sick': '病假',
    'annual': '年假',
    'compensatory': '调休',
    'marriage': '婚假',
    'maternity': '产假',
}

STATUS_MAP = {
    'pending': '待审批',
    'approved': '已通过',
    'rejected': '已拒绝',
}

ATTENDANCE_STATUS = {
    'normal': '正常',
    'late': '迟到',
    'early_leave': '早退',
    'absent': '缺卡',
    'fieldwork': '外勤',
}
