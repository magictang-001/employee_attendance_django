from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone  # 确保导入timezone模块
from .models import User, PunchRecord, LeaveApplication, AppealRecord, AttendanceType

# 登录表单（自定义样式）
class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入用户名'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '请输入密码'})
    )

# 用户创建表单（管理员新增用户）
class UserCreateForm(forms.ModelForm):
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='密码'
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='确认密码'
    )
    real_name = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'}), label='真实姓名'
    )
    department = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'}), label='所属部门', required=False
    )
    role = forms.ChoiceField(
        widget=forms.Select(attrs={'class': 'form-select'}), choices=User.ROLE_CHOICES, label='角色'
    )
    
    class Meta:
        model = User
        fields = ('username', 'real_name', 'department', 'role')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('密码不匹配')
        return password2
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user

# 打卡表单
# class PunchForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         # 从数据库获取包含"打卡"字样的考勤类型
#         punch_types = AttendanceType.objects.filter(
#             is_active=True,
#             type_name__icontains='打卡'
#         )
#         # 动态设置下拉选项，使用模型字段的choice值而非数据库中的名称
#         type_choices = []
#         for type_obj in punch_types:
#             if '上班' in type_obj.type_name:
#                 type_choices.append(('morning', type_obj.type_name))
#             elif '下班' in type_obj.type_name:
#                 type_choices.append(('afternoon', type_obj.type_name))
#
#         self.fields['punch_type'].choices = type_choices
#
#     class Meta:
#         model = PunchRecord
#         fields = ('punch_type',)
#         widgets = {
#             'punch_type': forms.Select(attrs={'class': 'form-select'}),
#         }
class PunchForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 原有逻辑保持不变...
        punch_types = AttendanceType.objects.filter(
            is_active=True,
            type_name__icontains='打卡'
        )
        type_choices = []
        for type_obj in punch_types:
            if '上班' in type_obj.type_name:
                type_choices.append(('morning', type_obj.type_name))
            elif '下班' in type_obj.type_name:
                type_choices.append(('afternoon', type_obj.type_name))

        if not type_choices:
            type_choices = [
                ('morning', '上班打卡（默认）'),
                ('afternoon', '下班打卡（默认）')
            ]

        self.fields['punch_type'].choices = type_choices

        # 优化：隐藏设备信息字段（默认值在视图中设置），无需用户输入
        self.fields['device_info'].widget = forms.HiddenInput()
        self.fields['device_info'].initial = 'Web端打卡'  # 设置默认值

    class Meta:
        model = PunchRecord
        # 优化：添加 device_info 字段（隐藏处理），避免表单验证报错
        fields = ('punch_type', 'device_info')
        widgets = {
            'punch_type': forms.Select(attrs={'class': 'form-select'}),
        }


# 请假申请表单
class LeaveApplicationForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 从数据库获取包含"假"字的考勤类型
        leave_types = AttendanceType.objects.filter(
            is_active=True,
            type_name__icontains='假'
        )
        # 动态设置下拉选项，使用模型字段的choice值而非数据库中的名称
        type_choices = []
        for type_obj in leave_types:
            if '事假' in type_obj.type_name:
                type_choices.append(('personal', type_obj.type_name))
            elif '病假' in type_obj.type_name:
                type_choices.append(('sick', type_obj.type_name))
            elif '年假' in type_obj.type_name:
                type_choices.append(('annual', type_obj.type_name))
            else:
                type_choices.append(('other', type_obj.type_name))
        
        self.fields['leave_type'].choices = type_choices

    class Meta:
        model = LeaveApplication
        fields = ('leave_type', 'start_date', 'end_date', 'reason')
        widgets = {
            'leave_type': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("结束时间不能早于开始时间")
        
        if start_date and start_date < timezone.now():
            raise forms.ValidationError("开始时间不能早于当前时间")
        
        if end_date and end_date < timezone.now():
            raise forms.ValidationError("结束时间不能早于当前时间")
        
        return cleaned_data

# 申诉表单
class AppealForm(forms.ModelForm):
    class Meta:
        model = AppealRecord
        fields = ('appeal_reason',)
        widgets = {
            'appeal_reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# 考勤类型表单
class AttendanceTypeForm(forms.ModelForm):
    class Meta:
        model = AttendanceType
        fields = ('type_name', 'description', 'is_active')
        widgets = {
            'type_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

# app_attendance/forms.py
class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['real_name', 'department', 'role']
        widgets = {
            'real_name': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
        }

# app_attendance/forms.py
class UserSearchForm(forms.Form):
    username = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '输入用户名'})
    )
    real_name = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '输入真实姓名'})
    )
    department = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '输入部门'})
    )
    role = forms.ChoiceField(
        choices=[
            ('', '全部角色'),
            ('admin', '管理员'),
            ('hr', 'HR'),
            ('employee', '员工')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

# 考勤类型编辑表单
class AttendanceTypeEditForm(forms.ModelForm):
    class Meta:
        model = AttendanceType
        fields = ['type_name', 'description']
        widgets = {
            'type_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }