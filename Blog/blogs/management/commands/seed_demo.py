"""初始化课程演示数据：三个账号 + 五篇按时间分布的文章。

用法：
    python manage.py seed_demo
    python manage.py seed_demo --no-admin-posts   # 管理员的两篇短帖改由 admin 后台手动发布

命令是幂等的：已存在的用户不会被重置密码，已存在（同作者同标题）的文章不会重复创建。
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from blogs.models import BlogPost

User = get_user_model()

DEMO_USERS = [
    ("admin", "Admin@2026", {"email": "admin@example.com", "is_staff": True, "is_superuser": True}),
    ("alice", "Alice@2026", {"email": "alice@example.com"}),
    ("bob", "Bob@2026", {"email": "bob@example.com"}),
]

DEMO_POSTS = [
    (
        "博客开张了",
        "admin",
        "欢迎来到 Blog！这是用 Django 搭建的课程小项目，所有文章公开可读，登录后可以发布和编辑自己的文章。",
        timedelta(days=4),
    ),
    (
        "第一次用 Django 写博客",
        "alice",
        "从模型、路由到模板，第一次把 MTV 三层串起来。把文章列表按发布时间排序，是这次学到最直观的一课。",
        timedelta(days=3),
    ),
    (
        "我的第一篇博客",
        "bob",
        "注册账号之后，我也能在这里写文章了。编辑页面只会对作者本人开放，这个设计很合理。",
        timedelta(days=2),
    ),
    (
        "表单校验的几个细节",
        "alice",
        "标题和正文都会先去掉首尾空白再校验；作者字段不在表单里，而是由视图直接赋值为当前登录用户，避免被伪造。",
        timedelta(days=1),
    ),
    (
        "本站使用说明",
        "admin",
        "未登录可以浏览全部文章；登录后点击“写文章”发布内容。每篇文章只能由作者本人编辑，其他人访问编辑链接会收到 403。",
        timedelta(hours=5),
    ),
]


class Command(BaseCommand):
    help = "创建课程演示账号（admin / alice / bob）与示例文章。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-admin-posts",
            action="store_true",
            help="跳过 admin 用户的两篇短帖（用于改为在 /admin/ 后台手动发布）。",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        created_users = 0
        for username, password, extra in DEMO_USERS:
            user, created = User.objects.get_or_create(username=username, defaults=extra)
            if created:
                user.set_password(password)
                user.save()
                created_users += 1
            users[username] = user

        now = timezone.now()
        created_posts = 0
        for title, username, text, delta in DEMO_POSTS:
            if options["no_admin_posts"] and username == "admin":
                continue
            post, created = BlogPost.objects.get_or_create(
                title=title, author=users[username], defaults={"text": text}
            )
            if created:
                # auto_now_add 会忽略传入值，用 update 回填为便于演示排序的历史时间
                BlogPost.objects.filter(pk=post.pk).update(date_added=now - delta)
                created_posts += 1

        self.stdout.write(self.style.SUCCESS(f"演示数据就绪：新增用户 {created_users} 个，新增文章 {created_posts} 篇。"))
        self.stdout.write("演示账号：admin / Admin@2026（超级用户），alice / Alice@2026，bob / Bob@2026")
