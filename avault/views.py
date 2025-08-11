from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from .models import Issue, Comment, Milestone, ReleaseVersion, CardType, CustomField, CustomFieldValue
from django.core.paginator import Paginator

@login_required
def issue_list(request):
    milestones = Milestone.objects.all().order_by('-created_date')
    milestone_data = []

    for milestone in milestones:
        versions = milestone.releases.all().order_by('-version')
        version_data = []

        for version in versions:
            version_data.append({
                'version': version
            })

        milestone_data.append({
            'milestone': milestone,
            'versions': version_data,
            'progress': milestone.get_completion_percentage()
        })

    return render(request, 'avault/issue_list.html', {
        'milestone_data': milestone_data
    })

@login_required
def issue_detail(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    users = get_user_model().objects.all()
    return render(request, 'avault/issue_detail.html', {'issue': issue, 'users': users})

@login_required
def issue_new(request, parent_id=None):
    parent = None
    if parent_id:
        parent = get_object_or_404(Issue, pk=parent_id)

    versions = ReleaseVersion.objects.all().order_by('-version')
    initial_version_id = request.GET.get('version')
    initial_version = None
    if initial_version_id:
        initial_version = get_object_or_404(ReleaseVersion, pk=initial_version_id)

    # Get all card types or use default if none exist
    card_types = CardType.objects.all()
    if not card_types.exists():
        # Create a default card type if none exist
        default_type = CardType.objects.create(
            name='Карточка разработки',
            description='Стандартный тип карточки',
            show_version=True,
            created_by=request.user
        )
        card_types = CardType.objects.all()

    # Get selected type or use first available type
    selected_type_id = request.GET.get('type') or request.POST.get('card_type')
    selected_type = None
    custom_fields = []
    
    if selected_type_id:
        selected_type = get_object_or_404(CardType, pk=selected_type_id)
    elif card_types.exists():
        selected_type = card_types.first()

    if selected_type:
        custom_fields = selected_type.custom_fields.all()

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        priority = request.POST.get('priority')
        card_type_id = request.POST.get('card_type')
        assigned_to_id = request.POST.get('assigned_to')

        if not card_type_id:
            messages.error(request, 'Необходимо выбрать тип карточки')
            return redirect('avault:issue_new')

        if not assigned_to_id:
            messages.error(request, 'Необходимо указать исполнителя')
            return redirect('avault:issue_new')

        if title and description:
            card_type = get_object_or_404(CardType, pk=card_type_id)
            affected_version_id = None
            
            # Only require version for card types that need it
            if card_type.show_version:
                affected_version_id = request.POST.get('affected_version')
                if not affected_version_id:
                    messages.error(request, 'Необходимо указать версию')
                    return redirect('avault:issue_new')

            issue = Issue.objects.create(
                title=title,
                description=description,
                priority=priority,
                created_by=request.user,
                parent=parent,
                card_type=card_type,
                affected_version_id=affected_version_id,
                assigned_to_id=assigned_to_id
            )

            # Save custom field values
            for field in card_type.custom_fields.all():
                value = request.POST.get(f'custom_{field.id}')
                if field.required and not value:
                    messages.error(request, f'Необходимо заполнить поле {field.name}')
                    return redirect('avault:issue_new')
                if value:
                    CustomFieldValue.objects.create(
                        field=field,
                        issue=issue,
                        value=value
                    )

            messages.success(request, 'Карточка успешно создана!')
            return redirect('avault:issue_detail', pk=issue.pk)

    context = {
        'PRIORITY_CHOICES': Issue.PRIORITY_CHOICES,
        'STATUS_CHOICES': Issue.STATUS_CHOICES,
        'parent': parent,
        'versions': versions,
        'initial_version': initial_version,
        'users': get_user_model().objects.all(),
        'card_types': card_types,
        'selected_type': selected_type,
        'custom_fields': custom_fields
    }
    return render(request, 'avault/issue_edit.html', context)

@login_required
def issue_edit(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    versions = ReleaseVersion.objects.all().order_by('-version')
    users = get_user_model().objects.all()
    card_types = CardType.objects.all()

    # Get selected type or use issue's current type
    selected_type_id = request.POST.get('card_type') if request.method == 'POST' else None
    selected_type = get_object_or_404(CardType, pk=selected_type_id) if selected_type_id else issue.card_type
    custom_fields = selected_type.custom_fields.all() if selected_type else []

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        priority = request.POST.get('priority')
        status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')

        if not assigned_to_id:
            messages.error(request, 'Необходимо указать исполнителя')
            return redirect('avault:issue_edit', pk=issue.pk)

        if title and description:
            issue.title = title
            issue.description = description
            issue.priority = priority
            issue.status = status
            issue.assigned_to_id = assigned_to_id
            issue.card_type = selected_type

            # Only update version if card type requires it
            if selected_type.show_version:
                affected_version_id = request.POST.get('affected_version')
                if not affected_version_id:
                    messages.error(request, 'Необходимо указать версию')
                    return redirect('avault:issue_edit', pk=issue.pk)
                issue.affected_version_id = affected_version_id
            else:
                issue.affected_version = None

            issue.save()

            # Update custom field values
            issue.custom_values.all().delete()  # Remove old values
            for field in custom_fields:
                value = request.POST.get(f'custom_{field.id}')
                if field.required and not value:
                    messages.error(request, f'Необходимо заполнить поле {field.name}')
                    return redirect('avault:issue_edit', pk=issue.pk)
                if value:
                    CustomFieldValue.objects.create(
                        field=field,
                        issue=issue,
                        value=value
                    )

            messages.success(request, 'Карточка успешно обновлена!')
            return redirect('avault:issue_detail', pk=issue.pk)

    return render(request, 'avault/issue_edit.html', {
        'issue': issue,
        'versions': versions,
        'users': users,
        'card_types': card_types,
        'selected_type': selected_type,
        'custom_fields': custom_fields,
        'PRIORITY_CHOICES': Issue.PRIORITY_CHOICES,
        'STATUS_CHOICES': Issue.STATUS_CHOICES
    })

@login_required
def add_comment(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    if request.method == 'POST':
        text = request.POST.get('text')
        if text:
            Comment.objects.create(
                issue=issue,
                author=request.user,
                text=text
            )
            messages.success(request, 'Comment was added successfully!')
    return redirect('avault:issue_detail', pk=pk)

@login_required
def quick_assign(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    if request.method == 'POST':
        assigned_to_id = request.POST.get('assigned_to')
        issue.assigned_to = get_user_model().objects.get(id=assigned_to_id) if assigned_to_id else None
        issue.save()
        messages.success(request, 'Issue assignment updated successfully!')
    return redirect('avault:issue_detail', pk=pk)

@login_required
def milestone_list(request):
    milestones = Milestone.objects.all()
    paginator = Paginator(milestones, 10)
    page = request.GET.get('page')
    milestones = paginator.get_page(page)
    return render(request, 'avault/milestone_list.html', {'milestones': milestones})

@login_required
def milestone_detail(request, pk):
    milestone = get_object_or_404(Milestone, pk=pk)
    issues = milestone.issues.all().order_by('-created_date')
    releases = milestone.releases.all().order_by('-version')

    # Calculate issue counts by status
    completed_count = issues.filter(status__in=['RESOLVED', 'CLOSED']).count()
    in_progress_count = issues.filter(status='IN_PROGRESS').count()
    open_count = issues.filter(status='OPEN').count()

    return render(request, 'avault/milestone_detail.html', {
        'milestone': milestone,
        'issues': issues,
        'releases': releases,
        'completed_count': completed_count,
        'in_progress_count': in_progress_count,
        'open_count': open_count
    })

@login_required
def milestone_new(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        due_date = request.POST.get('due_date')
        status = request.POST.get('status')
        if title:
            milestone = Milestone.objects.create(
                title=title,
                description=description,
                due_date=due_date if due_date else None,
                status=status,
                created_by=request.user
            )
            messages.success(request, 'Веха успешно создана!')
            return redirect('avault:milestone_detail', pk=milestone.pk)
    return render(request, 'avault/milestone_edit.html', {
        'STATUS_CHOICES': Milestone.STATUS_CHOICES
    })

@login_required
def milestone_edit(request, pk):
    milestone = get_object_or_404(Milestone, pk=pk)
    if request.method == 'POST':
        milestone.title = request.POST.get('title', milestone.title)
        milestone.description = request.POST.get('description', milestone.description)
        milestone.due_date = request.POST.get('due_date') or None
        milestone.status = request.POST.get('status', milestone.status)
        milestone.save()
        messages.success(request, 'Веха успешно обновлена!')
        return redirect('avault:milestone_detail', pk=milestone.pk)
    return render(request, 'avault/milestone_edit.html', {
        'milestone': milestone,
        'STATUS_CHOICES': Milestone.STATUS_CHOICES
    })

@login_required
def release_new(request, milestone_pk):
    milestone = get_object_or_404(Milestone, pk=milestone_pk)
    if request.method == 'POST':
        version = request.POST.get('version')
        title = request.POST.get('title')
        description = request.POST.get('description')
        status = request.POST.get('status')
        release_date = request.POST.get('release_date')
        
        if version and title:
            release = ReleaseVersion.objects.create(
                version=version,
                title=title,
                description=description,
                milestone=milestone,
                status=status,
                release_date=release_date if release_date else None,
                created_by=request.user
            )
            messages.success(request, 'Версия релиза успешно создана!')
            return redirect('avault:release_detail', pk=release.pk)
    
    return render(request, 'avault/release_edit.html', {
        'milestone': milestone,
        'STATUS_CHOICES': ReleaseVersion.STATUS_CHOICES
    })

@login_required
def release_edit(request, pk):
    release = get_object_or_404(ReleaseVersion, pk=pk)
    if request.method == 'POST':
        release.version = request.POST.get('version', release.version)
        release.title = request.POST.get('title', release.title)
        release.description = request.POST.get('description', release.description)
        release.status = request.POST.get('status', release.status)
        release.release_date = request.POST.get('release_date') or None
        release.save()
        messages.success(request, 'Версия релиза успешно обновлена!')
        return redirect('avault:release_detail', pk=release.pk)
    
    return render(request, 'avault/release_edit.html', {
        'release': release,
        'milestone': release.milestone,
        'STATUS_CHOICES': ReleaseVersion.STATUS_CHOICES
    })

@login_required
def release_detail(request, pk):
    release = get_object_or_404(ReleaseVersion, pk=pk)
    # Get all issues for this release
    issues = release.affected_issues.all().order_by('-created_date')

    # Calculate issue counts by status
    status_counts = {
        'total': issues.count(),
        'completed': issues.filter(status__in=['RESOLVED', 'CLOSED']).count(),
        'in_progress': issues.filter(status='IN_PROGRESS').count(),
        'open': issues.filter(status='OPEN').count()
    }

    return render(request, 'avault/release_detail.html', {
        'release': release,
        'issues': issues,
        'status_counts': status_counts
    })

@login_required
def edit_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.author != request.user:
        messages.error(request, 'You can only edit your own comments.')
        return redirect('avault:issue_detail', pk=comment.issue.pk)

    if request.method == 'POST':
        text = request.POST.get('text')
        if text:
            comment.text = text
            comment.save()
            messages.success(request, 'Comment was updated successfully!')
            return redirect('avault:issue_detail', pk=comment.issue.pk)

    return render(request, 'avault/edit_comment.html', {'comment': comment})
