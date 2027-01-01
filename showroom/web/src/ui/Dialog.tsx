import { useEffect, useRef, type ReactNode } from 'react';
import { set, useStore, type Panel } from '../state';

export function Dialog({ id, title, side, children }: { id: Exclude<Panel, null>; title: string; side?: 'right' | 'full' | 'centre'; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null), open = useStore(s => s.panel === id);
  useEffect(() => { const d = ref.current!; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  const close = () => { if (useStore.getState().panel === id) set({ panel: null }); };
  return <dialog ref={ref} className={`sheet ${side ?? 'right'}`} aria-label={title} onClose={close} onClick={e => { if (e.target === ref.current) close(); }}>
    {open && <div className="flex h-full min-h-0 flex-col"><div className="flex items-center justify-between px-5 pt-4"><h2 className="text-2xl font-semibold">{title}</h2><button className="x" onClick={close} aria-label="Yopish">×</button></div>{children}</div>}
  </dialog>;
}
