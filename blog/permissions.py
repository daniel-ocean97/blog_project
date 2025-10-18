from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Разрешение, позволяющее только владельцу объекта редактировать его.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the owner of the object.
        return obj.author == request.user


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Разрешение, позволяющее владельцу или администратору редактировать/удалять объект.
    """
    def has_object_permission(self, request, view, obj):
        # Проверяем, является ли пользователь владельцем или администратором
        return obj.author == request.user or request.user.is_staff


class UserPermission(permissions.BasePermission):
    """
    Кастомные разрешения для модели User:
    - CREATE: все (регистрация)
    - READ: авторизованные пользователи
    - UPDATE: владелец или администратор
    - DELETE: только администратор
    """
    def has_permission(self, request, view):
        if view.action == 'create':
            return True  # Регистрация доступна всем
        elif view.action in ['list', 'retrieve', 'me']:
            return request.user and request.user.is_authenticated
        elif view.action in ['update', 'partial_update', 'destroy']:
            return request.user and request.user.is_authenticated
        else:
            return False

    def has_object_permission(self, request, view, obj):
        if view.action in ['retrieve', 'me']:
            return request.user.is_authenticated
        elif view.action in ['update', 'partial_update']:
            return obj == request.user or request.user.is_staff
        elif view.action == 'destroy':
            return request.user.is_staff  # Только администратор
        else:
            return False


class PostPermission(permissions.BasePermission):
    """
    Кастомные разрешения для модели Post:
    - CREATE: авторизованные пользователи
    - READ: все
    - UPDATE: автор или администратор
    - DELETE: автор или администратор
    """
    def has_permission(self, request, view):
        if view.action == 'create':
            return request.user and request.user.is_authenticated
        elif view.action in ['list', 'retrieve']:
            return True  # Чтение доступно всем
        elif view.action in ['update', 'partial_update', 'destroy', 'add_comment', 'my_posts']:
            return request.user and request.user.is_authenticated
        else:
            return False

    def has_object_permission(self, request, view, obj):
        if view.action in ['retrieve']:
            return True  # Чтение доступно всем
        elif view.action in ['update', 'partial_update']:
            return obj.author == request.user or request.user.is_staff
        elif view.action == 'destroy':
            return obj.author == request.user or request.user.is_staff
        elif view.action == 'add_comment':
            return request.user.is_authenticated
        else:
            return False


class CommentPermission(permissions.BasePermission):
    """
    Кастомные разрешения для модели Comment:
    - CREATE: авторизованные пользователи
    - READ: все
    - UPDATE: автор или администратор
    - DELETE: автор или администратор
    """
    def has_permission(self, request, view):
        if view.action == 'create':
            return request.user and request.user.is_authenticated
        elif view.action in ['list', 'retrieve']:
            return True  # Чтение доступно всем
        elif view.action in ['update', 'partial_update', 'destroy', 'my_comments']:
            return request.user and request.user.is_authenticated
        else:
            return False

    def has_object_permission(self, request, view, obj):
        if view.action in ['retrieve']:
            return True  # Чтение доступно всем
        elif view.action in ['update', 'partial_update']:
            return obj.author == request.user or request.user.is_staff
        elif view.action == 'destroy':
            return obj.author == request.user or request.user.is_staff
        else:
            return False