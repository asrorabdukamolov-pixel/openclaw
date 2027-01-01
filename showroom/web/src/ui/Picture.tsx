import { useEffect, useRef, useState } from 'react';
import { chosen, useStore } from '../state';
import { picture } from '../three/world';

/** Product picture drawn from the live 3D model; waits until it is on screen. */
export function Picture({ id, sel, className = '' }: { id: string; sel?: number[]; className?: string }) {
  const ref = useRef<HTMLImageElement>(null), [src, setSrc] = useState(''), ready = useStore(s => s.mode !== 'load'), key = useStore(s => (sel ?? chosen(s, id)).join());
  useEffect(() => {
    if (!ready) return; let on = true; const list = key.split(',').map(Number);
    const io = new IntersectionObserver(e => { if (!e.some(x => x.isIntersecting)) return; io.disconnect(); setTimeout(() => { if (on) picture(id, list).then(u => { if (on) setSrc(u); }).catch(() => {}); }, 20); }, { rootMargin: '150px' });
    io.observe(ref.current!); return () => { on = false; io.disconnect(); };
  }, [id, key, ready]);
  return <img ref={ref} alt="" src={src || undefined} className={`bg-stone-200 object-cover ${className}`} />;
}
