import { useI18n } from '../i18n';
import { Avatar } from './ui';

/** Asset list row: avatars of the nominees who receive this asset (up to 3), or "Not assigned". */
export default function AssignedTo({ asset, nominees }) {
  const { t } = useI18n();
  const nomineeName = (id) => nominees.find((n) => n.id === id)?.name || '';
  return asset.nominee_ids.length > 0 ? (
    <span className="avatars">{asset.nominee_ids.slice(0, 3).map((id) => <Avatar key={id} name={nomineeName(id)} />)}</span>
  ) : <span className="chip">{t('assets.noOne')}</span>;
}
