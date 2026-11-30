"""
Tests for "Assign digital assets to nominees".

Run from `backend/`:   python manage.py test legacy.test_assignments

They use the real register / vault / asset / nominee endpoints as setup, so
they need the Accounts, Vault and Nominees modules to be present.
"""
import base64
import os

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from accounts.models import User
from legacy.models import Assignment, Nominee


def b64(n):
    return base64.b64encode(os.urandom(n)).decode()


def key_material():
    return {"server_share": b64(32), "wrapped_key": b64(48), "key_iv": b64(12), "card_hint": "AB12"}


def asset_payload(category="mobile_banking"):
    return {"category": category, "ciphertext": b64(200), "iv": b64(12), "wrapped_key": b64(48), "key_iv": b64(12)}


def grant(**who):
    """One grant: the asset key re-wrapped for a nominee (random bytes stand in for real ciphertext)."""
    return {**who, "wrapped_key": b64(48), "iv": b64(12)}


@override_settings(MEDIA_ROOT="/tmp/digiwill-test-media")
class AssignAssetsToNomineesTests(APITestCase):
    def setUp(self):
        cache.clear()  # throttling counters

    # ---- helpers ---------------------------------------------------------

    def register(self, email="rahim@example.com"):
        res = self.client.post("/api/auth/register/", {
            "email": email, "full_name": "Rahim Uddin", "password": "kantha-stitch-42", "language": "bn",
        })
        self.assertEqual(res.status_code, 201, res.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return User.objects.get(email=email)

    def setup_vault(self):
        res = self.client.post("/api/vault/key/", {
            "kdf_salt": b64(16), "kdf_iterations": 600000, "wrapped_master_key": b64(48), "wrap_iv": b64(12),
        })
        self.assertEqual(res.status_code, 201, res.data)

    def add_asset(self, category="mobile_banking"):
        res = self.client.post("/api/vault/assets/", asset_payload(category))
        self.assertEqual(res.status_code, 201, res.data)
        return res.data

    def add_nominee(self, email="karima@example.com", name="Karima"):
        res = self.client.post("/api/nominees/", {"name": name, "email": email, "relation": "Sister", **key_material()})
        self.assertEqual(res.status_code, 201, res.data)
        return Nominee.objects.get(pk=res.data["id"])

    def owner_with_vault(self, email="rahim@example.com"):
        user = self.register(email)
        self.setup_vault()
        return user

    def put_asset_side(self, asset_id, grants):
        return self.client.put(f"/api/assets/{asset_id}/assignments/", {"assignments": grants}, format="json")

    def put_nominee_side(self, nominee_id, grants):
        return self.client.put(f"/api/nominees/{nominee_id}/assignments/", {"assignments": grants}, format="json")

    # ---- asset side (asset editor) ---------------------------------------

    def test_asset_side_assigns_and_both_sides_read_it_back(self):
        self.owner_with_vault()
        asset, nominee = self.add_asset(), self.add_nominee()
        res = self.put_asset_side(asset["id"], [grant(nominee=nominee.id)])
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["nominee_ids"], [nominee.id])
        self.assertEqual(self.client.get(f"/api/vault/assets/{asset['id']}/").data["nominee_ids"], [nominee.id])
        self.assertEqual(self.client.get(f"/api/nominees/{nominee.id}/").data["asset_ids"], [asset["id"]])

    def test_asset_side_replaces_the_previous_set(self):
        self.owner_with_vault()
        asset = self.add_asset()
        n1, n2 = self.add_nominee("a@example.com", "A"), self.add_nominee("b@example.com", "B")
        self.put_asset_side(asset["id"], [grant(nominee=n1.id), grant(nominee=n2.id)])
        self.assertEqual(Assignment.objects.filter(asset_id=asset["id"]).count(), 2)
        res = self.put_asset_side(asset["id"], [grant(nominee=n2.id)])
        self.assertEqual(res.data["nominee_ids"], [n2.id])
        self.assertEqual(list(Assignment.objects.filter(asset_id=asset["id"]).values_list("nominee_id", flat=True)), [n2.id])

    def test_asset_side_empty_list_unassigns_everyone(self):
        self.owner_with_vault()
        asset, nominee = self.add_asset(), self.add_nominee()
        self.put_asset_side(asset["id"], [grant(nominee=nominee.id)])
        res = self.put_asset_side(asset["id"], [])
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["nominee_ids"], [])
        self.assertFalse(Assignment.objects.exists())

    # ---- nominee side (nominee editor) -----------------------------------

    def test_nominee_side_assigns_several_assets(self):
        self.owner_with_vault()
        a1, a2 = self.add_asset(), self.add_asset("email")
        nominee = self.add_nominee()
        res = self.put_nominee_side(nominee.id, [grant(asset=a["id"]) for a in (a1, a2)])
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(sorted(res.data["asset_ids"]), sorted([a1["id"], a2["id"]]))
        self.assertEqual(self.client.get(f"/api/vault/assets/{a1['id']}/").data["nominee_ids"], [nominee.id])

    def test_nominee_side_replaces_the_previous_set(self):
        self.owner_with_vault()
        a1, a2 = self.add_asset(), self.add_asset("email")
        nominee = self.add_nominee()
        self.put_nominee_side(nominee.id, [grant(asset=a1["id"])])
        res = self.put_nominee_side(nominee.id, [grant(asset=a2["id"])])
        self.assertEqual(res.data["asset_ids"], [a2["id"]])

    def test_same_asset_can_go_to_many_nominees_and_back(self):
        self.owner_with_vault()
        asset = self.add_asset()
        n1, n2 = self.add_nominee("a@example.com", "A"), self.add_nominee("b@example.com", "B")
        self.put_nominee_side(n1.id, [grant(asset=asset["id"])])
        self.put_nominee_side(n2.id, [grant(asset=asset["id"])])
        self.assertEqual(sorted(self.client.get(f"/api/vault/assets/{asset['id']}/").data["nominee_ids"]), sorted([n1.id, n2.id]))

    # ---- security --------------------------------------------------------

    def test_cannot_assign_someone_elses_asset(self):
        self.owner_with_vault()
        foreign = self.add_asset()
        self.owner_with_vault("other@example.com")
        nominee = self.add_nominee()
        res = self.put_nominee_side(nominee.id, [grant(asset=foreign["id"])])
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Assignment.objects.exists())

    def test_cannot_assign_to_someone_elses_nominee(self):
        self.owner_with_vault()
        foreign_nominee = self.add_nominee()
        self.owner_with_vault("other@example.com")
        asset = self.add_asset()
        res = self.put_asset_side(asset["id"], [grant(nominee=foreign_nominee.id)])
        self.assertEqual(res.status_code, 400)
        self.assertFalse(Assignment.objects.exists())

    def test_cannot_touch_assignments_of_someone_elses_asset_or_nominee(self):
        self.owner_with_vault()
        asset, nominee = self.add_asset(), self.add_nominee()
        self.owner_with_vault("other@example.com")
        self.assertEqual(self.put_asset_side(asset["id"], []).status_code, 404)
        self.assertEqual(self.put_nominee_side(nominee.id, []).status_code, 404)

    def test_requires_login(self):
        self.client.credentials()
        self.assertEqual(self.put_asset_side(1, []).status_code, 401)
        self.assertEqual(self.put_nominee_side(1, []).status_code, 401)

    def test_rejects_malformed_grants_and_leaves_existing_ones_untouched(self):
        self.owner_with_vault()
        asset, nominee = self.add_asset(), self.add_nominee()
        self.put_asset_side(asset["id"], [grant(nominee=nominee.id)])
        bad_key = {"nominee": nominee.id, "wrapped_key": "not base64!", "iv": b64(12)}
        short_key = {"nominee": nominee.id, "wrapped_key": b64(10), "iv": b64(12)}
        for bad in (bad_key, short_key, {"nominee": nominee.id}):
            self.assertEqual(self.put_asset_side(asset["id"], [bad]).status_code, 400)
        self.assertEqual(Assignment.objects.filter(asset_id=asset["id"]).count(), 1)

    def test_duplicate_grants_in_one_request_are_rejected_not_a_server_error(self):
        self.owner_with_vault()
        asset, nominee = self.add_asset(), self.add_nominee()
        res = self.put_asset_side(asset["id"], [grant(nominee=nominee.id), grant(nominee=nominee.id)])
        self.assertEqual(res.status_code, 400, res.data)
        res = self.put_nominee_side(nominee.id, [grant(asset=asset["id"]), grant(asset=asset["id"])])
        self.assertEqual(res.status_code, 400, res.data)

    # ---- lifecycle -------------------------------------------------------

    def test_deleting_an_asset_or_a_nominee_removes_their_grants(self):
        self.owner_with_vault()
        a1, a2 = self.add_asset(), self.add_asset("email")
        n1, n2 = self.add_nominee("a@example.com", "A"), self.add_nominee("b@example.com", "B")
        self.put_nominee_side(n1.id, [grant(asset=a1["id"]), grant(asset=a2["id"])])
        self.put_nominee_side(n2.id, [grant(asset=a1["id"])])
        self.assertEqual(Assignment.objects.count(), 3)
        self.client.delete(f"/api/vault/assets/{a1['id']}/")
        self.assertEqual(Assignment.objects.count(), 1)
        self.client.delete(f"/api/nominees/{n1.id}/")
        self.assertEqual(Assignment.objects.count(), 0)
