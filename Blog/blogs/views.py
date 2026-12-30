from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostForm
from .models import BlogPost


def index(request):
    """首页：公开访问，按发布时间从早到晚展示全部文章。"""
    posts = BlogPost.objects.select_related("author").order_by("date_added")
    return render(request, "blogs/index.html", {"posts": posts})


def post_detail(request, pk):
    """文章详情：公开访问，未登录用户同样可以阅读全文。"""
    post = get_object_or_404(BlogPost.objects.select_related("author"), pk=pk)
    return render(request, "blogs/post_detail.html", {"post": post})


@login_required
def post_new(request):
    """发布新文章：仅登录用户可用，作者固定为当前登录用户。"""
    if request.method == "POST":
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user  # 不从表单读取 author，防止伪造作者
            post.save()
            messages.success(request, "文章发布成功。")
            return redirect(post)
    else:
        form = BlogPostForm()
    return render(
        request,
        "blogs/post_form.html",
        {"form": form, "page_title": "写新文章", "submit_label": "发布文章"},
    )


@login_required
def post_edit(request, pk):
    """编辑文章：仅作者本人可编辑；在处理表单之前先校验归属。"""
    post = get_object_or_404(BlogPost.objects.select_related("author"), pk=pk)
    if post.author_id != request.user.id:
        # 已登录但不是作者：直接拒绝，不进入表单处理逻辑
        raise PermissionDenied("只能编辑自己发布的文章。")

    if request.method == "POST":
        form = BlogPostForm(request.POST, instance=post)
        if form.is_valid():
            post = form.save()
            messages.success(request, "文章修改成功。")
            return redirect(post)
    else:
        form = BlogPostForm(instance=post)
    return render(
        request,
        "blogs/post_form.html",
        {
            "form": form,
            "post": post,
            "page_title": "编辑文章",
            "submit_label": "保存修改",
        },
    )
