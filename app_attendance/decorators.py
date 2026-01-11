from functools import wraps
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render

# 角色验证装饰器
def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            # 获取当前用户角色
            user_role = request.user.role
            # 验证角色是否在允许的列表中
            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                # 无权限，返回403或跳转至仪表盘
                return render(request, 'app_attendance/403.html', status=403)
        return wrapper
    return decorator

# 管理员专属装饰器
def admin_required(view_func):
    return role_required(['admin'])(view_func)

# HR专属装饰器
def hr_required(view_func):
    return role_required(['hr', 'admin'])(view_func)  # 管理员可访问HR功能

# 普通员工专属装饰器
def employee_required(view_func):
    return role_required(['employee', 'admin', 'hr'])(view_func)  # 管理员、HR可查看员工功能