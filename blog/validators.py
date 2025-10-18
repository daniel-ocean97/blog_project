import re
from datetime import date
from dateutil.relativedelta import relativedelta
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator


class PasswordValidator:
    """
    Валидатор пароля:
    - Минимум 8 символов
    - Содержит хотя бы одну цифру
    - Содержит хотя бы одну букву
    """

    def __init__(self):
        self.min_length = 8

    def validate(self, password, user=None):
        errors = []

        # Проверка длины
        if len(password) < self.min_length:
            errors.append(
                _('Пароль должен содержать минимум %(min_length)d символов.') %
                {'min_length': self.min_length}
            )

        # Проверка на наличие цифр
        if not re.search(r'\d', password):
            errors.append(_('Пароль должен содержать хотя бы одну цифру.'))

        # Проверка на наличие букв
        if not re.search(r'[a-zA-Zа-яА-Я]', password):
            errors.append(_('Пароль должен содержать хотя бы одну букву.'))

        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return _(
            'Пароль должен содержать минимум %(min_length)d символов, '
            'включая хотя бы одну цифру и одну букву.'
        ) % {'min_length': self.min_length}


class EmailDomainValidator:
    """
    Валидатор домена email: разрешены только mail.ru, yandex.ru
    """
    ALLOWED_DOMAINS = ['mail.ru', 'yandex.ru']

    def __init__(self, domains=None):
        if domains is not None:
            self.allowed_domains = domains
        else:
            self.allowed_domains = self.ALLOWED_DOMAINS

    def validate(self, email):
        # Извлекаем домен из email
        domain = email.split('@')[-1].lower()

        if domain not in self.allowed_domains:
            raise ValidationError(
                _('Допустимы только email с доменами: %(domains)s.'),
                code='invalid_domain',
                params={'domains': ', '.join(self.allowed_domains)}
            )

    def get_help_text(self):
        return _(
            'Введите email с одним из разрешенных доменов: %(domains)s.'
        ) % {'domains': ', '.join(self.ALLOWED_DOMAINS)}


class AgeValidator:
    """
    Валидатор возраста: проверяет, что пользователю есть 18 лет
    """

    def __init__(self, min_age=18):
        self.min_age = min_age

    def validate(self, birth_date):
        if birth_date is None:
            raise ValidationError(_('Дата рождения обязательна для проверки возраста.'))

        today = date.today()
        age = relativedelta(today, birth_date).years

        if age < self.min_age:
            raise ValidationError(
                _('Возраст должен быть не менее %(min_age)d лет.'),
                code='underage',
                params={'min_age': self.min_age}
            )

    def get_help_text(self):
        return _('Вы должны быть старше %(min_age)d лет.') % {'min_age': self.min_age}


class ForbiddenWordsValidator:
    """
    Валидатор запрещенных слов в тексте
    """
    FORBIDDEN_WORDS = ['ерунда', 'глупость', 'чепуха', 'ерунды', 'глупостей', 'чепухи']

    def __init__(self, forbidden_words=None):
        if forbidden_words is not None:
            self.forbidden_words = forbidden_words
        else:
            self.forbidden_words = self.FORBIDDEN_WORDS

    def validate(self, text):
        if not text:
            return

        text_lower = text.lower()

        for word in self.forbidden_words:
            if word in text_lower:
                raise ValidationError(
                    _('Текст содержит запрещенное слово: "%(word)s".'),
                    code='forbidden_word',
                    params={'word': word}
                )

    def get_help_text(self):
        return _(
            'Не используйте запрещенные слова: %(words)s.'
        ) % {'words': ', '.join(self.FORBIDDEN_WORDS)}