# Express Market 3D do‘koni

Kirib yuriladigan virtual mebel gipermarketi. React, React Three Fiber, Three.js, Zustand, Tailwind CSS, TypeScript.

| Joyi | Vazifasi |
| --- | --- |
| `web/public/data/products.json` | Markaziy mahsulot bazasi: nom, narx, o‘lcham, material, qoldiq, ranglar |
| `web/public/data/store.json` | Bo‘limlar, yo‘laklar, ranglar palitrasi, chegirma kodlari, to‘lov turlari |
| `web/src/data/api.ts` | Ma’lumot manbasi. Supabase ulanganda faqat shu fayl o‘zgaradi |
| `web/src/three/` | Sahna, yurish, to‘qnashuv, LOD, bo‘lim-bo‘lim yuklash |
| `web/src/ui/` | Mahsulot oynasi, savat, katalog, xarita, rasmiylashtirish |
| `blender/` | Bino va mebel modellari, yorug‘likni pishirish, siqish |

```sh
cd web && npm install
npm run dev      # ishlab chiqish
npm run build    # dist/ papkasi istalgan hostingga yuklanadi
```

## Sahnani qayta yig‘ish

Python 3.11, `bpy==4.5.18`, `numpy<2`, `pillow`, `scipy`, `opencv-python-headless`, `@gltf-transform/cli@4` va Onest shrifti kerak.

```sh
python blender/textures.py web/public/assets
python blender/build.py OUT Onest.ttf --preview OUT/p   # tez ko‘rish, ixtiyoriy
python blender/build.py OUT Onest.ttf
python blender/pack.py OUT web/public/assets node_modules/.bin/gltf-transform
```

## Bosqichlar

1. Bino, bo‘limlar, yurish. 2. Mahsulot oynalari. 3. Savat va rasmiylashtirish. 4. Supabase bazasi va admin panel. 5. Telefonlar uchun tezlashtirish.
