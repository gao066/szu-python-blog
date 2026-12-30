# Blog — Django 课程小项目（19-1 Blog + 19-5 Protected Blog）

> 仓库地址：<https://github.com/gao066/szu-python-blog>

一个用 Django 5.2 实现的简洁博客系统：所有人都能浏览文章，登录用户可以发布文章并编辑**自己**的文章；非作者访问编辑链接会被拒绝（HTTP 403）。项目内置 29 个自动化测试与演示数据命令，并附带按深圳大学实验报告模板排版的 LaTeX 实验报告。

## 功能清单

| 编号 | 要求 | 实现情况 |
| --- | --- | --- |
| 19-1 | 新建 Django 项目 `Blog`，应用 `blogs`，模型 `BlogPost(title, text, date_added)` | ✅ `Blog/` 项目、`blogs/` 应用、`blogs/models.py` |
| 19-1 | 创建超级用户，在 admin 后台发布短帖 | ✅ `/admin/` 已注册 `BlogPost`，列表展示标题/作者/时间，新建时作者默认当前用户 |
| 19-1 | 首页按时间顺序展示全部文章 | ✅ `/` 按 `date_added` **从早到晚**（chronological）排列，匿名可访问 |
| 19-1 | 新建文章表单与编辑文章表单，且表单可用 | ✅ `/post/new/` 与 `/post/<pk>/edit/` 共用 `BlogPostForm`，创建、编辑、校验均已实测 |
| 19-5 | 每篇文章关联一个用户 | ✅ `BlogPost.author = ForeignKey(AUTH_USER_MODEL, on_delete=CASCADE)` |
| 19-5 | 所有文章公开可读 | ✅ 首页、详情页均无登录限制 |
| 19-5 | 仅登录用户可发帖、编辑 | ✅ `post_new`、`post_edit` 使用 `@login_required`，匿名访问跳转登录页并带 `next` |
| 19-5 | 编辑前校验是作者本人 | ✅ `post_edit` 在 `GET`/`POST` 处理表单之前比较 `post.author_id` 与 `request.user.id`，非作者抛出 `PermissionDenied`（403） |

**额外完成**：文章详情页、登录/退出、中文表单校验提示、自定义 403/404 页面、`seed_demo` 演示数据命令、响应式样式、29 个单元测试。

## 技术栈

- Python 3.13.14
- Django 5.2.20（SQLite、Django 内置认证、模板系统）
- 测试：`django.test.TestCase`（29 个用例）
- 报告：LaTeX（XeLaTeX，SZU 实验报告模板）

## 目录结构

```text
.
├── Blog/                          # Django 项目根目录
│   ├── manage.py
│   ├── Blog/                      # 项目配置包
│   │   ├── settings.py            # 应用注册、时区/语言、登录跳转、环境变量密钥
│   │   ├── urls.py                # /admin/、/accounts/login|logout/、引入 blogs.urls
│   │   ├── asgi.py
│   │   └── wsgi.py
│   └── blogs/                     # 博客应用
│       ├── models.py              # BlogPost：title / text / date_added / author
│       ├── forms.py               # BlogPostForm：只暴露 title、text；中文校验提示
│       ├── views.py               # index / post_detail / post_new / post_edit
│       ├── urls.py                # 4 条路由（app_name="blogs"）
│       ├── admin.py               # BlogPostAdmin：list_display / 搜索 / 过滤
│       ├── tests.py               # 29 个自动化测试
│       ├── migrations/            # 0001_initial.py
│       ├── management/commands/
│       │   └── seed_demo.py       # 幂等的演示账号与示例文章初始化命令
│       ├── static/blogs/style.css # 页面样式
│       └── templates/
│           ├── 403.html, 404.html
│           └── blogs/             # base / index / post_detail / post_form / login
├── report/
│   ├── main.tex                   # 实验报告（严格基于 SZU 模板）
│   ├── main.pdf                   # 编译结果
│   └── figs/                      # 架构图与运行截图
├── requirements.txt               # 依赖清单
├── .gitignore
└── README.md
```

## 数据模型

```python
class BlogPost(models.Model):
    title = models.CharField("标题", max_length=200)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布时间", auto_now_add=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                               related_name="blog_posts", verbose_name="作者")

    class Meta:
        ordering = ["date_added"]   # 从早到晚
```

- 用户直接使用 Django 内置 `auth.User`，未自建用户表。
- 文章与用户为多对一：一个用户可以有多篇文章，一篇文章只有一个作者；删除用户时其文章级联删除。
- 首页和详情页查询使用 `select_related("author")`，避免列表渲染时逐条查询作者（N+1）。

## 路由与权限

| 方法 | 路径 | 视图 | 权限 | 说明 |
| --- | --- | --- | --- | --- |
| GET | `/` | `index` | 公开 | 全部文章，按 `date_added` 升序 |
| GET | `/post/<int:pk>/` | `post_detail` | 公开 | 文章详情，不存在返回 404 |
| GET/POST | `/post/new/` | `post_new` | 登录 | 新建文章，作者强制为当前用户；匿名跳转 `/accounts/login/?next=/post/new/` |
| GET/POST | `/post/<int:pk>/edit/` | `post_edit` | 登录且为作者 | 非作者返回 403；不存在返回 404 |
| GET/POST | `/accounts/login/` | `LoginView` | 公开 | 已登录用户自动跳回首页；支持 `next` |
| POST | `/accounts/logout/` | `LogoutView` | 登录 | Django 5 的退出仅接受 POST（GET 返回 405） |
| — | `/admin/` | Django Admin | 后台账号 | 文章与用户管理 |

