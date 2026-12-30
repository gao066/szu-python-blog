"""Blog 项目的总路由：admin 后台、登录/退出、博客应用。"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="blogs/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("blogs.urls")),
]

admin.site.site_header = "Blog 管理后台"
admin.site.site_title = "Blog 管理后台"
admin.site.index_title = "博客文章与用户管理"
