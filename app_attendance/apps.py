from django.apps import AppConfig

class AppAttendanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app_attendance'
    verbose_name = '员工考勤管理'  # 可选，后台显示友好名称