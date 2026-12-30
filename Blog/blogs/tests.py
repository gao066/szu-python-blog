from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import BlogPostForm
from .models import BlogPost

User = get_user_model()
PASSWORD = "Teach@2026!"


class BlogDataMixin:
    """构造两个普通用户和三篇文章，作为各测试类的公共数据。"""

    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice", password=PASSWORD)
        cls.bob = User.objects.create_user(username="bob", password=PASSWORD)

        cls.old_post = BlogPost.objects.create(title="最早的文章", text="第一篇正文。", author=cls.alice)
        cls.mid_post = BlogPost.objects.create(title="中间的文章", text="第二篇正文。", author=cls.bob)
        cls.new_post = BlogPost.objects.create(title="最新的文章", text="第三篇正文。", author=cls.alice)

        # auto_now_add 只能写入当前时间；这里用 update 回填为可区分的过去时间，便于验证排序
        now = timezone.now()
        BlogPost.objects.filter(pk=cls.old_post.pk).update(date_added=now - timedelta(days=3))
        BlogPost.objects.filter(pk=cls.mid_post.pk).update(date_added=now - timedelta(days=2))
        BlogPost.objects.filter(pk=cls.new_post.pk).update(date_added=now - timedelta(days=1))


class BlogPostModelTests(BlogDataMixin, TestCase):
    def test_str_returns_title(self):
        self.assertEqual(str(self.old_post), "最早的文章")

    def test_default_ordering_is_chronological(self):
        titles = list(BlogPost.objects.values_list("title", flat=True))
        self.assertEqual(titles, ["最早的文章", "中间的文章", "最新的文章"])

    def test_author_relation(self):
        self.assertEqual(self.old_post.author, self.alice)
        self.assertEqual(self.alice.blog_posts.count(), 2)
        self.assertEqual(self.bob.blog_posts.count(), 1)

    def test_date_added_is_set_automatically(self):
        self.assertIsNotNone(self.old_post.date_added)

    def test_get_absolute_url(self):
        self.assertEqual(self.old_post.get_absolute_url(), f"/post/{self.old_post.pk}/")


