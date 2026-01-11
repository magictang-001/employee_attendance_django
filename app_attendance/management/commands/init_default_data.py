from django.core.management.base import BaseCommand
from app_attendance.models import User, AttendanceType

class Command(BaseCommand):
    help = '初始化考勤系统默认数据'

    def handle(self, *args, **options):
        # 1. 初始化考勤类型
        if AttendanceType.objects.count() == 0:
            default_types = [
                {'type_name': '上班打卡', 'description': '员工日常上班签到', 'is_active': True},
                {'type_name': '下班打卡', 'description': '员工日常下班签退', 'is_active': True},
                {'type_name': '事假', 'description': '个人事务请假', 'is_active': True},
                {'type_name': '病假', 'description': '疾病就医请假', 'is_active': True},
                {'type_name': '年假', 'description': '年度带薪休假', 'is_active': True},
            ]
            for type_data in default_types:
                AttendanceType.objects.create(**type_data)
            self.stdout.write(self.style.SUCCESS('考勤类型初始化成功'))

        # 2. 初始化测试HR用户
        if not User.objects.filter(username='hr').exists():
            User.objects.create_user(
                username='hr',
                password='123456',
                real_name='人力资源专员',
                department='人力资源部',
                role='hr'
            )
            self.stdout.write(self.style.SUCCESS('HR测试用户创建成功（用户名：hr，密码：123456）'))

        # 3. 初始化测试普通员工用户
        if not User.objects.filter(username='employee').exists():
            User.objects.create_user(
                username='employee',
                password='123456',
                real_name='普通员工张三',
                department='技术部',
                role='employee'
            )
            self.stdout.write(self.style.SUCCESS('普通员工测试用户创建成功（用户名：employee，密码：123456）'))