from django.urls import path
from . import views

urlpatterns = [
    # 认证相关
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # 核心功能
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # 管理员功能
    path('admin-panel/manage/users/', views.user_manage_view, name='user_manage'),
    path('admin-panel/manage/attendance-types/', views.attendance_type_manage_view, name='attendance_type_manage'),
    # app_attendance/urls.py
    path('admin-panel/manage/users/edit/<int:user_id>/', views.user_edit_view, name='user_edit'),
    path('admin-panel/manage/users/delete/<int:user_id>/', views.user_delete_view, name='user_delete'),
    path('admin-panel/manage/users/create/', views.user_create_view, name='user_create'),


    # HR功能
    path('hr/leave-review/', views.leave_review_view, name='leave_review'),
    path('hr/attendance-stats/', views.attendance_stats_view, name='attendance_stats'),

    # 普通员工功能
    path('employee/punch/', views.punch_view, name='punch'),
    path('employee/leave-apply/', views.leave_apply_view, name='leave_apply'),

    # 考勤类型
    path('admin-panel/manage/attendance-types/edit/<int:type_id>/', views.attendance_type_edit_view, name='attendance_type_edit'),
    path('admin-panel/manage/attendance-types/delete/<int:type_id>/', views.attendance_type_delete_view, name='attendance_type_delete'),
    path('admin-panel/manage/attendance-types/create/', views.attendance_type_create_view, name='attendance_type_create'),

    # 考勤申诉
    path('appeal/create/<int:punch_id>/', views.appeal_create_view, name='appeal_create'),
    path('appeal/list/', views.appeal_list_view, name='appeal_list'),
    path('appeal/review/<int:appeal_id>/', views.appeal_review_view, name='appeal_review'),
    path('appeal/', views.appeal_view, name='appeal'),

]