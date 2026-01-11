from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count
from django.core.paginator import Paginator
from datetime import datetime
import matplotlib
import matplotlib.pyplot as plt
import io
import base64
import datetime

from .forms import (
    CustomLoginForm, UserCreateForm, PunchForm, LeaveApplicationForm,
    AppealForm, AttendanceTypeForm, UserEditForm, UserSearchForm, AttendanceTypeEditForm
)
from .models import User, PunchRecord, LeaveApplication, AppealRecord, AttendanceType, Notification, AttendanceConfig
from .decorators import admin_required, hr_required, employee_required

# 配置matplotlib中文显示
matplotlib.rcParams['font.sans-serif'] = ['SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False


# 登录视图
def login_view(request):
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"登录成功！欢迎回来，{user.real_name}")
            return redirect('dashboard')
        else:
            messages.error(request, "用户名或密码错误，请重试")
    else:
        form = CustomLoginForm()
    return render(request, 'app_attendance/login.html', {'form': form})


# 登出视图
def logout_view(request):
    logout(request)
    messages.success(request, "已成功登出")
    return redirect('login')


# 仪表盘视图（根据角色展示不同内容）
@employee_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}

    # 管理员仪表盘
    if user.role == 'admin':
        user_count = User.objects.count()
        attendance_type_count = AttendanceType.objects.count()
        context.update({
            'user_count': user_count,
            'attendance_type_count': attendance_type_count
        })

    # HR仪表盘
    elif user.role == 'hr':
        pending_leaves = LeaveApplication.objects.filter(status='pending').count()
        total_punch_records = PunchRecord.objects.count()
        context.update({
            'pending_leaves': pending_leaves,
            'total_punch_records': total_punch_records,
            'attendance_chart': generate_attendance_chart()
        })

    # 普通员工仪表盘
    else:
        recent_punch_records = PunchRecord.objects.filter(user=user)[:5]
        # 获取员工自己的请假申请记录
        my_leaves = LeaveApplication.objects.filter(user=user).order_by('-create_time')
        context.update({
            'recent_punch_records': recent_punch_records,
            'my_leaves': my_leaves
        })

        # 获取用户的所有打卡记录
        punch_records = PunchRecord.objects.filter(user=request.user)

        # 处理时间筛选
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')

        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            punch_records = punch_records.filter(punch_time__date__gte=start_date)

        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            punch_records = punch_records.filter(punch_time__date__lte=end_date)

        # 分页
        paginator = Paginator(punch_records, 10)
        page_number = request.GET.get('page')
        punch_records = paginator.get_page(page_number)

        # 更新上下文
        context.update({
            'punch_records': punch_records,
        })

    return render(request, 'app_attendance/dashboard.html', context)


# 生成考勤统计图表（HR专用）
def generate_attendance_chart():
    # 考勤状态统计
    status_data = PunchRecord.objects.values('status').annotate(count=Count('id')).order_by('status')
    statuses = [dict(PunchRecord.STATUS_CHOICES).get(item['status'], item['status']) for item in status_data]
    counts = [item['count'] for item in status_data]

    # 生成图表
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.pie(counts, labels=statuses, autopct='%1.1f%%', startangle=90,
           colors=['#66bb6a', '#ffa726', '#ef5350', '#ab47bc'])
    ax.set_title('考勤状态分布统计')

    # 转换为base64编码（用于前端展示）
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=100)
    buf.seek(0)
    image_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    buf.close()

    return f"data:image/png;base64,{image_base64}"


# -------------- 管理员功能视图 --------------
@admin_required
# app_attendance/views.py
@admin_required
def user_edit_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "用户信息更新成功")
            return redirect('user_manage')
    else:
        form = UserEditForm(instance=user)
    return render(request, 'app_attendance/admin/user_edit.html', {'form': form, 'user': user})

# app_attendance/views.py
@admin_required
def user_delete_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        user.delete()
        messages.success(request, "用户删除成功")
        return redirect('user_manage')
    return render(request, 'app_attendance/admin/user_confirm_delete.html', {'user': user})


