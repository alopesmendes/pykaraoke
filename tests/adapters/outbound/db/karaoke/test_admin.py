import uuid

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory


def user_admin_and_request():
    user_admin = admin.site._registry[get_user_model()]
    request = RequestFactory().get("/admin/")
    request.user = get_user_model()(username="staff", is_staff=True, is_superuser=True)
    return user_admin, request


def test_the_staff_flag_is_read_only_in_the_django_admin():
    user_admin, request = user_admin_and_request()

    assert "is_staff" in user_admin.get_readonly_fields(request)


def test_the_change_form_has_no_staff_field_so_a_post_cannot_set_it():
    user_admin, request = user_admin_and_request()
    existing = get_user_model()(username=str(uuid.uuid4()))

    form = user_admin.get_form(request, existing)

    assert "is_staff" not in form.base_fields


def test_the_add_form_has_no_staff_field_so_a_new_user_is_not_staff():
    user_admin, request = user_admin_and_request()

    form = user_admin.get_form(request, None)

    assert "is_staff" not in form.base_fields
