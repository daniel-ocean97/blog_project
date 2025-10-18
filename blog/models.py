from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator, EmailValidator
from .validators import PasswordValidator, EmailDomainValidator, AgeValidator, ForbiddenWordsValidator


class User(AbstractUser):
    """Кастомная модель пользователя"""
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Номер должен быть в формате: '+999999999'. Максимум 15 цифр."
    )

    # Создаем экземпляры валидаторов
    email_validator = EmailDomainValidator()
    password_validator = PasswordValidator()

    phone = models.CharField(
        validators=[phone_regex],
        max_length=17,
        blank=True,
        verbose_name='Номер телефона'
    )
    email = models.EmailField(
        unique=True,
        verbose_name='Email',
        validators=[email_validator.validate]  # Добавляем валидатор email
    )
    birth_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата рождения'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата редактирования')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.username

    def clean(self):
        """Валидация на уровне модели"""
        super().clean()

        # Валидация пароля при создании пользователя
        if self.password and not self.pk:  # Только при создании
            self.password_validator.validate(self.password)

        # Валидация email
        if self.email:
            self.email_validator.validate(self.email)


class Post(models.Model):
    """Модель поста блога"""
    # Валидаторы
    age_validator = AgeValidator()
    forbidden_words_validator = ForbiddenWordsValidator()

    title = models.CharField(
        max_length=200,
        verbose_name='Заголовок',
        validators=[forbidden_words_validator.validate]  # Валидатор запрещенных слов
    )
    text = models.TextField(
        verbose_name='Текст',
        validators=[forbidden_words_validator.validate]  # Валидатор запрещенных слов
    )
    image = models.ImageField(
        upload_to='posts/',
        blank=True,
        null=True,
        verbose_name='Изображение'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='posts',
        verbose_name='Автор'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата редактирования')

    class Meta:
        verbose_name = 'Пост'
        verbose_name_plural = 'Посты'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def clean(self):
        """Валидация на уровне модели"""
        super().clean()

        # Проверка возраста автора
        if self.author and self.author.birth_date:
            self.age_validator.validate(self.author.birth_date)


class Comment(models.Model):
    """Модель комментария к посту"""
    forbidden_words_validator = ForbiddenWordsValidator()

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Пост'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Автор'
    )
    text = models.TextField(
        verbose_name='Текст комментария',
        validators=[forbidden_words_validator.validate]  # Валидатор запрещенных слов
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата редактирования')

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f'Комментарий {self.author} к {self.post}'

    def clean(self):
        """Валидация на уровне модели"""
        super().clean()

        # Проверка возраста автора комментария
        if self.author and self.author.birth_date:
            self.age_validator = AgeValidator()
            self.age_validator.validate(self.author.birth_date)