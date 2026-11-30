/**
 * Proves the zero-knowledge assignment flow with the real Web Crypto API
 * (no mocks, no dependencies):   cd frontend && npm test
 *
 *   owner: MK ─wraps─▶ AK          (asset key)
 *   owner: MK ─wraps─▶ K_n         (nominee key, stored on the nominee record)
 *   assign: AK re-wrapped under K_n  →  the "grant" uploaded to the server
 *   nominee: K_n unwraps the grant → same AK as the owner's
 */
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { DecryptError, assetKey, fromB64, grantsFor, toB64, unwrapKey, wrapKey } from '../src/lib/keyWrapping.js';

const rand = (n) => globalThis.crypto.getRandomValues(new Uint8Array(n));

/** An asset as the vault API returns it: its key wrapped under the owner's master key. */
async function makeAsset(mk, id) {
  const ak = rand(32);
  const { wrapped, iv } = await wrapKey(mk, ak);
  return { ak, asset: { id, wrapped_key: wrapped, key_iv: iv } };
}

test('a grant lets the nominee key recover exactly the asset key', async () => {
  const mk = rand(32);
  const kn = rand(32);
  const a1 = await makeAsset(mk, 1);
  const a2 = await makeAsset(mk, 2);

  const grants = await grantsFor(mk, kn, [a1.asset, a2.asset]);

  assert.deepEqual(grants.map((g) => g.asset), [1, 2]);
  for (const [grant, original] of [[grants[0], a1], [grants[1], a2]]) {
    const recovered = await unwrapKey(kn, grant.wrapped_key, grant.iv);
    assert.deepEqual(recovered, original.ak);
  }
});

test('grants have the exact shape the API validates (48-byte wrapped key, 12-byte IV)', async () => {
  const mk = rand(32);
  const { asset } = await makeAsset(mk, 7);
  const [grant] = await grantsFor(mk, rand(32), [asset]);
  assert.equal(fromB64(grant.wrapped_key).length, 48); // 32-byte key + 16-byte GCM tag
  assert.equal(fromB64(grant.iv).length, 12);
});

test('a different nominee key, or a different master key, cannot open the grant', async () => {
  const mk = rand(32);
  const kn = rand(32);
  const { asset } = await makeAsset(mk, 1);
  const [grant] = await grantsFor(mk, kn, [asset]);

  await assert.rejects(unwrapKey(rand(32), grant.wrapped_key, grant.iv), DecryptError);
  await assert.rejects(grantsFor(rand(32), kn, [asset]), DecryptError); // wrong MK cannot even build grants
});

test('grants for different nominees are independent and use fresh IVs', async () => {
  const mk = rand(32);
  const { asset, ak } = await makeAsset(mk, 1);
  const [k1, k2] = [rand(32), rand(32)];
  const [g1] = await grantsFor(mk, k1, [asset]);
  const [g2] = await grantsFor(mk, k2, [asset]);

  assert.notEqual(g1.iv, g2.iv);
  assert.notEqual(g1.wrapped_key, g2.wrapped_key);
  assert.deepEqual(await unwrapKey(k1, g1.wrapped_key, g1.iv), ak);
  assert.deepEqual(await unwrapKey(k2, g2.wrapped_key, g2.iv), ak);
  await assert.rejects(unwrapKey(k1, g2.wrapped_key, g2.iv), DecryptError);
});

test('a tampered grant is rejected (AES-GCM authentication)', async () => {
  const mk = rand(32);
  const kn = rand(32);
  const { asset } = await makeAsset(mk, 1);
  const [grant] = await grantsFor(mk, kn, [asset]);
  const bytes = fromB64(grant.wrapped_key);
  bytes[0] ^= 1;
  await assert.rejects(unwrapKey(kn, toB64(bytes), grant.iv), DecryptError);
});
