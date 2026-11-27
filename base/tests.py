from django.contrib.messages import get_messages
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .models import Task


def make_task(title='Buy milk', description='2 litres', status=Task.Status.ACTIVE):
    return Task.objects.create(title=title, description=description, status=status)


class PageTests(TestCase):
    def test_pages_load(self):
        for name in ('home', 'add', 'complete', 'trash', 'about'):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_each_page_only_lists_its_own_status(self):
        make_task('active one')
        make_task('done one', status=Task.Status.COMPLETED)
        make_task('trashed one', status=Task.Status.TRASHED)

        home = self.client.get(reverse('home'))
        self.assertContains(home, 'active one')
        self.assertNotContains(home, 'done one')
        self.assertNotContains(home, 'trashed one')

        complete = self.client.get(reverse('complete'))
        self.assertContains(complete, 'done one')
        self.assertNotContains(complete, 'active one')

        trash = self.client.get(reverse('trash'))
        self.assertContains(trash, 'trashed one')
        self.assertNotContains(trash, 'active one')

    def test_empty_states(self):
        self.assertContains(self.client.get(reverse('home')), 'Nothing to do right now')
        self.assertContains(self.client.get(reverse('complete')), 'No completed tasks yet')
        self.assertContains(self.client.get(reverse('trash')), 'The trash is empty')

    def test_nav_badges_show_counts(self):
        make_task()
        make_task(status=Task.Status.COMPLETED)
        make_task(status=Task.Status.COMPLETED)
        counts = self.client.get(reverse('home')).context['task_counts']
        self.assertEqual(counts, {'active': 1, 'completed': 2, 'trashed': 0})

    def test_html_in_titles_is_escaped(self):
        make_task('<script>alert(1)</script>', '<b>bold</b>')
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertNotContains(response, '<b>bold</b>')


class AddAndEditTests(TestCase):
    def test_add_task(self):
        response = self.client.post(reverse('add'), {'title': 'Write essay', 'description': 'by Friday'})
        self.assertRedirects(response, reverse('home'))
        task = Task.objects.get()
        self.assertEqual((task.title, task.description, task.status), ('Write essay', 'by Friday', 'active'))

    def test_description_is_optional(self):
        self.client.post(reverse('add'), {'title': 'No details'})
        self.assertEqual(Task.objects.get().description, '')

    def test_title_is_required(self):
        for bad in ('', '   '):
            with self.subTest(title=bad):
                response = self.client.post(reverse('add'), {'title': bad, 'description': 'x'})
                self.assertEqual(response.status_code, 200)
                self.assertFormError(response.context['form'], 'title', 'This field is required.')
        self.assertEqual(Task.objects.count(), 0)

    def test_title_max_length(self):
        response = self.client.post(reverse('add'), {'title': 'x' * 101})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_edit_task(self):
        task = make_task()
        response = self.client.post(reverse('update', args=[task.pk]), {'title': 'Buy oat milk', 'description': ''})
        self.assertRedirects(response, reverse('home'))
        task.refresh_from_db()
        self.assertEqual(task.title, 'Buy oat milk')
        self.assertEqual(task.status, Task.Status.ACTIVE)  # editing never changes status

    def test_edit_form_is_prefilled(self):
        task = make_task('Prefill me')
        self.assertContains(self.client.get(reverse('update', args=[task.pk])), 'Prefill me')

    def test_edit_completed_task_returns_to_completed_page(self):
        task = make_task(status=Task.Status.COMPLETED)
        response = self.client.post(reverse('update', args=[task.pk]), {'title': 'Renamed'})
        self.assertRedirects(response, reverse('complete'))

    def test_cannot_edit_trashed_task(self):
        task = make_task(status=Task.Status.TRASHED)
        self.assertEqual(self.client.get(reverse('update', args=[task.pk])).status_code, 404)

    def test_edit_missing_task_is_404_not_500(self):
        self.assertEqual(self.client.get(reverse('update', args=[999])).status_code, 404)


