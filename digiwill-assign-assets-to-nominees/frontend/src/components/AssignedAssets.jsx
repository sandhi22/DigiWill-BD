import { useI18n } from '../i18n';
import { CATEGORY } from '../lib/categories';
import { assetName } from '../lib/assignments';
import { Icon } from './ui';

/** Nominee card: the assets this nominee will receive. */
export default function AssignedAssets({ nominee, assets }) {
  const { t } = useI18n();
  const theirs = assets.filter((a) => nominee.asset_ids.includes(a.id));
  return (
    <div className="person-assets">
      {theirs.length ? theirs.map((a) => (
        <span className="chip" key={a.id}><Icon icon={CATEGORY[a.category].icon} size={14} />{assetName(a)}</span>
      )) : <span className="faint small">{t('nominees.nothingAssigned')}</span>}
    </div>
  );
}
