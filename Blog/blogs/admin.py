from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    """后台文章管理：列表展示作者与时间，新建时默认作者为当前登录用户。"""

    list_display = ("title", "author", "date_added")
    list_filter = ("author", "date_added")
    search_fields = ("title", "text")
    ordering = ("-date_added",)
    readonly_fields = ("date_added",)
    list_per_page = 10

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        # 超级用户在后台新建文章时，作者默认填自己，避免每次手动选择
        initial.setdefault("author", request.user.pk)
        return initial
