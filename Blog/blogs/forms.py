from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """新建与编辑文章共用的表单：只暴露 title 与 text，作者由视图赋值。"""

    class Meta:
        model = BlogPost
        fields = ["title", "text"]
        labels = {"title": "标题", "text": "正文"}
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "请输入文章标题",
                    "maxlength": 200,
                }
            ),
            "text": forms.Textarea(
                attrs={
                    "class": "input textarea",
                    "rows": 10,
                    "placeholder": "请输入文章正文",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 统一为中文提示：空白输入在字段必填校验阶段就会被拦下
        self.fields["title"].error_messages["required"] = "标题不能为空。"
        self.fields["text"].error_messages["required"] = "正文不能为空。"

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("标题不能为空。")
        return title

    def clean_text(self):
        text = self.cleaned_data["text"].strip()
        if not text:
            raise forms.ValidationError("正文不能为空。")
        return text
