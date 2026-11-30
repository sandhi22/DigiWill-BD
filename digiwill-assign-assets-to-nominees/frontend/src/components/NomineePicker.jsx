import { useI18n } from '../i18n';
import './assignments.css';

/**
 * Asset side: tick the nominees who receive this asset.
 * Used inside the asset editor; `chosen` is an array of nominee ids.
 */
function NomineeChoice({ nominees, chosen, setChosen }) {
  const { t } = useI18n();
  if (!nominees.length) return <p className="faint small">{t('assets.noNomineesYet')}</p>;
  return (
    <div style={{ display: 'grid', gap: 8 }}>
      {nominees.map((n) => {
        const on = chosen.includes(n.id);
        return (
          <label key={n.id} className={`check${on ? ' on' : ''}`}>
            <input type="checkbox" checked={on}
              onChange={() => setChosen(on ? chosen.filter((x) => x !== n.id) : [...chosen, n.id])} />
            <span style={{ flex: 1 }}>{n.name}{n.relation && <span className="faint small"> ({n.relation})</span>}</span>
            {n.status !== 'verified' && <span className="chip warn">{t(`nominees.status.${n.status}`)}</span>}
          </label>
        );
      })}
    </div>
  );
}

export default function NomineePicker({ nominees, chosen, setChosen }) {
  const { t } = useI18n();
  return (
    <div className="field">
      <span className="label">{t('assets.releaseTo')}</span>
      <span className="hint" style={{ marginTop: -2 }}>{t('assets.releaseToHint')}</span>
      <NomineeChoice nominees={nominees} chosen={chosen} setChosen={setChosen} />
    </div>
  );
}
