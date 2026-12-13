from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.contrib.auth.decorators import login_required

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, UserForm
from .models import Category, Comment, Post, User


def filtered_select_posts(posts=None, only_published=True):
    if posts is None:
        posts = Post.objects.all()

    posts = posts.select_related('author', 'category', 'location')

    if only_published:
        posts = posts.filter(
            is_published=True,
            pub_date__lte=now(),
            category__is_published=True
        )

    return posts


def add_comment_count(posts):
    return posts.annotate(
        comment_count=Count('comments')
    ).order_by(*Post._meta.ordering)


def paginate_posts(request, posts):
    paginator = Paginator(posts, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def index(request):
    posts = filtered_select_posts()
    posts = add_comment_count(posts)

    return render(request, 'blog/index.html', {
        'page_obj': paginate_posts(request, posts)
    })


def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        post = get_object_or_404(
            filtered_select_posts(),
            id=post_id
        )

    comments = post.comments.select_related('author')

    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': CommentForm()
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True
    )

    posts = filtered_select_posts(category.posts)
    posts = add_comment_count(posts)

    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate_posts(request, posts)
    })


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    posts = filtered_select_posts(
        profile_user.posts,
        only_published=request.user != profile_user
    )
    posts = add_comment_count(posts)

    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_posts(request, posts)
    })


@login_required
def edit_profile(request):
    form = UserForm(
        request.POST or None,
        instance=request.user
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(
        request.POST or None,
        request.FILES or None
    )

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()

        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    form = PostForm(instance=post)

    return render(request, 'blog/create.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.user != post.author:
        post = get_object_or_404(
            filtered_select_posts(),
            id=post_id
        )

    form = CommentForm(request.POST or None)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()

    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)

    form = CommentForm(
        request.POST or None,
        instance=comment
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment
    })


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        id=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/comment.html', {
        'comment': comment
    })
