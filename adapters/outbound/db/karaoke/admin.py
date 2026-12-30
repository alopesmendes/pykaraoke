"""The Django admin for the auth user. The staff flag is read-only here.

The admin role is given only by `make_admin`, which also sets the role the token carries. Editing
the flag by hand would leave the two disagreeing: the token would say participant while the flag
says staff, and the account would get 401 on admin routes.
"""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin


class ParticipantUserAdmin(UserAdmin):
    readonly_fields = ("is_staff",)


User = get_user_model()
if admin.site.is_registered(User):
    admin.site.unregister(User)
admin.site.register(User, ParticipantUserAdmin)
