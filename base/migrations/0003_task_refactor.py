import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    """Turn TaskModel into the single `Task` model that holds every status."""

    dependencies = [
        ('base', '0002_completemodel_trashmodel'),
    ]

    operations = [
        migrations.RenameModel(old_name='TaskModel', new_name='Task'),
        migrations.RenameField(model_name='task', old_name='desc', new_name='description'),
        migrations.AlterModelOptions(name='task', options={'ordering': ['-created_at']}),
        migrations.AlterField(
            model_name='task',
            name='title',
            field=models.CharField(max_length=100),
        ),
        migrations.AlterField(
            model_name='task',
            name='description',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='task',
            name='status',
            field=models.CharField(
                choices=[('active', 'Active'), ('completed', 'Completed'), ('trashed', 'Trashed')],
                db_index=True,
                default='active',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='task',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='task',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
    ]
