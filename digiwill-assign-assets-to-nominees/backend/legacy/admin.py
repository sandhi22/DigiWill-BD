"""
Django admin for assignments.

Extracted from `legacy/admin.py`. The admin can see WHICH assets a nominee is
granted (read-only, no delete), never what is inside them: assets are
ciphertext and the wrapped keys are not shown.
"""
from django.contrib import admin

from .models import Assignment


class AssignmentInline(admin.TabularInline):
    """Shown inside the Nominee admin page (`inlines = [AssignmentInline]`)."""

    model = Assignment
    extra = 0
    fields = ["asset", "created_at"]
    readonly_fields = fields
    can_delete = False
