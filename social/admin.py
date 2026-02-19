from django.contrib import admin
from .models import Profile, Post, Like, Follow, Comment

admin.site.register(Comment)
admin.site.register(Profile)
admin.site.register(Post)
admin.site.register(Like)
admin.site.register(Follow)
