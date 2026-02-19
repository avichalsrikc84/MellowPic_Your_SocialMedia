from django import forms
from .models import Post, Profile


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["image", "video", "caption"]

        widgets = {
            "caption": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Write a caption...",
                "rows": 2
            }),
        }

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["profile_pic", "bio"]

        widgets = {
            "bio": forms.Textarea(attrs={
                "class": "w-full min-h-[120px] rounded-2xl px-4 py-3 "
                         "bg-white/70 dark:bg-white/5 "
                         "border border-black/10 dark:border-white/10 "
                         "text-gray-900 dark:text-white "
                         "placeholder:text-gray-400 dark:placeholder:text-gray-500 "
                         "focus:outline-none focus:ring-4 focus:ring-black/10 dark:focus:ring-white/10",
                "placeholder": "Write something about yourself..."
            }),
        }

    profile_pic = forms.ImageField(required=False, widget=forms.ClearableFileInput(attrs={
        "class": "block w-full text-sm font-semibold text-gray-700 dark:text-gray-200 "
                 "file:mr-4 file:py-2 file:px-4 "
                 "file:rounded-full file:border-0 "
                 "file:text-sm file:font-extrabold "
                 "file:bg-gray-900 file:text-white "
                 "dark:file:bg-white dark:file:text-black "
                 "hover:file:opacity-90 transition"
    }))