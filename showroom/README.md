# 3D mebel saloni

Videodagi kabi kirib yuriladigan showroom. `site/` papkasi tayyor statik sayt: istalgan hostingga yuklash kifoya.

| Fayl | Vazifasi |
| --- | --- |
| `site/catalog.js` | Nomlar, narxlar, o‘lchamlar, ranglar, bo‘limlar |
| `site/app.js` | Kamera, yurish, rang almashtirish, savat, chek |
| `site/assets/` | 3D sahna, teksturalar va pishirilgan yorug‘lik |
| `blender/build.py` | Zal va mebel modellari, yorug‘likni pishirish |
| `blender/textures.py` | Yog‘och, mato, marmar teksturalari |
| `blender/pack.py` | Natijani sayt uchun siqish |

## Ishga tushirish

```sh
cd showroom/site && python3 -m http.server 8000
```

## Sahnani qayta yig‘ish

Python 3.11, `bpy==4.5.18`, `numpy<2`, `pillow`, `@gltf-transform/cli@4` va Onest shrifti kerak.

```sh
python blender/textures.py site/assets
python blender/build.py OUT Onest.ttf --preview OUT/p   # tez ko‘rish, ixtiyoriy
python blender/build.py OUT Onest.ttf
python blender/pack.py OUT site/assets node_modules/.bin/gltf-transform
```
