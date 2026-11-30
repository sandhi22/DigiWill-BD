import { api } from './api';
import { grantsFor, unwrapKey, wrapKey } from './keyWrapping';

/** K_n for a nominee, unwrapped with the owner's master key (never sent anywhere). */
const nomineeKn = (mk, nominee) => unwrapKey(mk, nominee.wrapped_key, nominee.key_iv);

/** The label used for an asset in lists (decrypted client-side). */
export function assetName(a) {
  return a.data ? a.data.title || a.data.provider : '—';
}

/**
 * Asset side (asset editor): choose which nominees receive ONE asset.
 *
 *   key        raw 32-byte asset key (AK) of that asset
 *   nominees   all of the owner's nominees (each carries its wrapped K_n)
 *   nomineeIds ids ticked in the editor; replaces whatever was assigned before
 */
export async function setAssetNominees(mk, { assetId, key, nominees, nomineeIds }) {
  const chosen = nominees.filter((n) => nomineeIds.includes(n.id));
  const assignments = await Promise.all(chosen.map(async (n) => {
    const { wrapped, iv } = await wrapKey(await nomineeKn(mk, n), key);
    return { nominee: n.id, wrapped_key: wrapped, iv };
  }));
  await api.put(`/assets/${assetId}/assignments/`, { assignments });
}

/**
 * Nominee side (nominee editor): choose which assets ONE nominee receives.
 *
 *   assets  the picked assets (as returned by the vault API; AK is unwrapped here)
 * Replaces whatever was assigned before and returns the updated nominee.
 */
export async function setNomineeAssets(mk, nominee, assets) {
  const kn = await nomineeKn(mk, nominee);
  return api.put(`/nominees/${nominee.id}/assignments/`, { assignments: await grantsFor(mk, kn, assets) });
}