@admin_required
def user_manage_view(request):
    # 创建搜索表单实例
    search_form = UserSearchForm(request.GET or None)

    # 查询用户数据
    users = User.objects.all()

    if search_form.is_valid():
        # 获取搜索条件
        username = search_form.cleaned_data.get('username')
        real_name = search_form.cleaned_data.get('real_name')
        department = search_form.cleaned_data.get('department')
        role = search_form.cleaned_data.get('role')

        # 应用搜索条件
        if username:
            users = users.filter(username__icontains=username)
        if real_name:
            users = users.filter(real_name__icontains=real_name)
        if department:
            users = users.filter(department__icontains=department)
        if role:
            users = users.filter(role=role)

    # 处理POST请求：创建新用户
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "用户新增成功")
            return redirect('user_manage')
    else:
        form = UserCreateForm()

    return render(request, 'app_attendance/admin/user_manage.html', {
        'users': users,
        'search_form': search_form,
        'form': form
    })

@admin_required
def user_create_view(request):
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "用户新增成功")
            return redirect('user_manage')
    else:
        form = UserCreateForm()
    return render(request, 'app_attendance/admin/user_create.html', {'form': form})


# -------------- HR功能视图 --------------
@hr_required
def leave_review_view(request):
    leaves = LeaveApplication.objects.all()
    if request.method == 'POST':
        leave_id = request.POST.get('leave_id')
        status = request.POST.get('status')
        leave = get_object_or_404(LeaveApplication, id=leave_id)
        leave.status = status
        leave.reviewer = request.user
        leave.review_time = timezone.now()
        leave.save()
        messages.success(request, f"请假申请已{dict(LeaveApplication.STATUS_CHOICES).get(status)}")
        return redirect('leave_review')
    return render(request, 'app_attendance/hr/leave_review.html', {'leaves': leaves})


@hr_required
def attendance_stats_view(request):
    status_stats = PunchRecord.objects.values('status').annotate(count=Count('id'))
    dept_stats = PunchRecord.objects.values('user__department').annotate(count=Count('user__id')).distinct()
    
    # 计算各部门的已打卡和未打卡人数（只统计普通员工）
    from datetime import datetime
    today = datetime.now().date()
    
    # 获取所有部门（只包括有普通员工的部门）
    all_departments = User.objects.filter(role='employee').values_list('department', flat=True).distinct().exclude(department__isnull=True).exclude(department='')
    
    department_stats = []
    for dept in all_departments:
        # 获取该部门普通员工总人数
        total_users = User.objects.filter(department=dept, role='employee').count()
        
        # 获取该部门今日已打卡的普通员工人数
        punched_today = PunchRecord.objects.filter(
            user__department=dept,
            user__role='employee',
            punch_time__date=today
        ).values('user').distinct().count()
        
        # 未打卡人数
        not_punched = total_users - punched_today
        
        # 计算打卡率
        percentage = (punched_today / total_users * 100) if total_users > 0 else 0
        
        department_stats.append({
            'department': dept,
            'total_users': total_users,
            'punched_users': punched_today,
            'not_punched_users': not_punched,
            'percentage': percentage
        })
    
    context = {
        'status_stats': status_stats,
        'dept_stats': dept_stats,
        'department_stats': department_stats,
        'attendance_chart': generate_attendance_chart()
    }
    return render(request, 'app_attendance/hr/attendance_stats.html', context)


@hr_required
def appeal_list_view(request):
    appeals = AppealRecord.objects.filter(record_type='punch', status='pending').select_related('user')

    context = {
        'appeals': appeals
    }

    return render(request, 'app_attendance/hr/appeal_list.html', context)


@hr_required
def appeal_review_view(request, appeal_id):
    appeal = get_object_or_404(AppealRecord, id=appeal_id)

    # 获取关联的打卡记录
    punch_record = None
    if appeal.related_record_id:
        try:
            punch_record = PunchRecord.objects.get(id=appeal.related_record_id)
        except PunchRecord.DoesNotExist:
            pass

    if request.method == 'POST':
        status = request.POST.get('status')
        review_comment = request.POST.get('review_comment', '')

        # 更新申诉状态
        appeal.status = status
        appeal.reviewer = request.user
        appeal.review_time = timezone.now()
        appeal.save()

        # 如果申诉被接受，更新对应的打卡记录状态为正常
        if status == 'approved' and punch_record:
            punch_record.status = 'normal'
            punch_record.save()

            # 创建通知给员工
            Notification.objects.create(
                user=appeal.user,
                title="您的考勤申诉已通过",
                content=f"您对打卡记录（ID: {appeal.related_record_id}）的申诉已被批准，该记录状态已更新为正常。",
                notification_type='punch_issue'
            )

            messages.success(request, "申诉已批准，打卡记录状态已更新为正常")
        else:
            # 创建通知给员工（申诉被拒绝）
            Notification.objects.create(
                user=appeal.user,
                title="您的考勤申诉未通过",
                content=f"您对打卡记录（ID: {appeal.related_record_id}）的申诉未被批准。{review_comment}",
                notification_type='punch_issue'
            )
            messages.info(request, "申诉已拒绝")

        return redirect('appeal_list')

    return render(request, 'app_attendance/hr/appeal_review.html', {
        'appeal': appeal,
        'punch_record': punch_record  # 将打卡记录传递给模板
    })



