"""
Request serializers for assigning assets to nominees.

Extracted from `legacy/serializers.py`. Every grant carries only a wrapped key
and its IV (validated base64, exact lengths); the server cannot read either.

Hardening vs. the original: a request that lists the same nominee/asset twice
now gets a clean 400 instead of a database IntegrityError (HTTP 500).
"""
from rest_framework import serializers

from digiwill.fields import Base64Field, iv_field


class GrantSerializer(serializers.Serializer):
    wrapped_key = Base64Field(decoded_length=48)  # 32-byte asset key + 16-byte GCM tag
    iv = iv_field()


class AssetGrantSerializer(GrantSerializer):
    """Asset side: one grant per nominee."""

    nominee = serializers.IntegerField()


class NomineeGrantSerializer(GrantSerializer):
    """Nominee side: one grant per asset."""

    asset = serializers.IntegerField()


def _no_duplicates(grants, key):
    """One grant per asset/nominee per request (the database enforces this too)."""
    ids = [g[key] for g in grants]
    if len(ids) != len(set(ids)):
        raise serializers.ValidationError("Each item can only appear once.")
    return grants


class AssetAssignmentsSerializer(serializers.Serializer):
    assignments = AssetGrantSerializer(many=True)

    def validate_assignments(self, grants):
        return _no_duplicates(grants, "nominee")


class NomineeAssignmentsSerializer(serializers.Serializer):
    assignments = NomineeGrantSerializer(many=True)

    def validate_assignments(self, grants):
        return _no_duplicates(grants, "asset")
