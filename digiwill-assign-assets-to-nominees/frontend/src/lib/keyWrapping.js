/**
 * Key-wrapping subset of DigiWill's client-side crypto (Web Crypto API only).
 * Extracted verbatim from `lib/crypto.js`: only what assigning needs.
 *
 *   MK (owner master key, in memory only) ─wraps─▶ AK (one key per asset)
 *   K_n (nominee key, 2-of-2 split)       ─wraps─▶ AK for every asset granted
 *
 * To grant asset A to nominee N the browser unwraps AK with MK and wraps it
 * again under K_n. The server stores only that wrapped blob, so it can never
 * open the asset, and a nominee can open it only after the switch releases
 * the server half of K_n AND they type the card code.
 */
const subtle = globalThis.crypto.subtle;

export class DecryptError extends Error {}

// ---- encoding --------------------------------------------------------------

export function toB64(bytes) {
  let s = '';
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  for (let i = 0; i < arr.length; i += 0x8000) s += String.fromCharCode(...arr.subarray(i, i + 0x8000));
  return btoa(s);
}

export function fromB64(str) {
  const s = atob(str);
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

const random = (n) => globalThis.crypto.getRandomValues(new Uint8Array(n));

// ---- AES-GCM primitives ------------------------------------------------------

const importAes = (raw) => subtle.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']);

async function seal(rawKey, bytes) {
  const iv = random(12);
  const ct = await subtle.encrypt({ name: 'AES-GCM', iv }, await importAes(rawKey), bytes);
  return { ct: new Uint8Array(ct), iv };
}

async function unseal(rawKey, ct, iv) {
  try {
    const pt = await subtle.decrypt({ name: 'AES-GCM', iv }, await importAes(rawKey), ct);
    return new Uint8Array(pt);
  } catch {
    throw new DecryptError('Decryption failed');
  }
}

/** Wrap a raw 32-byte key under another raw key. */
export async function wrapKey(kek, key) {
  const { ct, iv } = await seal(kek, key);
  return { wrapped: toB64(ct), iv: toB64(iv) };
}

export async function unwrapKey(kek, wrappedB64, ivB64) {
  return unseal(kek, fromB64(wrappedB64), fromB64(ivB64));
}

/** An asset's own key, unwrapped with the owner's master key. */
export async function assetKey(mk, asset) {
  return unwrapKey(mk, asset.wrapped_key, asset.key_iv);
}

/** Re-wrap each asset key for one nominee key. */
export async function grantsFor(mk, kn, assets) {
  return Promise.all(
    assets.map(async (asset) => {
      const ak = await assetKey(mk, asset);
      const { wrapped, iv } = await wrapKey(kn, ak);
      return { asset: asset.id, wrapped_key: wrapped, iv };
    }),
  );
}
