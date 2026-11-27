from django.db import migrations


def merge_into_task(apps, schema_editor):
    """Copy rows from the old CompleteModel / TrashModel tables into Task."""
    Task = apps.get_model('base', 'Task')
    for model_name, status in (('CompleteModel', 'completed'), ('TrashModel', 'trashed')):
        Old = apps.get_model('base', model_name)
        Task.objects.bulk_create(
            [Task(title=o.title, description=o.desc, status=status) for o in Old.objects.all()]
        )


def split_from_task(apps, schema_editor):
    """Reverse: move completed/trashed tasks back into their own tables."""
    Task = apps.get_model('base', 'Task')
    for model_name, status in (('CompleteModel', 'completed'), ('TrashModel', 'trashed')):
        Old = apps.get_model('base', model_name)
        rows = Task.objects.filter(status=status)
        Old.objects.bulk_create(
            [Old(title=t.title[:30], desc=t.description[:100]) for t in rows]
        )
        rows.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('base', '0003_task_refactor'),
    ]

    operations = [
        migrations.RunPython(merge_into_task, split_from_task),
        migrations.DeleteModel(name='CompleteModel'),
        migrations.DeleteModel(name='TrashModel'),
    ]