class PublicPageTests(BlogDataMixin, TestCase):
    def test_home_page_is_public_and_shows_posts_in_chronological_order(self):
        response = self.client.get(reverse("blogs:index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["posts"]), [self.old_post, self.mid_post, self.new_post])
        # 页面上三篇文章标题都出现，且按时间从早到晚先后排列
        html = response.content.decode()
        self.assertLess(html.index(self.old_post.title), html.index(self.mid_post.title))
        self.assertLess(html.index(self.mid_post.title), html.index(self.new_post.title))

    def test_detail_page_is_public(self):
        response = self.client.get(reverse("blogs:detail", args=[self.old_post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.old_post.title)
        self.assertContains(response, self.old_post.text)
        self.assertContains(response, "作者 alice")

    def test_anonymous_visitors_do_not_see_edit_links(self):
        index = self.client.get(reverse("blogs:index"))
        self.assertNotContains(index, reverse("blogs:edit", args=[self.old_post.pk]))
        # 页面上只有“登录后写文章”的登录链接（带 next 参数），不应出现发帖表单入口
        self.assertNotContains(index, 'href="/post/new/"')
        self.assertContains(index, f"{reverse('login')}?next={reverse('blogs:new')}")
        detail = self.client.get(reverse("blogs:detail", args=[self.old_post.pk]))
        self.assertNotContains(detail, reverse("blogs:edit", args=[self.old_post.pk]))

    def test_missing_post_returns_404(self):
        response = self.client.get(reverse("blogs:detail", args=[99999]))
        self.assertEqual(response.status_code, 404)


class NewPostTests(BlogDataMixin, TestCase):
    def test_anonymous_new_post_redirects_to_login(self):
        response = self.client.get(reverse("blogs:new"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('blogs:new')}")

    def test_anonymous_post_submit_is_rejected(self):
        before = BlogPost.objects.count()
        response = self.client.post(reverse("blogs:new"), {"title": "匿名文章", "text": "不应写入"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BlogPost.objects.count(), before)

    def test_logged_in_user_can_open_write_page(self):
        self.client.force_login(self.alice)
        index = self.client.get(reverse("blogs:index"))
        self.assertContains(index, reverse("blogs:new"))
        response = self.client.get(reverse("blogs:new"))
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.context["form"], BlogPostForm)
        self.assertContains(response, 'name="title"')
        self.assertContains(response, 'name="text"')

    def test_logged_in_user_can_create_post(self):
        self.client.force_login(self.alice)
        before = BlogPost.objects.count()
        response = self.client.post(reverse("blogs:new"), {"title": "我的新文章", "text": "这是正文。"})
        self.assertEqual(BlogPost.objects.count(), before + 1)
        post = BlogPost.objects.get(title="我的新文章")
        self.assertEqual(post.author, self.alice)
        self.assertIsNotNone(post.date_added)
        self.assertRedirects(response, reverse("blogs:detail", args=[post.pk]))

    def test_author_field_cannot_be_forged_by_form(self):
        self.client.force_login(self.alice)
        self.client.post(
            reverse("blogs:new"),
            {"title": "伪造作者测试", "text": "正文", "author": self.bob.pk},
        )
        post = BlogPost.objects.get(title="伪造作者测试")
        self.assertEqual(post.author, self.alice)

    def test_blank_title_and_text_are_rejected(self):
        self.client.force_login(self.alice)
        before = BlogPost.objects.count()
        response = self.client.post(reverse("blogs:new"), {"title": "   ", "text": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogPost.objects.count(), before)
        self.assertIn("title", response.context["form"].errors)
        self.assertIn("text", response.context["form"].errors)
        self.assertContains(response, "标题不能为空")


class EditPostTests(BlogDataMixin, TestCase):
    def setUp(self):
        self.edit_url = reverse("blogs:edit", args=[self.old_post.pk])

    def test_anonymous_edit_is_redirected_to_login(self):
        response = self.client.get(self.edit_url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.edit_url}")

    def test_anonymous_edit_post_submit_is_rejected(self):
        response = self.client.post(self.edit_url, {"title": "被匿名篡改", "text": "x"})
        self.assertEqual(response.status_code, 302)
        self.old_post.refresh_from_db()
        self.assertEqual(self.old_post.title, "最早的文章")

    def test_edit_links_are_only_shown_to_the_author(self):
        self.client.force_login(self.alice)
        index = self.client.get(reverse("blogs:index"))
        self.assertContains(index, reverse("blogs:edit", args=[self.old_post.pk]))
        self.assertNotContains(index, reverse("blogs:edit", args=[self.mid_post.pk]))

        self.client.force_login(self.bob)
        index = self.client.get(reverse("blogs:index"))
        self.assertNotContains(index, reverse("blogs:edit", args=[self.old_post.pk]))
        self.assertContains(index, reverse("blogs:edit", args=[self.mid_post.pk]))

    def test_author_can_open_edit_page_prefilled(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.old_post.title)
        self.assertContains(response, self.old_post.text)

    def test_author_can_update_own_post(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.edit_url, {"title": "修改后的标题", "text": "修改后的正文。"})
        self.assertRedirects(response, reverse("blogs:detail", args=[self.old_post.pk]))
        self.old_post.refresh_from_db()
        self.assertEqual(self.old_post.title, "修改后的标题")
        self.assertEqual(self.old_post.text, "修改后的正文。")
        self.assertEqual(self.old_post.author, self.alice)
        self.assertEqual(BlogPost.objects.count(), 3)

    def test_invalid_edit_keeps_original_content(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.edit_url, {"title": " ", "text": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.old_post.refresh_from_db()
        self.assertEqual(self.old_post.title, "最早的文章")
        self.assertEqual(self.old_post.text, "第一篇正文。")

    def test_other_user_cannot_open_edit_page(self):
        self.client.force_login(self.bob)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_submit_edit(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.edit_url, {"title": "越权修改", "text": "越权正文"})
        self.assertEqual(response.status_code, 403)
        self.old_post.refresh_from_db()
        self.assertEqual(self.old_post.title, "最早的文章")
        self.assertEqual(self.old_post.text, "第一篇正文。")
        self.assertEqual(self.old_post.author, self.alice)

    def test_editing_missing_post_returns_404(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("blogs:edit", args=[99999]))
        self.assertEqual(response.status_code, 404)


class LoginLogoutTests(BlogDataMixin, TestCase):
    def test_login_with_next_redirects_to_write_page(self):
        response = self.client.post(
            reverse("login"),
            {"username": "alice", "password": PASSWORD, "next": reverse("blogs:new")},
        )
        self.assertRedirects(response, reverse("blogs:new"))

    def test_wrong_password_shows_error(self):
        response = self.client.post(reverse("login"), {"username": "alice", "password": "wrong-password"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "用户名或密码不正确")

    def test_logout_requires_post_and_returns_home(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("blogs:index"))
        response = self.client.get(reverse("blogs:new"))
        self.assertEqual(response.status_code, 302)


class AdminSiteTests(BlogDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin = User.objects.create_superuser(username="admin", password=PASSWORD, email="admin@example.com")

    def test_admin_requires_login(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_superuser_sees_posts_in_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get("/admin/blogs/blogpost/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "最早的文章")
        self.assertContains(response, "作者")
        self.assertContains(response, "alice")
