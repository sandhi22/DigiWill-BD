/**
 * Translations used by the assignment screens (English + Bangla).
 *
 * These are the exact keys from i18n/en.js and i18n/bn.js. In the full project
 * they live inside the "assets" and "nominees" sections of those files; merge
 * these two objects into them (the module's components read t('assets.…') and
 * t('nominees.…')). `nominees.status` is shared with the Nominees module.
 */
export const en = {
  assets: {
    releaseTo: 'Who receives this',
    releaseToHint: 'Only the people you tick here can open this item after release.',
    noNomineesYet: 'Add a nominee first, then come back to choose who receives this.',
    receivedBy: 'Received by',
    noReceivers: 'No one yet — this stays private even after release.',
    noOne: 'Not assigned',
  },
  nominees: {
    receives: 'What they receive',
    noAssetsYet: 'Your vault is empty. You can choose what they receive later.',
    nothingAssigned: 'Nothing assigned yet',
    status: {
      invited: 'Waiting to accept',
      verified: 'Accepted',
      declined: 'Declined',
    },
  },
};

export const bn = {
  assets: {
    releaseTo: 'কে পাবেন',
    releaseToHint: 'হস্তান্তরের পর শুধু এখানে টিক দেওয়া মানুষেরাই এটি খুলতে পারবেন।',
    noNomineesYet: 'আগে একজন নমিনি যোগ করুন, তারপর এখানে ফিরে ঠিক করুন কে পাবেন।',
    receivedBy: 'পাবেন',
    noReceivers: 'এখনো কেউ নন — হস্তান্তরের পরও এটি গোপন থাকবে।',
    noOne: 'কাউকে দেওয়া হয়নি',
  },
  nominees: {
    receives: 'তিনি কী পাবেন',
    noAssetsYet: 'আপনার ভল্ট খালি। কী পাবেন তা পরে ঠিক করতে পারবেন।',
    nothingAssigned: 'এখনো কিছু নির্ধারণ করা হয়নি',
    status: {
      invited: 'সম্মতির অপেক্ষায়',
      verified: 'সম্মত',
      declined: 'অসম্মত',
    },
  },
};
