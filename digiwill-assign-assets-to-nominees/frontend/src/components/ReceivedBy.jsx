import { useI18n } from '../i18n';

/** Asset detail drawer: who will receive this asset after release. */
export default function ReceivedBy({ asset, nominees }) {
  const { t } = useI18n();
  const receivers = nominees.filter((n) => asset.nominee_ids.includes(n.id));
  return (
    <div className="detail-field">
      <span className="k">{t('assets.receivedBy')}</span>
      {receivers.length ? (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 4 }}>
          {receivers.map((n) => <span className="chip" key={n.id}>{n.name}</span>)}
        </div>
      ) : <span className="v faint">{t('assets.noReceivers')}</span>}
    </div>
  );
}
