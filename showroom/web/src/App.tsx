import { lazy, Suspense, useEffect, useState } from 'react';
import { loadData } from './data/api';
import { restoreCart, set, useStore } from './state';
import { Card, Header, Hint, Intro, Joystick } from './ui/Hud';
import { Cart, Checkout, Receipt } from './ui/Cart';
import { BigMap, MiniMap } from './ui/Map';
import Shop from './ui/Shop';

const Scene = lazy(() => import('./three/Scene'));
export default function App() {
  const [ready, setReady] = useState(false), mode = useStore(s => s.mode), item = useStore(s => s.item);
  useEffect(() => { loadData().then(() => { restoreCart(); setReady(true); }).catch(() => set({ error: 'Ma’lumotlar yuklanmadi. Sahifani yangilang.' })); }, []);
  const inside = mode === 'walk' || mode === 'focus';
  return <>
    {ready && <Suspense><Scene /></Suspense>}
    {ready && <Header />}
    {!inside && <Intro />}
    {inside && <MiniMap />}{mode === 'walk' && <Joystick />}<Hint />
    {item && <Card key={item} id={item} />}
    {ready && <><Shop /><Cart /><Checkout /><Receipt /><BigMap /></>}
  </>;
}
