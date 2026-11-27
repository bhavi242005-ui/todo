from django.db.models import Count, Q

from .models import Task


def task_counts(request):
    """Makes `task_counts` available in every template (used for nav badges)."""
    counts = Task.objects.aggregate(
        active=Count('pk', filter=Q(status=Task.Status.ACTIVE)),
        completed=Count('pk', filter=Q(status=Task.Status.COMPLETED)),
        trashed=Count('pk', filter=Q(status=Task.Status.TRASHED)),
    )
    return {'task_counts': counts}