# -------------- 普通员工功能视图 --------------
@employee_required
def punch_view(request):
    if request.method == 'POST':
        form = PunchForm(request.POST)
        if form.is_valid():
            punch_record = form.save(commit=False)
            punch_record.user = request.user

            # 获取当前时间
            now = timezone.now()

            # 从数据库获取打卡类型配置
            # morning_type = AttendanceType.objects.filter(type_name__icontains='上班', is_active=True).first()
            # afternoon_type = AttendanceType.objects.filter(type_name__icontains='下班', is_active=True).first()

            # 获取数据库中存储的打卡类型名称
            # morning_type_name = morning_type.type_name if morning_type else '上班打卡'
            # afternoon_type_name = afternoon_type.type_name if afternoon_type else '下班打卡'

            # 从配置中获取标准时间
            try:
                morning_time_str = AttendanceConfig.objects.get(name='standard_morning_time').value
                afternoon_time_str = AttendanceConfig.objects.get(name='standard_afternoon_time').value

                # 解析时间字符串
                standard_morning_time = datetime.datetime.strptime(morning_time_str, '%H:%M').time()
                standard_afternoon_time = datetime.datetime.strptime(afternoon_time_str, '%H:%M').time()
            except AttendanceConfig.DoesNotExist:
                # 默认值
                standard_morning_time = datetime.time(9, 0)
                standard_afternoon_time = datetime.time(18, 0)

            # 状态判断
            # if punch_record.punch_type == morning_type_name:
            #     # 上班打卡判断：是否迟到
            #     if now.time() > standard_morning_time:
            #         punch_record.status = 'late'
            #     else:
            #         punch_record.status = 'normal'
            # elif punch_record.punch_type == afternoon_type_name:
            #     # 下班打卡判断：是否早退
            #     if now.time() < standard_afternoon_time:
            #         punch_record.status = 'early_leave'
            #     else:
            #         punch_record.status = 'normal'
            # else:
            #     punch_record.status = 'normal'
            if punch_record.punch_type == 'morning':
                # 上班打卡：判断是否迟到（当前时间 > 标准上班时间）
                if now.time() > standard_morning_time:
                    punch_record.status = 'late'
                else:
                    punch_record.status = 'normal'
            elif punch_record.punch_type == 'afternoon':
                # 下班打卡：判断是否早退（当前时间 < 标准下班时间）
                if now.time() < standard_afternoon_time:
                    punch_record.status = 'early_leave'
                else:
                    punch_record.status = 'normal'
            else:
                punch_record.status = 'normal'

            punch_record.save()
            messages.success(request, '打卡成功')
            return redirect('dashboard')
    else:
        form = PunchForm()
    return render(request, 'app_attendance/employee/punch.html', {'form': form})


@employee_required
def leave_apply_view(request):
    if request.method == 'POST':
        form = LeaveApplicationForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.user = request.user
            leave.save()
            messages.success(request, "请假申请提交成功，等待HR审核")
            return redirect('dashboard')
    else:
        form = LeaveApplicationForm()
    return render(request, 'app_attendance/employee/leave_apply.html', {'form': form})


