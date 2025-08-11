from django.contrib import admin
from .models import Issue, Comment, Milestone, ReleaseVersion, CardType, CustomField, CustomFieldValue

@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'priority', 'affected_version', 'assigned_to', 'created_by', 'created_date', 'updated_date')
    list_filter = ('status', 'priority', 'affected_version', 'created_date', 'assigned_to')
    search_fields = ('title', 'description')
    date_hierarchy = 'created_date'

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('issue', 'author', 'created_date')
    list_filter = ('created_date', 'author')
    search_fields = ('text', 'issue__title')

@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'due_date', 'created_by', 'get_completion_percentage')
    list_filter = ('status', 'due_date', 'created_by')
    search_fields = ('title', 'description')
    date_hierarchy = 'due_date'

@admin.register(ReleaseVersion)
class ReleaseVersionAdmin(admin.ModelAdmin):
    list_display = ('version', 'title', 'milestone', 'status', 'release_date', 'created_by')
    list_filter = ('status', 'release_date', 'milestone', 'created_by')
    search_fields = ('version', 'title', 'description')
    date_hierarchy = 'release_date'

class CustomFieldInline(admin.TabularInline):
    model = CustomField
    extra = 1

class CardTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'show_version', 'created_by', 'created_date')
    list_filter = ('show_version', 'created_date')
    search_fields = ('name', 'description')
    inlines = [CustomFieldInline]

    def save_model(self, request, obj, form, change):
        if not obj.pk:  # Only set created_by during the first save
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

class CustomFieldAdmin(admin.ModelAdmin):
    list_display = ('name', 'card_type', 'field_type', 'required', 'created_by', 'created_date')
    list_filter = ('card_type', 'field_type', 'required', 'created_date')
    search_fields = ('name', 'card_type__name')

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

admin.site.register(CardType, CardTypeAdmin)
admin.site.register(CustomField, CustomFieldAdmin)
