from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """博客文章：标题、正文、发布时间，并归属于某个注册用户。"""

    title = models.CharField("标题", max_length=200)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布时间", auto_now_add=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_posts",
        verbose_name="作者",
    )

    class Meta:
        # 按发布时间从早到晚排序（chronological order）
        ordering = ["date_added"]
        verbose_name = "博客文章"
        verbose_name_plural = "博客文章"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blogs:detail", kwargs={"pk": self.pk})
