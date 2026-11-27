from django.db import models


class TaskQuerySet(models.QuerySet):
    """Handy filters so views read like plain English."""

    def active(self):
        return self.filter(status=Task.Status.ACTIVE)

    def completed(self):
        return self.filter(status=Task.Status.COMPLETED)

    def trashed(self):
        return self.filter(status=Task.Status.TRASHED)


class Task(models.Model):
    """A single to-do item. Its `status` decides which page it appears on."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        COMPLETED = 'completed', 'Completed'
        TRASHED = 'trashed', 'Trashed'

    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=10,
        choices=Status,
        default=Status.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
