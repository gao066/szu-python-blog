from django.urls import path

from . import views

app_name = "blogs"

urlpatterns = [
    path("", views.index, name="index"),
    path("post/new/", views.post_new, name="new"),
    path("post/<int:pk>/", views.post_detail, name="detail"),
    path("post/<int:pk>/edit/", views.post_edit, name="edit"),
]
