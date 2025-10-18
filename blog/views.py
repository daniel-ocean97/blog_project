from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.db.models import Count
from .models import Post, Comment
from .serializers import (UserRegistrationSerializer, UserSerializer,
                          PostSerializer, PostListSerializer, CommentSerializer)
from .permissions import UserPermission, PostPermission, CommentPermission

User = get_user_model()


class UserRegistrationView(APIView):
    """View для регистрации пользователей"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'message': 'Пользователь успешно зарегистрирован',
                'user_id': user.id
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet для пользователей"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [UserPermission]  # Используем кастомные права

    def get_queryset(self):
        """Фильтрация queryset в зависимости от действий"""
        if self.action == 'list':
            return User.objects.annotate(
                posts_count=Count('posts')
            ).only('id', 'username', 'created_at')
        return User.objects.all()

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        """Получение информации о текущем пользователе"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)


class PostViewSet(viewsets.ModelViewSet):
    """ViewSet для постов"""
    permission_classes = [PostPermission]  # Используем кастомные права

    def get_queryset(self):
        """Оптимизация запросов с prefetch_related"""
        queryset = Post.objects.select_related('author').prefetch_related('comments').all()

        # Фильтрация по автору если передан параметр
        author_id = self.request.query_params.get('author_id')
        if author_id:
            queryset = queryset.filter(author_id=author_id)

        return queryset

    def get_serializer_class(self):
        """Используем разные сериализаторы для разных действий"""
        if self.action == 'list':
            return PostListSerializer
        return PostSerializer

    def perform_create(self, serializer):
        """Автоматическое назначение автора при создании"""
        serializer.save(author=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def add_comment(self, request, pk=None):
        """Добавление комментария к посту"""
        post = self.get_object()
        serializer = CommentSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(author=request.user, post=post)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_posts(self, request):
        """Получение постов текущего пользователя"""
        posts = Post.objects.filter(author=request.user)
        page = self.paginate_queryset(posts)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)


class CommentViewSet(viewsets.ModelViewSet):
    """ViewSet для комментариев"""
    serializer_class = CommentSerializer
    permission_classes = [CommentPermission]  # Используем кастомные права

    def get_queryset(self):
        """Фильтрация комментариев"""
        queryset = Comment.objects.select_related('author', 'post').all()

        # Фильтрация по автору или посту
        author_id = self.request.query_params.get('author_id')
        post_id = self.request.query_params.get('post_id')

        if author_id:
            queryset = queryset.filter(author_id=author_id)
        if post_id:
            queryset = queryset.filter(post_id=post_id)

        return queryset

    def perform_create(self, serializer):
        """Автоматическое назначение автора при создании комментария"""
        serializer.save(author=self.request.user)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_comments(self, request):
        """Получение комментариев текущего пользователя"""
        comments = Comment.objects.filter(author=request.user)
        page = self.paginate_queryset(comments)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(comments, many=True)
        return Response(serializer.data)