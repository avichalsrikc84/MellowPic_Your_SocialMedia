from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Post, Like, Comment, Follow, Profile, Message
from .forms import PostForm, ProfileForm
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.models import User

def signup_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")  # ✅ NEW
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        # 🔒 validations
        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return redirect("signup")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return redirect("signup")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered.")
            return redirect("signup")

        # ✅ create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1
        )

        # =========================
        # ✉️ REAL EMAIL SEND
        # =========================
        try:
            send_mail(
                subject="Welcome to Mellowpic 🎉",
                message=f"""
Hi {user.username},

Welcome to Mellowpic 🚀

Your account has been created successfully.
Start posting and connecting!

— Team Mellowpic ❤️
""",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception as e:
            print("Email error:", e)

        # ✅ login
        login(request, user)
        messages.success(request, "Account created successfully!")

        return redirect("feed")

    return render(request, "social/signup.html")

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request, "Invalid username or password.")
            return redirect("login")

        login(request, user)
        return redirect("feed")

    return render(request, "social/login.html")


def logout_view(request):
    logout(request)
    return redirect("login")

@login_required
def feed(request):
    
    following_user_ids = Follow.objects.filter(
        follower=request.user
    ).values_list("following_id", flat=True)

    posts = Post.objects.filter(
        user__id__in=list(following_user_ids) + [request.user.id]
    ).order_by("-created_at")

    paginator = Paginator(posts, 10)
    page_number = request.GET.get("page")
    posts_page = paginator.get_page(page_number)

    for post in posts_page:
        post.liked_by_user = post.likes.filter(id=request.user.id).exists()
        post.like_count = post.likes.count()
        post.all_comments = Comment.objects.filter(post=post).order_by("-created_at")

    return render(request, "social/feed.html", {"posts": posts_page})

@login_required
def create_post(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)

        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user

            if not post.image and not post.video:
                messages.error(request, "Please upload an image or a video.")
                return redirect("create_post")

            post.save()
            messages.success(request, "Post created successfully!")
            return redirect("feed")

    else:
        form = PostForm()

    return render(request, "social/create_post.html", {"form": form})



@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if post.user != request.user:
        return redirect("feed")

    post.delete()
    return redirect("feed")

@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user in post.likes.all():
        post.likes.remove(request.user)
    else:
        post.likes.add(request.user)

    return redirect("feed")

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == "POST":
        text = request.POST.get("comment", "").strip()

        if text:
            Comment.objects.create(post=post, user=request.user, text=text)

    return redirect("feed")

@login_required
def profile_view(request, username):
    profile_user = get_object_or_404(User, username=username)

    profile_obj, created = Profile.objects.get_or_create(user=profile_user)

    user_posts = Post.objects.filter(user=profile_user).order_by('-created_at')

    followers_count = Follow.objects.filter(following=profile_user).count()
    following_count = Follow.objects.filter(follower=profile_user).count()

    is_following = Follow.objects.filter(
        follower=request.user,
        following=profile_user
    ).exists()

    return render(request, "social/profile.html", {
        "profile_user": profile_user,
        "profile_obj": profile_obj,
        "posts": user_posts,
        "followers_count": followers_count,
        "following_count": following_count,
        "is_following": is_following,
    })


@login_required
def follow_toggle(request, username):
    profile_user = get_object_or_404(User, username=username)

    if profile_user == request.user:
        return redirect("profile", username=username)

    follow_obj = Follow.objects.filter(
        follower=request.user,
        following=profile_user
    )

    if follow_obj.exists():
        follow_obj.delete()
    else:
        Follow.objects.create(follower=request.user, following=profile_user)

    return redirect("profile", username=username)

@login_required
def edit_profile(request):
    profile_obj, created = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile_obj)
        if form.is_valid():
            form.save()
            return redirect("profile", request.user.username)
    else:
        form = ProfileForm(instance=profile_obj)

    return render(request, "social/edit_profile.html", {"form": form})

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render
from .models import Profile, Follow


@login_required
def discover(request):
    query = request.GET.get("q", "").strip()

    users = User.objects.exclude(id=request.user.id)

    # 🔍 SEARCH FILTER (SAFE)
    if query:
        users = users.filter(
            Q(username__icontains=query)
        )

    data = []
    for u in users:
        followers_count = Follow.objects.filter(following=u).count()
        is_following = Follow.objects.filter(follower=request.user, following=u).exists()

        data.append({
            "user": u,
            "followers_count": followers_count,
            "is_following": is_following,
        })

    return render(request, "social/discover.html", {
        "users": [
            type("Obj", (), {
                "username": d["user"].username,
                "profile": d["user"].profile,
                "followers_count": d["followers_count"],
                "is_following": d["is_following"],
            })()
            for d in data
        ],
        "query": query
    })

@login_required
def chat_list(request):
    users = User.objects.exclude(id=request.user.id)
    return render(request, "social/chat_list.html", {"users": users})


@login_required
def chat_room(request, username):
    other_user = get_object_or_404(User, username=username)

    messages_qs = Message.objects.filter(
        sender=request.user, receiver=other_user
    ) | Message.objects.filter(
        sender=other_user, receiver=request.user
    )

    messages_qs = messages_qs.order_by("timestamp")

    return render(request, "social/chat_room.html", {
        "other_user": other_user,
        "messages": messages_qs
    })

from django.shortcuts import redirect, get_object_or_404


@login_required
def follow_user(request, username):
    if request.method == "POST":
        target_user = get_object_or_404(User, username=username)

        if target_user != request.user:
            Follow.objects.get_or_create(
                follower=request.user,
                following=target_user
            )

    return redirect("discover")


@login_required
def unfollow_user(request, username):
    if request.method == "POST":
        target_user = get_object_or_404(User, username=username)

        Follow.objects.filter(
            follower=request.user,
            following=target_user
        ).delete()

    return redirect("discover")


@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    return render(request, "social/post_detail.html", {"post": post})

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)

    # Only the comment owner can delete
    if comment.user != request.user:
        messages.error(request, "You can't delete someone else's comment.")
        return redirect("feed")

    post_id = comment.post.id
    comment.delete()

    messages.success(request, "Comment deleted.")
    return redirect("feed")