@employee_required
def appeal_view(request):
    # 获取当前用户的所有非正常打卡记录
    # 定义非正常状态
    abnormal_statuses = ['late', 'early_leave', 'absent']  # 根据PunchRecord模型的STATUS_CHOICES调整
    
    punch_records = PunchRecord.objects.filter(
        user=request.user,
        status__in=abnormal_statuses  # 查询所有非正常状态的记录
    ).order_by('-punch_time')

    if request.method == 'POST':
        form = AppealForm(request.POST)
        if form.is_valid():
            appeal = form.save(commit=False)
            appeal.user = request.user
            appeal.save()
            messages.success(request, "申诉提交成功，等待工作人员处理")
            return redirect('dashboard')
        # 如果表单无效，继续渲染页面
    else:
        form = AppealForm()

    return render(request, 'app_attendance/employee/appeal.html', {
        'form': form,
        'punch_records': punch_records  # 传递非正常状态的记录
    })


# 考勤类型查询函数
@admin_required
def attendance_type_manage_view(request):
    # 获取查询参数
    type_name = request.GET.get('type_name', '')
    is_active = request.GET.get('is_active', '')

    # 构建查询集
    types = AttendanceType.objects.all()

    # 根据查询参数过滤数据
    if type_name:
        types = types.filter(type_name__icontains=type_name)

    if is_active == '1':
        types = types.filter(is_active=True)
    elif is_active == '0':
        types = types.filter(is_active=False)

    # 处理POST请求（新增类型）
    if request.method == 'POST':
        form = AttendanceTypeForm(request.POST)
        if form.is_valid():
            attendance_type = form.save(commit=False)
            attendance_type.is_active = True  # 默认激活新创建的类型
            attendance_type.save()
            messages.success(request, "考勤类型新增成功")
            return redirect('attendance_type_manage')
    else:
        form = AttendanceTypeForm()

    return render(request, 'app_attendance/admin/attendance_type_manage.html', {
        'types': types,  # 传递过滤后的查询结果
        'form': form
    })
# 考勤类型编辑视图
@admin_required
def attendance_type_edit_view(request, type_id):
    type_obj = get_object_or_404(AttendanceType, id=type_id)
    if request.method == 'POST':
        form = AttendanceTypeEditForm(request.POST, instance=type_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "考勤类型更新成功")
            return redirect('attendance_type_manage')
    else:
        form = AttendanceTypeEditForm(instance=type_obj)
    return render(request, 'app_attendance/admin/attendance_type_edit.html', {'form': form, 'type_obj': type_obj})
# 考勤类型删除视图
@admin_required
def attendance_type_delete_view(request, type_id):
    type_obj = get_object_or_404(AttendanceType, id=type_id)
    if request.method == 'POST':
        type_obj.delete()
        messages.success(request, "考勤类型删除成功")
        return redirect('attendance_type_manage')
    return render(request, 'app_attendance/admin/attendance_type_confirm_delete.html', {'type_obj': type_obj})

# 考勤类型创建视图？？
@admin_required
def attendance_type_create_view(request):
    if request.method == 'POST':
        form = AttendanceTypeForm(request.POST)
        if form.is_valid():
            attendance_type = form.save(commit=False)
            attendance_type.is_active = True  # 确保新创建的类型是激活状态
            attendance_type.save()
            messages.success(request, "考勤类型新增成功")
            return redirect('attendance_type_manage')
    else:
        form = AttendanceTypeForm()
    return render(request, 'app_attendance/admin/attendance_type_create.html', {'form': form})


@employee_required
def appeal_create_view(request, punch_id):
    punch_record = get_object_or_404(PunchRecord, id=punch_id)

    if request.method == 'POST':
        form = AppealForm(request.POST)
        if form.is_valid():
            appeal = form.save(commit=False)
            appeal.user = request.user
            appeal.related_record_id = punch_id
            appeal.record_type = 'punch'
            appeal.save()

            # 创建通知给HR
            hr_users = User.objects.filter(role='hr')
            for hr in hr_users:
                Notification.objects.create(
                    user=hr,
                    title="新的考勤申诉待处理",
                    content=f"员工 {request.user.real_name} 对打卡记录（ID: {punch_id}）提交了申诉，请及时处理。",
                    notification_type='punch_issue'
                )

            messages.success(request, "申诉提交成功，等待HR审核")
            return redirect('dashboard')  # 重定向到仪表盘
        # 如果表单无效，继续渲染页面，此时form.errors将包含错误信息
    else:
        form = AppealForm()

    return render(request, 'app_attendance/employee/appeal_create.html', {
        'form': form,
        'punch_record': punch_record
    })
