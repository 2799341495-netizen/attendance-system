// 考勤系统 - 通用JS

// 自动关闭 flash 消息
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 3000);
    });
});

// 确认操作
function confirmAction(message) {
    return confirm(message || '确定执行此操作吗？');
}
