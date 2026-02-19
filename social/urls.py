from django.urls import path
from . import views

urlpatterns = [
    path("", views.feed, name="feed"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("post/new/", views.create_post, name="create_post"),
    path("like/<int:post_id>/", views.like_post, name="like_post"),
    path("comment/<int:post_id>/", views.add_comment, name="add_comment"),
    path("discover/", views.discover, name="discover"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("profile/<str:username>/", views.profile_view, name="profile"),
    path("follow/<str:username>/", views.follow_user, name="follow"),
    path("unfollow/<str:username>/", views.unfollow_user, name="unfollow"),
    path("chats/", views.chat_list, name="chat_list"),
    path("chat/<str:username>/", views.chat_room, name="chat_room"),
    path("post/delete/<int:post_id>/", views.delete_post, name="delete_post"),
    path("post/<int:post_id>/", views.post_detail, name="post_detail"),
    path("comment/delete/<int:comment_id>/", views.delete_comment, name="delete_comment"),

]

