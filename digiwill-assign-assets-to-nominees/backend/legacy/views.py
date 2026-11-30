"""
Owner-facing endpoints for assigning assets to nominees.

Extracted from `legacy/views.py`. Two entry points, same result:

  PUT /api/assets/<asset_id>/assignments/     (from the asset editor)
  PUT /api/nominees/<nominee_id>/assignments/ (from the nominee editor)

Both REPLACE the full set of grants for that asset / nominee, atomically.
Ownership of every referenced asset and nominee is checked before anything
is written, so one user can never grant another user's data.
"""
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from vault.models import Asset

from .models import Assignment, Nominee
from .serializers import AssetAssignmentsSerializer, NomineeAssignmentsSerializer


def _checked_grants(user, grants, key):
    """Make sure every referenced asset/nominee belongs to this owner."""
    ids = {g[key] for g in grants}
    model = Asset if key == "asset" else Nominee
    owned = set(model.objects.filter(owner=user, pk__in=ids).values_list("pk", flat=True))
    if ids - owned:
        raise ValidationError({"assignments": ["Unknown asset or nominee."]})
    return grants


class NomineeAssignmentsMixin:
    """
    Nominee side. In the full project this `assignments` action is a method of
    `NomineeViewSet` (which also handles create/update/delete/resend/reissue);
    it is shown here as a mixin so this module stays self-contained. The
    response uses the viewset's own serializer (`NomineeSerializer`), which
    exposes `asset_ids` (see README, "Read-side hooks").
    """

    @action(detail=True, methods=["put"])
    @transaction.atomic
    def assignments(self, request, pk=None):
        """Replace the full set of assets this nominee receives."""
        nominee = self.get_object()
        serializer = NomineeAssignmentsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        grants = _checked_grants(request.user, serializer.validated_data["assignments"], "asset")
        nominee.assignments.all().delete()
        Assignment.objects.bulk_create(
            Assignment(nominee=nominee, asset_id=g["asset"], wrapped_key=g["wrapped_key"], iv=g["iv"])
            for g in grants
        )
        nominee.refresh_from_db()
        return Response(self.get_serializer(nominee).data)


class AssetAssignmentsView(APIView):
    """Asset side. Replace the full set of nominees who receive one asset."""

    @transaction.atomic
    def put(self, request, asset_id):
        asset = get_object_or_404(Asset, pk=asset_id, owner=request.user)
        serializer = AssetAssignmentsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        grants = _checked_grants(request.user, serializer.validated_data["assignments"], "nominee")
        asset.assignments.all().delete()
        Assignment.objects.bulk_create(
            Assignment(asset=asset, nominee_id=g["nominee"], wrapped_key=g["wrapped_key"], iv=g["iv"])
            for g in grants
        )
        return Response({"nominee_ids": [g["nominee"] for g in grants]})
