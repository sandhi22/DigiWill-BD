# DigiWill BD — Assign Digital Assets to Nominees

Module extracted from the DigiWill BD project (SE331 · Group 01 · Fall 2026).
It lets an owner decide **which nominee receives which digital asset**, from either side:

- **Asset side** — in the asset editor, tick the nominees who receive this asset.
- **Nominee side** — in the nominee editor, tick the assets this nominee receives.

Both paths produce the same result and **replace the full set** of grants for that asset / nominee.

---

## How it works (zero-knowledge)

DigiWill never lets the server read an asset. Assigning is therefore a *key operation done in the browser*:

```
owner's master key (MK, memory only)
   ├─ unwraps ─▶ AK   asset key (one per asset)
   └─ unwraps ─▶ K_n  nominee key (2-of-2: server share + Legacy Card code)

assign asset A to nominee N:   grant = AES-GCM( K_n , AK )     ← computed in the browser
browser ── PUT grant (wrapped_key, iv) ──▶ server stores it, cannot open it
```

After the owner's Dead Man's Switch releases, the nominee derives K_n (server share + card code), unwraps the grant to get AK, and decrypts **only the assets assigned to them**. An asset that was never assigned stays private forever.

---

## API

Both endpoints require a logged-in owner (JWT) and both **replace** the whole set atomically.

| Side | Request | Body |
|---|---|---|
| Asset | `PUT /api/assets/<asset_id>/assignments/` | `{"assignments": [{"nominee": 3, "wrapped_key": "<b64 48 B>", "iv": "<b64 12 B>"}]}` |
| Nominee | `PUT /api/nominees/<nominee_id>/assignments/` | `{"assignments": [{"asset": 9, "wrapped_key": "<b64 48 B>", "iv": "<b64 12 B>"}]}` |

Responses: asset side → `{"nominee_ids": [...]}`; nominee side → the updated nominee (with `asset_ids`).

Validation and safety:

- Every `asset` / `nominee` id must belong to the requesting owner, otherwise **400** (`Unknown asset or nominee.`); nothing is written.
- Another user's asset or nominee in the URL → **404**. No token → **401**.
- `wrapped_key` must be valid base64 that decodes to exactly 48 bytes, `iv` exactly 12 bytes.
- The same asset/nominee twice in one request → **400** (see *Hardening* below).
- Deleting an asset or a nominee removes its grants (`ON DELETE CASCADE`).

### Data model

`Assignment(nominee, asset, wrapped_key, iv, created_at)` with a unique constraint on `(nominee, asset)`.
`Asset.assignments` and `Nominee.assignments` are the reverse relations.

---

## What is in this folder

```
backend/legacy/
  models.py            Assignment model
  serializers.py       grant serializers (+ duplicate check)
  views.py             PUT endpoints for both sides, ownership check
  urls.py              route for the asset side (nominee side comes from the router)
  admin.py             read-only AssignmentInline for the Nominee admin page
  test_assignments.py  13 API tests
frontend/
  src/lib/keyWrapping.js           re-wrapping crypto (wrapKey, unwrapKey, grantsFor)
  src/lib/assignments.js           setAssetNominees(), setNomineeAssets(), assetName()
  src/components/NomineePicker.jsx asset editor: choose nominees
  src/components/AssetPicker.jsx   nominee editor: choose assets
  src/components/ReceivedBy.jsx    asset detail: "Received by"
  src/components/AssignedTo.jsx    asset list row: nominee avatars / "Not assigned"
  src/components/AssignedAssets.jsx nominee card: assigned asset chips
  src/components/assignments.css   checkbox-row styles
  src/i18n/assignments.js          English + Bangla strings
  tests/keyWrapping.test.js        5 crypto tests (real Web Crypto, no mocks)
```

Each file mirrors where the code lives in the full project (`legacy/` app on the backend, `src/` on the frontend), but only the assignment code is kept, so read these files as this module rather than copying them over the full project's files. `views.py` presents the nominee-side endpoint as `NomineeAssignmentsMixin`; in the full project that `assignments` action is a method of `NomineeViewSet`.

---

## What this module needs from the rest of the project

This is one part of a larger system, so it plugs into three other parts:

| From | What is used |
|---|---|
| Accounts | JWT login, `request.user` |
| Vault (Add digital asset) | `vault.Asset` model, `/api/vault/assets/` endpoint, `categories.js`, the owner's master key (`useVault().mk`) |
| Nominees | `Nominee` model with `wrapped_key` / `key_iv` (K_n wrapped by MK), `NomineeViewSet`, `lib/api.js`, `components/ui.jsx`, `nominees.status.*` strings |

### Read-side hooks (small, live in the other modules)

The pickers and display components read `asset.nominee_ids` and `nominee.asset_ids`, which come from these two serializer fields:

```python
# vault/serializers.py  (AssetSerializer)
nominee_ids = serializers.SerializerMethodField()
def get_nominee_ids(self, asset):
    return [a.nominee_id for a in asset.assignments.all()]

# legacy/serializers.py (NomineeSerializer)
asset_ids = serializers.SerializerMethodField()
def get_asset_ids(self, nominee):
    return [a.asset_id for a in nominee.assignments.all()]
```

Both viewsets should use `.prefetch_related("assignments")` to avoid one query per row.

### Wiring

```python
# config/urls.py
path("api/", include("legacy.urls")),
```

```jsx
// Asset editor (asset side). `key` is the raw asset key returned by encryptAsset().
const [chosen, setChosen] = useState(asset?.nominee_ids || []);
<NomineePicker nominees={nominees} chosen={chosen} setChosen={setChosen} />
await setAssetNominees(mk, { assetId: saved.id, key, nominees, nomineeIds: chosen });

// Nominee editor (nominee side)
const [chosen, setChosen] = useState(nominee?.asset_ids || []);
<AssetPicker assets={assets} chosen={chosen} setChosen={setChosen} />
await setNomineeAssets(mk, nominee, assets.filter((a) => chosen.includes(a.id)));
```

When a nominee is created, the Nominees module generates K_n and calls `grantsFor(mk, kn, assets)` (exported from `keyWrapping.js`) for the first set of grants.

---

## Run the tests

```bash
# Backend: copy test_assignments.py into the full project's backend/legacy/ folder, then
cd backend
python manage.py test legacy.test_assignments     # 13 tests

# Frontend crypto tests (this folder only, no npm install needed, Node 20+)
cd frontend
npm test                                          # 5 tests
```

The backend tests create real users, vaults, assets and nominees through the public API and cover: both sides, replace semantics, empty list (unassign all), one asset to many nominees, cross-user protection (400 / 404 / 401), malformed base64 and wrong key lengths, duplicate grants, and cascade deletes. The frontend tests prove with the real Web Crypto API that a nominee key recovers exactly the owner's asset key, that wrong keys and tampered grants are rejected, and that grants for different nominees are independent.

---

## Hardening compared with the original implementation

While testing, one case in the original code returned **HTTP 500**: listing the same nominee (or asset) twice in a single request hit the database unique constraint. The grant serializers now reject duplicates with a clean **400** (`Each item can only appear once.`). The browser UI never sends duplicates, so normal use is unchanged.

## Out of scope (other modules)

- Dead Man's Switch, invitations and the release flow, where nominees open what was assigned to them.
- Legacy Card issue / reissue (reissue re-wraps grants with the same `grantsFor`).
- Creating, editing and deleting assets and nominees themselves.