class StatusChangeTests(TestCase):
    """(url name, status before, status after, page we land on)"""
    TRANSITIONS = [
        ('acomplete', Task.Status.ACTIVE, Task.Status.COMPLETED, 'home'),
        ('adelete', Task.Status.ACTIVE, Task.Status.TRASHED, 'home'),
        ('crestore', Task.Status.COMPLETED, Task.Status.ACTIVE, 'complete'),
        ('cdelete', Task.Status.COMPLETED, Task.Status.TRASHED, 'complete'),
        ('trestore', Task.Status.TRASHED, Task.Status.ACTIVE, 'trash'),
    ]

    def test_transitions(self):
        for name, before, after, lands_on in self.TRANSITIONS:
            with self.subTest(action=name):
                task = make_task(status=before)
                response = self.client.post(reverse(name, args=[task.pk]))
                self.assertRedirects(response, reverse(lands_on))
                task.refresh_from_db()
                self.assertEqual(task.status, after)

    def test_transition_keeps_title_and_description(self):
        task = make_task('Keep me', 'details')
        self.client.post(reverse('acomplete', args=[task.pk]))
        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ('Keep me', 'details'))

    def test_actions_reject_get_requests(self):
        """State changes must never happen from a plain link / crawler."""
        for name, before, _after, _ in self.TRANSITIONS:
            with self.subTest(action=name):
                task = make_task(status=before)
                self.assertEqual(self.client.get(reverse(name, args=[task.pk])).status_code, 405)
                task.refresh_from_db()
                self.assertEqual(task.status, before)

    def test_action_on_wrong_status_is_404(self):
        done = make_task(status=Task.Status.COMPLETED)
        self.assertEqual(self.client.post(reverse('acomplete', args=[done.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('adelete', args=[done.pk])).status_code, 404)

    def test_action_on_missing_task_is_404(self):
        for name, *_ in self.TRANSITIONS:
            with self.subTest(action=name):
                self.assertEqual(self.client.post(reverse(name, args=[999])).status_code, 404)

    def test_success_message_is_shown(self):
        task = make_task('Pay rent')
        response = self.client.post(reverse('acomplete', args=[task.pk]), follow=True)
        self.assertContains(response, 'Completed “Pay rent”')

    def test_csrf_is_enforced(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        task = make_task()
        self.assertEqual(strict.post(reverse('adelete', args=[task.pk])).status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.ACTIVE)


class PermanentDeleteTests(TestCase):
    def test_delete_one_forever(self):
        task = make_task(status=Task.Status.TRASHED)
        self.client.post(reverse('tdelete', args=[task.pk]))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_cannot_permanently_delete_a_live_task(self):
        task = make_task()
        self.assertEqual(self.client.post(reverse('tdelete', args=[task.pk])).status_code, 404)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_empty_trash_only_removes_trashed_tasks(self):
        keep_active = make_task('a')
        keep_done = make_task('b', status=Task.Status.COMPLETED)
        make_task('c', status=Task.Status.TRASHED)
        make_task('d', status=Task.Status.TRASHED)
        response = self.client.post(reverse('tdelete_all'), follow=True)
        self.assertContains(response, 'Trash emptied (2 tasks deleted)')
        self.assertEqual(set(Task.objects.values_list('pk', flat=True)), {keep_active.pk, keep_done.pk})

    def test_empty_trash_when_already_empty(self):
        response = self.client.post(reverse('tdelete_all'), follow=True)
        self.assertContains(response, 'Trash is already empty')

    def test_empty_trash_rejects_get(self):
        self.assertEqual(self.client.get(reverse('tdelete_all')).status_code, 405)


class DataMigrationTests(TransactionTestCase):
    """The 0003/0004 migrations must carry old tasks over without losing any."""

    migrate_from = [('base', '0002_completemodel_trashmodel')]
    migrate_to = [('base', '0004_merge_complete_and_trash')]

    def test_old_rows_end_up_in_task_with_the_right_status(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps

        old_apps.get_model('base', 'TaskModel').objects.create(title='still todo', desc='a')
        old_apps.get_model('base', 'CompleteModel').objects.create(title='finished', desc='b')
        old_apps.get_model('base', 'TrashModel').objects.create(title='binned', desc='c')

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)

        rows = {(t.title, t.description, t.status) for t in Task.objects.all()}
        self.assertEqual(rows, {
            ('still todo', 'a', 'active'),
            ('finished', 'b', 'completed'),
            ('binned', 'c', 'trashed'),
        })
