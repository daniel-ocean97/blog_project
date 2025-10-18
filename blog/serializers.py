from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import Post, Comment
from .validators import PasswordValidator, EmailDomainValidator, AgeValidator, ForbiddenWordsValidator

User = get_user_model()

# Создаем экземпляры валидаторов
password_validator = PasswordValidator()
email_domain_validator = EmailDomainValidator()
age_validator = AgeValidator()
forbidden_words_validator = ForbiddenWordsValidator()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации пользователя"""
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        validators=[password_validator.validate]  # Добавляем валидатор пароля
    )
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'phone', 'birth_date', 'password', 'password_confirm')

    def validate_email(self, value):
        """Валидация email"""
        email_domain_validator.validate(value)
        return value

    def validate_birth_date(self, value):
        """Валидация даты рождения"""
        if value:
            age_validator.validate(value)
        return value

    def validate(self, attrs):
        """Проверка совпадения паролей"""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Пароли не совпадают")
        return attrs

    def create(self, validated_data):
        """Создание пользователя с хешированием пароля"""
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для отображения пользователя"""

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'phone', 'birth_date',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_email(self, value):
        """Валидация email"""
        email_domain_validator.validate(value)
        return value

    def validate_birth_date(self, value):
        """Валидация даты рождения"""
        if value:
            age_validator.validate(value)
        return value

    def update(self, instance, validated_data):
        """Запрещаем обычным пользователям менять некоторые поля"""
        if not self.context['request'].user.is_staff:
            # Обычные пользователи не могут менять username
            validated_data.pop('username', None)
        return super().update(instance, validated_data)

class CommentSerializer(serializers.ModelSerializer):
    """Сериализатор для комментариев"""
    author = serializers.StringRelatedField(read_only=True)
    author_id = serializers.ReadOnlyField(source='author.id')

    class Meta:
        model = Comment
        fields = ('id', 'post', 'author', 'author_id', 'text',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'author', 'created_at', 'updated_at')


class PostSerializer(serializers.ModelSerializer):
    """Сериализатор для постов"""
    author = serializers.StringRelatedField(read_only=True)
    author_id = serializers.ReadOnlyField(source='author.id')
    comments = CommentSerializer(many=True, read_only=True)
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ('id', 'title', 'text', 'image', 'author', 'author_id',
                  'comments', 'comments_count', 'created_at', 'updated_at')
        read_only_fields = ('id', 'author', 'created_at', 'updated_at', 'comments')

    def get_comments_count(self, obj):
        """Получение количества комментариев к посту"""
        return obj.comments.count()

    def validate_title(self, value):
        """Валидация заголовка на запрещенные слова"""
        forbidden_words_validator.validate(value)
        return value

    def validate_text(self, value):
        """Валидация текста на запрещенные слова"""
        forbidden_words_validator.validate(value)
        return value

    def validate(self, attrs):
        """Валидация возраста автора"""
        user = self.context['request'].user

        # Проверяем возраст только если это создание нового поста
        # или если меняется автор (что маловероятно, но на всякий случай)
        if (self.instance is None or 'author' in attrs) and user.birth_date:
            try:
                age_validator.validate(user.birth_date)
            except Exception as e:
                raise serializers.ValidationError(
                    {'author': str(e)}
                )

        return attrs

    def create(self, validated_data):
        """Создание поста с автоматическим назначением автора"""
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """Запрещаем менять автора поста"""
        validated_data.pop('author', None)  # Не позволяем менять автора
        return super().update(instance, validated_data)


    def validate_text(self, value):
        """Валидация текста комментария на запрещенные слова"""
        forbidden_words_validator.validate(value)
        return value

    def validate(self, attrs):
        """Валидация возраста автора комментария"""
        user = self.context['request'].user

        if user.birth_date:
            try:
                age_validator.validate(user.birth_date)
            except Exception as e:
                raise serializers.ValidationError(
                    {'author': str(e)}
                )

        return attrs

    def create(self, validated_data):
        """Создание комментария с автоматическим назначением автора"""
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)

class PostListSerializer(serializers.ModelSerializer):
    """Упрощенный сериализатор для списка постов"""
    author = serializers.StringRelatedField(read_only=True)
    comments_count = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ('id', 'title', 'excerpt', 'image', 'author',
                 'comments_count', 'created_at')

    def get_comments_count(self, obj):
        return obj.comments.count()

    def get_excerpt(self, obj):
        """Создание краткого описания из текста"""
        return obj.text[:100] + '...' if len(obj.text) > 100 else obj.text