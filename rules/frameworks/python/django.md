---
id: PY-DJANGO
dimension: framework
title: Django
extends: [PY]
globs: ["**/*.py", "**/*.html"]
detect:
  files: ["manage.py"]
  contains:
    - file: pyproject.toml
      pattern: django
    - file: requirements*.txt
      pattern: django
---

# Django

## Project structure and settings

- **PY-DJANGO-001** (should): Put the Django apps of a project in an `apps/` directory.
  [Example](../../reference/frameworks/python/django.md#py-django-001)
- **PY-DJANGO-002** (should): Split requirements by environment into `requirements/base.txt`, `development.txt` and `production.txt`.
- **PY-DJANGO-003** (should): Split settings by environment into `settings/base.py`, `development.py` and `production.py`.
  [Example](../../reference/frameworks/python/django.md#py-django-003)
- **PY-DJANGO-004** (should): In production settings, enable all Django security settings, including `SECURE_SSL_REDIRECT`, HSTS, `SECURE_CONTENT_TYPE_NOSNIFF` and `X_FRAME_OPTIONS = 'DENY'`.
  [Example](../../reference/frameworks/python/django.md#py-django-004)
- **PY-DJANGO-005** (should): In production settings, set the secure cookie flags `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` to `True`.
- **PY-DJANGO-006** (should): Use PostgreSQL as the database in production.
  [Example](../../reference/frameworks/python/django.md#py-django-006)
- **PY-DJANGO-007** (should): In production, serve static files through a static file storage such as WhiteNoise's `CompressedManifestStaticFilesStorage`.

## Models and queries

- **PY-DJANGO-008** (should): Define the default ordering of a model in its `Meta` class.
  [Example](../../reference/frameworks/python/django.md#py-django-008)
- **PY-DJANGO-009** (should): Define the indexes of a model in its `Meta` class.
- **PY-DJANGO-010** (should): Give every model a `__str__` method.
- **PY-DJANGO-011** (should): Set `verbose_name` and `verbose_name_plural` on every model.
- **PY-DJANGO-012** (should): Put reusable queries in a custom manager or `QuerySet` class.
  [Example](../../reference/frameworks/python/django.md#py-django-012)
- **PY-DJANGO-013** (should): Load foreign keys with `select_related`.
  [Example](../../reference/frameworks/python/django.md#py-django-013)
- **PY-DJANGO-014** (should): Load many-to-many relations with `prefetch_related`.

## Views and forms

- **PY-DJANGO-015** (should): Build views on Django's generic class-based views.
  [Example](../../reference/frameworks/python/django.md#py-django-015)
- **PY-DJANGO-016** (should): Override `get_queryset` to filter the objects that a view shows.
- **PY-DJANGO-017** (should): Require authentication in class-based views with mixins such as `LoginRequiredMixin`.
- **PY-DJANGO-018** (should): Use `ModelForm` for forms that edit a model.
  [Example](../../reference/frameworks/python/django.md#py-django-018)
- **PY-DJANGO-019** (should): Give form fields helpful widgets through `Meta.widgets`.
- **PY-DJANGO-020** (should): Add custom validation to forms in `clean_<field>` methods and to serializers in `validate_<field>` methods.

## Django REST Framework

- **PY-DJANGO-021** (should): Use `ModelSerializer` for serializers of a model.
  [Example](../../reference/frameworks/python/django.md#py-django-021)
- **PY-DJANGO-022** (should): Declare read-only fields in the serializer's `Meta.read_only_fields`.
- **PY-DJANGO-023** (should): Use `ModelViewSet` for CRUD endpoints.
  [Example](../../reference/frameworks/python/django.md#py-django-023)
- **PY-DJANGO-024** (should): Filter a viewset's queryset in `get_queryset` according to the permissions of the requesting user.
- **PY-DJANGO-025** (should): Add custom viewset endpoints with the `@action` decorator.
- **PY-DJANGO-026** (should): Implement object-level permissions with `has_object_permission`.
  [Example](../../reference/frameworks/python/django.md#py-django-026)

## Middleware and signals

- **PY-DJANGO-027** (should): Add a unique request ID to every request in middleware.
  [Example](../../reference/frameworks/python/django.md#py-django-027)
- **PY-DJANGO-028** (should): Handle exceptions globally in middleware.
- **PY-DJANGO-029** (should): Use signals for communication between apps.
  [Example](../../reference/frameworks/python/django.md#py-django-029)
- **PY-DJANGO-030** (should): Clean up related data, such as files, in a `pre_delete` signal receiver.

## Admin

- **PY-DJANGO-031** (should): Customize `list_display` in every `ModelAdmin`.
  [Example](../../reference/frameworks/python/django.md#py-django-031)
- **PY-DJANGO-032** (should): Add filters to every `ModelAdmin` with `list_filter`.
- **PY-DJANGO-033** (should): Add search to every `ModelAdmin` with `search_fields`.
- **PY-DJANGO-034** (should): Optimize the admin queryset by overriding `ModelAdmin.get_queryset` to call `select_related`.

## Celery tasks

- **PY-DJANGO-035** (should): Run slow operations as asynchronous Celery tasks.
  [Example](../../reference/frameworks/python/django.md#py-django-035)
- **PY-DJANGO-036** (should): Implement retry logic in Celery tasks with `bind=True`, `max_retries` and `self.retry()`.
- **PY-DJANGO-037** (should): Return a meaningful result from every Celery task.

## Testing

- **PY-DJANGO-038** (should): Use Django's `TestCase`, or DRF's `APITestCase`, for tests that use the database.
  [Example](../../reference/frameworks/python/django.md#py-django-038)
- **PY-DJANGO-039** (should): Set up the test data of a `TestCase` in `setUp`.
- **PY-DJANGO-040** (should): Create test data with Factory Boy factories.
  [Example](../../reference/frameworks/python/django.md#py-django-040)
- **PY-DJANGO-041** (should): Run Django tests under pytest with `pytest-django` and `@pytest.mark.django_db`.
