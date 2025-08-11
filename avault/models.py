from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model

class CardType(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    show_version = models.BooleanField(default=False, verbose_name='Показывать поле версии')
    created_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Тип карточки'
        verbose_name_plural = 'Типы карточек'

class CustomField(models.Model):
    FIELD_TYPES = [
        ('text', 'Текст'),
        ('number', 'Число'),
        ('date', 'Дата'),
        ('boolean', 'Флажок'),
        ('select', 'Выбор'),
    ]

    name = models.CharField(max_length=100, verbose_name='Название')
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES, verbose_name='Тип поля')
    required = models.BooleanField(default=False, verbose_name='Обязательное')
    options = models.TextField(blank=True, help_text='Для поля типа "Выбор". Каждый вариант с новой строки')
    card_type = models.ForeignKey(CardType, on_delete=models.CASCADE, related_name='custom_fields')
    created_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.card_type.name} - {self.name}'

    class Meta:
        verbose_name = 'Поле карточки'
        verbose_name_plural = 'Поля карточек'

class CustomFieldValue(models.Model):
    field = models.ForeignKey(CustomField, on_delete=models.CASCADE)
    issue = models.ForeignKey('Issue', on_delete=models.CASCADE, related_name='custom_values')
    value = models.TextField(verbose_name='Значение')

    class Meta:
        verbose_name = 'Значение поля карточки'
        verbose_name_plural = 'Значения полей карточек'

    def __str__(self):
        return f'{self.field.name}: {self.value}'

class Issue(models.Model):
    milestone = models.ForeignKey(
        'Milestone',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='issues'
    )
    card_type = models.ForeignKey(CardType, on_delete=models.PROTECT, related_name='issues', null=True)

    def save(self, *args, **kwargs):
        if not self.card_type:
            # Get or create default card type
            default_type, _ = CardType.objects.get_or_create(
                name='Карточка разработки',  # Default name
                defaults={
                    'description': 'Стандартный тип карточки',
                    'show_version': True,
                    'created_by': self.created_by
                }
            )
            self.card_type = default_type
        super().save(*args, **kwargs)
    affected_version = models.ForeignKey(
        'ReleaseVersion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='affected_issues',
        verbose_name='Версия',
        help_text='Версия, в которой наблюдается проблема'
    )

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
        ('CLOSED', 'Closed'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    created_date = models.DateTimeField(default=timezone.now)
    updated_date = models.DateTimeField(auto_now=True)
    priority = models.CharField(max_length=8, choices=PRIORITY_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=11, choices=STATUS_CHOICES, default='OPEN')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_issues',
        verbose_name='Назначена на'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_issues',
        verbose_name='Создал'
    )
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        related_name='subtasks',
        on_delete=models.CASCADE
    )

    def __str__(self):
        return f'{self.title} - {self.status}'

    def get_all_children(self):
        children = []
        for child in self.subtasks.all():
            children.append(child)
            children.extend(child.get_all_children())
        return children

    class Meta:
        ordering = ['-created_date']

class Comment(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    created_date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f'Comment by {self.author} on {self.issue.title}'

    class Meta:
        ordering = ['created_date']

class Milestone(models.Model):
    STATUS_CHOICES = [
        ('PLANNED', 'Запланирована'),
        ('IN_PROGRESS', 'В работе'),
        ('COMPLETED', 'Завершена'),
        ('CANCELLED', 'Отменена'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    created_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=11, choices=STATUS_CHOICES, default='PLANNED')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_milestones'
    )

    def __str__(self):
        return self.title

    def get_completion_percentage(self):
        total_issues = self.issues.count()
        if total_issues == 0:
            return 0
        completed_issues = self.issues.filter(status__in=['RESOLVED', 'CLOSED']).count()
        return int((completed_issues / total_issues) * 100)

    class Meta:
        ordering = ['due_date', 'created_date']

class ReleaseVersion(models.Model):
    STATUS_CHOICES = [
        ('PLANNED', 'Запланирован'),
        ('IN_DEVELOPMENT', 'В разработке'),
        ('TESTING', 'Тестирование'),
        ('RELEASED', 'Выпущен'),
        ('CANCELLED', 'Отменен'),
    ]

    version = models.CharField(max_length=50, help_text='Номер версии (напр. 1.0.0)')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    milestone = models.ForeignKey(
        'Milestone',
        on_delete=models.CASCADE,
        related_name='releases'
    )
    status = models.CharField(max_length=14, choices=STATUS_CHOICES, default='PLANNED')
    release_date = models.DateField(null=True, blank=True)
    created_date = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_releases'
    )

    def __str__(self):
        return f'{self.version} - {self.title}'

    class Meta:
        ordering = ['-version', '-created_date']
        verbose_name = 'Версия релиза'
        verbose_name_plural = 'Версии релизов'