权限设计要点：

1. **认证**：`@login_required` 负责“是否登录”，未登录一律 302 到登录页并保留 `next`。
2. **授权**：编辑视图先取文章，再比较 `post.author_id` 与 `request.user.id`，不属于本人立即 `PermissionDenied`，**之后**才读取 `request.POST` 并构造表单。
3. **防伪造**：`BlogPostForm.Meta.fields` 只包含 `title`、`text`；新建时由视图写入 `post.author = request.user`，请求里即使附带 `author=2` 也会被忽略。
4. **边界**：标题/正文去首尾空白后非空才允许提交；不存在的文章返回 404；模板层“编辑”按钮仅对作者显示，但只作为体验优化，不承担安全职责。

> 排序说明：作业原文为 “in chronological order”，本项目按字面实现为 `date_added` **升序（最早在前）**。若需要博客常见的“最新在前”，只需把 `Meta.ordering` 与 `views.index` 中的 `order_by("date_added")` 改为 `-date_added`，并在报告/文档中同步说明即可。

## 快速开始

```bash
# 1. 创建并激活虚拟环境（Windows PowerShell / CMD）
python -m venv .venv
.venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 初始化数据库
cd Blog
python manage.py migrate

# 4. 导入演示账号与示例文章（幂等，可重复执行）
python manage.py seed_demo
# 若想自己通过 admin 后台发布文章，可用：
# python manage.py seed_demo --no-admin-posts

# 5. 启动开发服务器
python manage.py runserver
```

浏览器访问 <http://127.0.0.1:8000/>；后台 <http://127.0.0.1:8000/admin/>。

### 演示账号（仅本地教学使用）

| 用户名 | 密码 | 角色 | 说明 |
| --- | --- | --- | --- |
| `admin` | `Admin@2026` | 超级用户 | 可登录 admin 后台；前台同样只能编辑自己的文章 |
| `alice` | `Alice@2026` | 普通用户 | 种子文章 2 篇 |
| `bob` | `Bob@2026` | 普通用户 | 种子文章 1 篇 |

也可以不用 `seed_demo`，手动执行 `python manage.py createsuperuser` 并在后台新建用户。

### 演示数据说明

`seed_demo` 会创建：

- 3 个账号：`admin`（superuser）、`alice`、`bob`；
- 5 篇文章，通过 `QuerySet.update()` 回填 `date_added` 为 4 天前 ~ 5 小时前，覆盖 admin / alice / bob 三个作者：

| 时间 | 作者 | 标题 |
| --- | --- | --- |
| 4 天前 | admin | 博客开张了 |
| 3 天前 | alice | 第一次用 Django 写博客 |
| 2 天前 | bob | 我的第一篇博客 |
| 1 天前 | alice | 表单校验的几个细节 |
| 5 小时前 | admin | 本站使用说明 |

命令幂等：已存在的用户不会重置密码，同作者同标题的文章不会重复创建。数据库文件 `Blog/db.sqlite3` 不纳入版本控制，任何克隆者执行 `migrate` + `seed_demo` 即可还原相同的初始状态。

## 测试

```bash
cd Blog
python manage.py test -v 2
```

当前结果：**Ran 29 tests — OK**。覆盖范围：

- `BlogPostModelTests`（5）：`__str__`、默认升序、作者关系、`date_added` 自动写入、`get_absolute_url`
- `PublicPageTests`（4）：首页公开且按时间排序、详情页公开、匿名不显示编辑/发帖入口、404
- `NewPostTests`（6）：匿名跳转登录与拒绝提交、登录可打开发帖页、发帖成功且作者正确、伪造 `author` 无效、空白输入报错
- `EditPostTests`（9）：匿名跳转登录与拒绝提交、仅作者看到编辑入口、作者打开/保存编辑、非法编辑不覆盖原文、非作者 GET/POST 均 403 且数据不变、404
- `LoginLogoutTests`（3）：登录后按 `next` 跳转、密码错误提示、退出仅接受 POST 并回到首页
- `AdminSiteTests`（2）：后台需要登录、超级用户可在后台看到文章列表

## 实验报告

报告位于 `report/main.tex`（编译产物 `report/main.pdf`），严格使用深圳大学实验报告 LaTeX 模板：封面、正文五节（Objectives / Overview / Implementations / Results / Discussion，含环境与复现步骤、本人贡献与代码仓库位置）、批阅页。

编译方式：上传 `report/` 目录到 Overleaf，将 Compiler 设为 **XeLaTeX** 并编译两次；本地也可使用 Tectonic / TeX Live 的 `xelatex`。字体优先使用模板指定的 `Noto Serif CJK SC`；本地缺少该字体时，若存在 `report/fonts/` 下的 Noto Serif SC 则使用之，否则回退到 `SimSun`（`report/fonts/` 体积较大，未纳入版本控制，Overleaf 编译不需要）。

报告成品共 7 页：封面 1 页 + 正文 5 页 + 指导教师批阅页 1 页，满足“正文不超过 5 页”的要求。

## 已知局限与改进方向

- 未提供自助注册页，新用户由 admin 后台或 `seed_demo` 创建（可按需接入 `django-allauth` 或自写注册视图）。
- 暂无文章分页、搜索、删除、Markdown 渲染与评论功能。
- 使用 SQLite 与 Django 开发服务器，适合课程演示，不适合直接部署生产。
- `SECRET_KEY` 已支持环境变量覆盖，但默认值仅用于本地开发；生产部署应设置 `DJANGO_DEBUG=0`、独立密钥、HTTPS 与静态文件服务。
