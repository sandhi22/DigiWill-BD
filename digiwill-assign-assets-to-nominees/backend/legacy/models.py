"""
Assignment: which nominee receives which asset.

Extracted from `legacy/models.py` (full project). In the full project this
class sits next to `Nominee`, `Switch` and `Activity`; here only the
assignment model is kept.

How it works (zero-knowledge):
  * Every asset has its own key AK, wrapped by the owner's master key.
  * Every nominee has a key K_n (browser-generated 2-of-2 split).
  * Assigning asset A to nominee N means the *browser* re-wraps AK under K_n
    and uploads only that wrapped blob. The server never sees AK or K_n.
"""
from django.db import models


class Assignment(models.Model):
    """Grants one nominee one asset: the asset key re-wrapped under K_n."""

    nominee = models.ForeignKey("legacy.Nominee", on_delete=models.CASCADE, related_name="assignments")
    asset = models.ForeignKey("vault.Asset", on_delete=models.CASCADE, related_name="assignments")
    wrapped_key = models.CharField(max_length=128)
    iv = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["nominee", "asset"], name="unique_assignment"),
        ]
