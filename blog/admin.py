from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timedelta
from .models import User, Post, Comment


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Административная панель для пользователей"""
    list_display = ('username', 'email', 'phone', 'birth_date', 'created_at', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'created_at')
    search_fields = ('username', 'email', 'phone')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = UserAdmin.fieldsets + (
        ('Дополнительная информация', {
            'fields': ('phone', 'birth_date', 'created_at', 'updated_at')
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Дополнительная информация', {
            'fields': ('phone', 'birth_date', 'email')
        }),
    )


class CommentInline(admin.TabularInline):
    """Inline для отображения комментариев в посте"""
    model = Comment
    extra = 0
    readonly_fields = ('author', 'text', 'created_at')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class CreatedDateFilter(admin.SimpleListFilter):
    """Кастомный фильтр по дате создания"""
    title = 'Дата создания'
    parameter_name = 'created_at'

    def lookups(self, request, model_admin):
        return (
            ('today', 'Сегодня'),
            ('yesterday', 'Вчера'),
            ('this_week', 'На этой неделе'),
            ('this_month', 'В этом месяце'),
            ('last_7_days', 'Последние 7 дней'),
            ('last_30_days', 'Последние 30 дней'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'today':
            today = timezone.now().date()
            return queryset.filter(created_at__date=today)

        elif self.value() == 'yesterday':
            yesterday = timezone.now().date() - timedelta(days=1)
            return queryset.filter(created_at__date=yesterday)

        elif self.value() == 'this_week':
            today = timezone.now().date()
            start_of_week = today - timedelta(days=today.weekday())
            return queryset.filter(created_at__date__gte=start_of_week)

        elif self.value() == 'this_month':
            today = timezone.now().date()
            start_of_month = today.replace(day=1)
            return queryset.filter(created_at__date__gte=start_of_month)

        elif self.value() == 'last_7_days':
            days_ago = timezone.now() - timedelta(days=7)
            return queryset.filter(created_at__gte=days_ago)

        elif self.value() == 'last_30_days':
            days_ago = timezone.now() - timedelta(days=30)
            return queryset.filter(created_at__gte=days_ago)

        return queryset


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """Административная панель для постов"""
    list_display = ('title', 'author_link', 'comments_count', 'created_at', 'updated_at')
    list_filter = (CreatedDateFilter, 'author', 'created_at')
    search_fields = ('title', 'text', 'author__username')
    readonly_fields = ('created_at', 'updated_at', 'author_link', 'comments_count_display')
    inlines = [CommentInline]

    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'text', 'image', 'author_link')
        }),
        ('Статистика', {
            'fields': ('comments_count_display', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def author_link(self, obj):
        """Ссылка на автора поста"""
        if obj.author:
            url = reverse('admin:blog_user_change', args=[obj.author.id])
            return format_html('<a href="{}">{}</a>', url, obj.author.username)
        return "-"

    author_link.short_description = 'Автор'
    author_link.admin_order_field = 'author'

    def comments_count(self, obj):
        """Количество комментариев в списке"""
        return obj.comments.count()

    comments_count.short_description = 'Комментарии'

    def comments_count_display(self, obj):
        """Количество комментариев в детальном view"""
        count = obj.comments.count()
        url = reverse('admin:blog_comment_changelist') + f'?post__id__exact={obj.id}'
        return format_html('<a href="{}">{} комментариев</a>', url, count)

    comments_count_display.short_description = 'Количество комментариев'

    def get_queryset(self, request):
        """Оптимизация запросов с prefetch_related"""
        return super().get_queryset(request).select_related('author').prefetch_related('comments')

    def save_model(self, request, obj, form, change):
        """Автоматическое назначение автора при создании"""
        if not change:  # Если это создание нового объекта
            obj.author = request.user
        super().save_model(request, obj, form, change)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Административная панель для комментариев"""
    list_display = ('truncated_text', 'author_link', 'post_link', 'created_at')
    list_filter = ('created_at', 'author', 'post')
    search_fields = ('text', 'author__username', 'post__title')
    readonly_fields = ('created_at', 'updated_at', 'author_link', 'post_link')

    fieldsets = (
        ('Содержание', {
            'fields': ('text', 'author_link', 'post_link')
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def truncated_text(self, obj):
        """Сокращенный текст комментария для списка"""
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text

    truncated_text.short_description = 'Текст комментария'

    def author_link(self, obj):
        """Ссылка на автора комментария"""
        if obj.author:
            url = reverse('admin:blog_user_change', args=[obj.author.id])
            return format_html('<a href="{}">{}</a>', url, obj.author.username)
        return "-"

    author_link.short_description = 'Автор'
    author_link.admin_order_field = 'author'

    def post_link(self, obj):
        """Ссылка на пост"""
        if obj.post:
            url = reverse('admin:blog_post_change', args=[obj.post.id])
            return format_html('<a href="{}">{}</a>', url, obj.post.title)
        return "-"

    post_link.short_description = 'Пост'
    post_link.admin_order_field = 'post'

    def get_queryset(self, request):
        """Оптимизация запросов"""
        return super().get_queryset(request).select_related('author', 'post')


# Настройки админ-панели
admin.site.site_header = 'Администрирование Блога'
admin.site.site_title = 'Блог'
admin.site.index_title = 'Управление контентом'