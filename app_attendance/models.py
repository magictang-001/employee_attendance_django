from django.contrib.auth.base_user import BaseUserManager, AbstractBaseUser
from django.db import models
from django.contrib.auth.models import AbstractUser, PermissionsMixin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# 自定义用户管理器（必须，支撑自定义用户模型的创建和查询）
class UserManager(BaseUserManager):
    def create_user(self, username, real_name, password=None, department='', role='employee'):
        if not username:
            raise ValueError('用户必须拥有用户名')
        user = self.model(
            username=username,
            real_name=real_name,
            department=department,
            role=role
        )
        user.set_password(password)  # 密码加密存储
        user.save(using=self._db)
        return user

    def create_superuser(self, username, real_name, password=None):
        user = self.create_user(
            username=username,
            real_name=real_name,
            password=password,
            role='admin'
        )
        user.is_superuser = True
        user.is_staff = True
        user.save(using=self._db)
        return user

# 自定义用户模型（完整版本，继承AbstractBaseUser和PermissionsMixin）
class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = (
        ('admin', '管理员'),
        ('hr', '人力资源'),
        ('employee', '普通员工'),
    )
    username = models.CharField(max_length=150, unique=True, verbose_name='用户名')
    real_name = models.CharField(max_length=100, verbose_name='真实姓名')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='所属部门')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='employee', verbose_name='用户角色')
    is_active = models.BooleanField(default=True, verbose_name='是否激活')
    is_staff = models.BooleanField(default=False, verbose_name='是否拥有后台访问权限')
    date_joined = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    objects = UserManager()

    # 必须指定的字段：用于登录验证的用户名字段
    USERNAME_FIELD = 'username'
    # 创建超级管理员时必须填写的字段（除了用户名和密码）
    REQUIRED_FIELDS = ['real_name']

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'
        db_table = 'app_attendance_user'  # 显式指定表名，避免Django自动生成异常

    def __str__(self):
        return self.real_name

# 考勤类型模型
class AttendanceType(models.Model):
    type_name = models.CharField(_('考勤类型名称'), max_length=100, unique=True)
    description = models.TextField(_('描述'), blank=True, null=True)
    is_active = models.BooleanField(_('是否启用'), default=True)  # 设置默认值为True
    create_time = models.DateTimeField(_('创建时间'), default=timezone.now)

    def __str__(self):
        return self.type_name

    class Meta:
        verbose_name = _('考勤类型')
        verbose_name_plural = _('考勤类型')


# 在 models.py 中添加配置模型
class AttendanceConfig(models.Model):
    """考勤配置"""
    name = models.CharField(_('配置名称'), max_length=50, unique=True)
    value = models.CharField(_('配置值'), max_length=100)
    description = models.TextField(_('描述'), blank=True)

    class Meta:
        verbose_name = _('考勤配置')
        verbose_name_plural = _('考勤配置')

    def __str__(self):
        return f"{self.name}: {self.value}"


# 打卡记录模型
class PunchRecord(models.Model):
    STATUS_CHOICES = (
        ('normal', '正常'),
        ('late', '迟到'),
        ('early_leave', '早退'),
        ('absent', '缺卡'),
    )
    PUNCH_TYPE_CHOICES = (
        ('morning', '上班打卡'),
        ('afternoon', '下班打卡'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_('关联用户'))
    punch_time = models.DateTimeField(_('打卡时间'), default=timezone.now)
    punch_type = models.CharField(_('打卡类型'), max_length=20, choices=PUNCH_TYPE_CHOICES)
    status = models.CharField(_('打卡状态'), max_length=20, choices=STATUS_CHOICES, default='normal')
    device_info = models.CharField(_('打卡设备'), max_length=100, default='Web端打卡', blank=True)

    def __str__(self):
        return f"{self.user.real_name} - {self.get_punch_type_display()} - {self.get_status_display()}"

    class Meta:
        verbose_name = _('打卡记录')
        verbose_name_plural = _('打卡记录')
        ordering = ['-punch_time']

# 请假申请模型
class LeaveApplication(models.Model):
    LEAVE_TYPE_CHOICES = (
        ('personal', '事假'),
        ('sick', '病假'),
        ('annual', '年假'),
        ('other', '其他'),
    )
    STATUS_CHOICES = (
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_('申请人'), related_name='leave_applications')
    leave_type = models.CharField(_('请假类型'), max_length=20, choices=LEAVE_TYPE_CHOICES)
    start_date = models.DateTimeField(_('开始时间'))
    end_date = models.DateTimeField(_('结束时间'))
    reason = models.TextField(_('请假理由'), blank=True, null=True)
    status = models.CharField(_('审核状态'), max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, verbose_name=_('审核人'), related_name='reviewed_leaves', blank=True, null=True)
    review_time = models.DateTimeField(_('审核时间'), blank=True, null=True)
    create_time = models.DateTimeField(_('申请时间'), default=timezone.now)

    def __str__(self):
        return f"{self.user.real_name} - {self.get_leave_type_display()} - {self.get_status_display()}"

    class Meta:
        verbose_name = _('请假申请')
        verbose_name_plural = _('请假申请')
        ordering = ['-create_time']

# 考勤异常申诉模型
class AppealRecord(models.Model):
    RECORD_TYPE_CHOICES = (
        ('punch', '打卡记录'),
        ('leave', '请假记录'),
    )
    STATUS_CHOICES = (
        ('pending', '待审核'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_('申诉人'), related_name='appeals')
    related_record_id = models.IntegerField(_('关联记录ID'))
    record_type = models.CharField(_('记录类型'), max_length=20, choices=RECORD_TYPE_CHOICES)
    appeal_reason = models.TextField(_('申诉理由'))
    status = models.CharField(max_length=20,
                              choices=[('pending', '待审核'), ('approved', '已通过'), ('rejected', '已驳回')],
                              default='pending')
    # 新增以下两个字段（支持申诉审核人、审核时间存储）
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, verbose_name=_('审核人'),
                                 related_name='reviewed_appeals', blank=True, null=True)
    review_time = models.DateTimeField(_('审核时间'), blank=True, null=True)

    def __str__(self):
        return f"{self.user.real_name} - {self.get_record_type_display()}申诉"

    class Meta:
        verbose_name = _('申诉记录')
        verbose_name_plural = _('申诉记录')
        ordering = ['-pk']

# 通知模型
class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('leave_approved', '请假批准'),
        ('leave_rejected', '请假驳回'),
        ('punch_issue', '打卡问题'),
        ('system_notice', '系统通知'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name=_('接收用户'), related_name='notifications')
    title = models.CharField(_('通知标题'), max_length=200)
    content = models.TextField(_('通知内容'))
    notification_type = models.CharField(_('通知类型'), max_length=20, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(_('是否已读'), default=False)
    create_time = models.DateTimeField(_('创建时间'), default=timezone.now)

    def __str__(self):
        return f"{self.user.real_name} - {self.title}"

    class Meta:
        verbose_name = _('通知')
        verbose_name_plural = _('通知')
        ordering = ['-create_time']
