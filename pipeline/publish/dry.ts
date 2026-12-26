// Stand-ins that never change anything outside this program.
import type {Store} from './store';
import {PLATFORMS} from '../social/types';
import type {Channel, NewPost, Publisher, State} from './types';

/** Reads from the real Buffer account when there is one, but only pretends to upload, create and delete. */
export function dryPublisher(real: Publisher | null, log: (s: string) => void): Publisher & {created: NewPost[]} {
  const created: NewPost[] = [];
  let n = 0;
  const demo: Channel[] = PLATFORMS.map((platform) => ({id: `demo-${platform}`, platform, name: 'demo account', connected: true}));
  return {
    created,
    channels: async () => (real ? real.channels() : {organizationId: 'demo', channels: demo}),
    posts: async (ids) => (real ? real.posts(ids) : []),
    upload: async (file) => { log(`  would upload ${file}`); return `dry-upload-${++n}`; },
    create: async (p) => { created.push(p); log(`  would schedule on ${p.channel.platform} (${p.channel.name}) for ${p.dueAt}: ${p.title}`); return `dry-post-${++n}`; },
    remove: async (id) => log(`  would take back ${id}`),
  };
}

/** Starts from the real state and forgets every change. */
export function dryStore(store: Store, approve: boolean): Pick<Store, 'load' | 'save' | 'flag'> {
  return {
    load: () => {
      const s: State = structuredClone(store.load());
      if (approve) s.approvals.daily ??= 'dry run';
      return s;
    },
    save: () => {},
    flag: (n) => store.flag(n),
  };
}
