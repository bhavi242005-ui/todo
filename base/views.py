from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


# ---------------------------------------------------------------- pages (GET)

def home(request):
    tasks = Task.objects.active()
    return render(request, 'home.html', {'tasks': tasks})


def complete(request):
    tasks = Task.objects.completed().order_by('-updated_at')
    return render(request, 'complete.html', {'tasks': tasks})


def trash(request):
    tasks = Task.objects.trashed().order_by('-updated_at')
    return render(request, 'trash.html', {'tasks': tasks})


def about(request):
    return render(request, 'about.html')


# ------------------------------------------------------------ create / edit

def add(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save()
            messages.success(request, f'Added “{task.title}”.')
            return redirect('home')
    else:
        form = TaskForm()
    return render(request, 'task_form.html', {
        'form': form,
        'heading': 'New task',
        'submit_label': 'Add task',
        'cancel_url': 'home',
    })


def update(request, pk):
    # Tasks in the trash can't be edited; restore them first.
    task = get_object_or_404(Task.objects.exclude(status=Task.Status.TRASHED), pk=pk)
    back = 'complete' if task.status == Task.Status.COMPLETED else 'home'

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated “{task.title}”.')
            return redirect(back)
    else:
        form = TaskForm(instance=task)
    return render(request, 'task_form.html', {
        'form': form,
        'heading': 'Edit task',
        'submit_label': 'Save changes',
        'cancel_url': back,
    })


# ------------------------------------------- status changes (POST only)

def _move(request, pk, *, source, target, message, redirect_to):
    """Move a task from one status to another and flash a message."""
    task = get_object_or_404(Task, pk=pk, status=source)
    task.status = target
    task.save(update_fields=['status', 'updated_at'])
    messages.success(request, message.format(title=task.title))
    return redirect(redirect_to)


@require_POST
def acomplete(request, pk):
    """Active -> Completed."""
    return _move(request, pk, source=Task.Status.ACTIVE, target=Task.Status.COMPLETED,
                 message='Completed “{title}”. Nice work!', redirect_to='home')


@require_POST
def adelete(request, pk):
    """Active -> Trash."""
    return _move(request, pk, source=Task.Status.ACTIVE, target=Task.Status.TRASHED,
                 message='Moved “{title}” to trash.', redirect_to='home')


@require_POST
def crestore(request, pk):
    """Completed -> Active (mark as not done)."""
    return _move(request, pk, source=Task.Status.COMPLETED, target=Task.Status.ACTIVE,
                 message='“{title}” is back in your tasks.', redirect_to='complete')


@require_POST
def cdelete(request, pk):
    """Completed -> Trash."""
    return _move(request, pk, source=Task.Status.COMPLETED, target=Task.Status.TRASHED,
                 message='Moved “{title}” to trash.', redirect_to='complete')


@require_POST
def trestore(request, pk):
    """Trash -> Active."""
    return _move(request, pk, source=Task.Status.TRASHED, target=Task.Status.ACTIVE,
                 message='Restored “{title}”.', redirect_to='trash')


# ------------------------------------------ permanent deletion (POST only)

@require_POST
def tdelete(request, pk):
    task = get_object_or_404(Task, pk=pk, status=Task.Status.TRASHED)
    title = task.title
    task.delete()
    messages.success(request, f'Permanently deleted “{title}”.')
    return redirect('trash')


@require_POST
def tdelete_all(request):
    count, _ = Task.objects.trashed().delete()
    if count:
        messages.success(request, f'Trash emptied ({count} task{"s" if count != 1 else ""} deleted).')
    else:
        messages.info(request, 'Trash is already empty.')
    return redirect('trash')
