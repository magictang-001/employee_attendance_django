from django.contrib import admin
from .models import User, AttendanceType, PunchRecord, LeaveApplication, AppealRecord

# 注册自定义用户模型
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'real_name', 'department', 'role', 'is_active', 'date_joined')
    list_filter = ('role', 'department', 'is_active')
    search_fields = ('username', 'real_name')

# 注册其他模型
@admin.register(AttendanceType)
class AttendanceTypeAdmin(admin.ModelAdmin):
    list_display = ('type_name', 'description', 'is_active', 'create_time')
    list_filter = ('is_active',)
    search_fields = ('type_name',)

@admin.register(PunchRecord)
class PunchRecordAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_punch_type_display', 'punch_time', 'get_status_display')
    list_filter = ('punch_type', 'status', 'punch_time')
    search_fields = ('user__real_name',)

@admin.register(LeaveApplication)
class LeaveApplicationAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_leave_type_display', 'start_date', 'end_date', 'get_status_display', 'reviewer')
    list_filter = ('status', 'leave_type', 'create_time')
    search_fields = ('user__real_name',)

@admin.register(AppealRecord)
class AppealRecordAdmin(admin.ModelAdmin):
    list_display = ('user', 'record_type', 'appeal_reason', 'pk')
    list_filter = ()
    search_fields = ('user__real_name', 'record_type', 'appeal_reason')