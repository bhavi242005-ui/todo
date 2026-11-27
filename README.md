# Django To-Do App

A small to-do list built with Django. Tasks move between three states:

| Page      | What it shows         | Actions                                  |
|-----------|-----------------------|------------------------------------------|
| Tasks     | things still to do    | Complete, Edit, Delete (to trash)        |
| Completed | finished tasks        | Restore, Edit, Delete (to trash)         |
| Trash     | deleted tasks         | Restore, Delete forever, Empty trash     |

## Run it

```bash
python manage.py migrate      # creates / upgrades the database
python manage.py runserver    # then open http://127.0.0.1:8000/
```

Optional: `python manage.py createsuperuser` to use the admin at `/admin/`.

## Run the tests

```bash
python manage.py test
```

## How it is organised

```
myproject/
├── manage.py
├── templates/            main.html (layout) + nav.html
├── myproject/            settings.py, urls.py
└── base/                 the app
    ├── models.py         one Task model with a `status` field
    ├── forms.py          TaskForm (validation)
    ├── views.py          page views + POST-only status changes
    ├── urls.py
    ├── context_processors.py   nav badge counts
    ├── templates/        home, complete, trash, task_form, about
    ├── static/base/style.css
    ├── migrations/       0003-0004 merge the old 3 tables into Task
    └── tests.py
```
