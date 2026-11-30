import { useI18n } from '../i18n';
import { CATEGORY } from '../lib/categories';
import { assetName } from '../lib/assignments';
import { Icon } from './ui';
import './assignments.css';

/**
 * Nominee side: tick the assets this nominee receives.
 * Used inside the nominee editor; `chosen` is an array of asset ids.
 */
export default function AssetPicker({ assets, chosen, setChosen }) {
  const { t } = useI18n();
  return (
    <div className="field">
      <span className="label">{t('nominees.receives')}</span>
      {assets.length === 0 ? (
        <p className="faint small">{t('nominees.noAssetsYet')}</p>
      ) : (
        <div style={{ display: 'grid', gap: 8 }}>
          {assets.map((a) => {
            const on = chosen.includes(a.id);
            return (
              <label key={a.id} className={`check${on ? ' on' : ''}`}>
                <input type="checkbox" checked={on} onChange={() => setChosen(on ? chosen.filter((x) => x !== a.id) : [...chosen, a.id])} />
                <Icon icon={CATEGORY[a.category].icon} size={18} style={{ color: 'var(--ink-3)' }} />
                <span style={{ flex: 1 }}>{assetName(a)}</span>
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}
