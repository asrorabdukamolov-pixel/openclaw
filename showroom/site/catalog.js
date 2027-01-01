// Do'kon ma'lumotlari: nom, narx (so'm), o'lcham (sm: eni x chuqurligi x balandligi) va ranglar shu yerda o'zgaradi.
export const SHOP = { name: 'Express Market' };

const WOOD = [['Oq', 'f2f0ec'], ['Sonoma eman', 'd9c3a0'], ['Eman', 'b98d5f'], ['Yong‘oq', '6b4a33'], ['Venge', '38291f'], ['Kulrang', '8b8d8e']];
export const PALETTES = {
  fab: [['Qum', 'b9ab98'], ['Sut', 'e6dccb'], ['Terrakota', 'a4552f'], ['Zaytun', '5d6b57'], ['Dengiz', '3f5670'], ['Bordo', '7c2f3b'], ['Kulrang', '8a8a8a'], ['Antratsit', '3b3c40']],
  wood: WOOD,
  front: [...WOOD, ['Zaytun', '7f8f84'], ['Havorang', 'a9c0cb']],
  metal: [['Qora', '20201f'], ['Xantal', 'd9a441'], ['Oq', 'efece6'], ['Yashil', '4c6a5a'], ['Bordo', '7c2f3b']],
  rug: [['Qum', 'cfc4b2'], ['Kulrang', 'a7a8a8'], ['Terrakota', 'b57a5c'], ['Ko‘k', '6d8299']],
  stone: [['Oq', 'efece6'], ['Bej', 'dccfb9'], ['Kulrang', 'a9a9a7'], ['Qora', '35363a']],
};

// eye: kamera turadigan joy [x, z]; look: qaraydigan nuqtasi; box: mebelni aylantirganda kamera chiqmaydigan chegara [x0, x1, z0, z1]
export const ZONES = [
  { id: 'hall', name: 'Prixojka', eye: [-5.9, 4.9], look: [-10.5, .95, 5.5], box: [-10.9, -5.2, 3.9, 6.8] },
  { id: 'zal', name: 'Zal', eye: [-5.2, 1.9], look: [-9.8, .85, 1.1], box: [-10.9, -5, -1.25, 3.65] },
  { id: 'kitchen', name: 'Oshxona', eye: [-5.4, -2], look: [-10, .95, -4.5], box: [-10.9, -4.9, -6.9, -1.55] },
  { id: 'bed', name: 'Yotoqxona', eye: [-1.3, -.3], look: [-2.2, .75, -5.6], box: [-4.45, .25, -6.9, .3] },
  { id: 'kids', name: 'Bolalar', eye: [3, -.5], look: [2.5, .75, -5.8], box: [.55, 4.45, -6.9, .2] },
  { id: 'office', name: 'Ish burchagi', eye: [5.9, -1], look: [6.35, .85, -5.9], box: [4.75, 7.85, -6.9, -.4] },
  { id: 'bath', name: 'Sanuzel', eye: [9, -2.3], look: [9.5, 1, -6.6], box: [8.15, 10.9, -6.9, -1.5] },
  { id: 'ward', name: 'Shkaflar', eye: [6.9, -.6], look: [10.6, 1.15, -.3], box: [6.4, 10.9, -2.9, 2.7] },
  { id: 'walls', name: 'Devor qoplamalari', eye: [7.3, 3.9], look: [10.9, 1.3, 4.25], box: [6.5, 10.85, 2, 6.7] },
  { id: 'puf', name: 'Pufiklar', eye: [3.9, 4.3], look: [4.6, .55, 1], box: [2, 7.4, -1.6, 5] },
  { id: 'tumba', name: 'Tumbalar', eye: [-1.2, 4.5], look: [-1.2, 1.05, 1.1], box: [-4.6, 2.2, 1.2, 6.5] },
  { id: 'komod', name: 'Komodlar', eye: [-1.2, -2.3], look: [-1.2, .75, 1], box: [-4.4, 2, -3, 1] },
  { id: 'cash', name: 'Kassa', eye: [5.6, 3.6], look: [6.9, 1, 5.9], box: [3, 9, 2, 6] },
];

// Yo'lak tugunlari [x, z]: kamera bir bo'limdan boshqasiga faqat shu yo'ldan yuradi
export const ROUTE = {
  nodes: [[0, 6.2], [-1.2, 4.3], [-5.3, 4.5], [-5.4, 1], [-5.3, -1.7], [-1.2, -1.6], [2.5, -1.4], [6.9, -1.4], [9, -2.7], [7.6, .9], [7.4, 3.7], [3.4, 4.2], [2.5, 1.4]],
  links: [[0, 1], [0, 11], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8], [7, 9], [9, 10], [10, 11], [11, 1], [11, 12], [12, 6]],
};

const fab = m => ({ label: 'Mato', mat: m, pal: 'fab' }), wood = m => ({ label: 'Yog‘och', mat: m, pal: 'wood' });
const ldsp = id => [{ label: 'Fasad', mat: id + '.front', pal: 'front' }, { label: 'Korpus', mat: id + '.body', pal: 'wood' }];
const T = { A: ['ochiq bo‘limli', 'Bitta tortma, ochiq bo‘lim', 320, 50], B: ['2 tortmali', 'Ikki tortma', 350, 50], C: ['3 tortmali', 'Uch tortma', 420, 56], D: ['eshikli', 'Eshik va tortma', 380, 50], E: ['ochiq', 'Ikki ochiq bo‘lim', 260, 50] };
const tumbas = Object.entries(T).flatMap(([k, [n, text, price, h]]) => [40, 50].map(w => ({ id: `tum${k}${w}`, zone: 'tumba', name: `Tumba ${n}, ${w} sm`, price: (price + (w === 50 ? 40 : 0)) * 1000, size: [w, 40, h], text, opts: ldsp(`tum${k}${w}`), az: 20 })));

// free: atrofidan to'liq aylanib ko'rish mumkin; az: boshlang'ich burchak (old tomonga nisbatan, gradus)
export const PRODUCTS = [
  { id: 'hall', zone: 'hall', name: 'Prixojka 125 sm', price: 1090000, size: [125, 36, 200], text: 'O‘rindiq, ilgich, ko‘zgu va poyabzal bo‘limi', opts: [...ldsp('hall'), { label: 'O‘rindiq', mat: 'hall.seat', pal: 'fab' }], az: 22 },
  { id: 'sofa', zone: 'zal', name: 'Divan, uch kishilik', price: 8900000, size: [232, 98, 88], text: 'Yumshoq o‘rindiq va suyanchiq', opts: [fab('sofa.fab'), wood('sofa.wood')], az: 28 },
  { id: 'arm', zone: 'zal', name: 'Yumaloq kreslo', price: 3650000, size: [84, 78, 80], text: 'Atrofini o‘rab turuvchi suyanchiq', opts: [fab('arm.fab'), wood('arm.wood')], free: 1, az: -25 },
  { id: 'coffee', zone: 'zal', name: 'Jurnal stoli, juft', price: 2150000, size: [132, 100, 49], text: 'Yog‘och va marmar, ikki stoldan iborat', opts: [wood('coffee.wood')], free: 1, az: 30 },
  { id: 'tv', zone: 'zal', name: 'TV tumba 184 sm', price: 3200000, size: [184, 42, 53], text: 'Reykali old panel', opts: [wood('tv.wood')], az: 24 },
  { id: 'lamp', zone: 'zal', name: 'Egma torsher', price: 1290000, size: [81, 33, 179], text: 'Marmar asosli', opts: [{ label: 'Qalpoq', mat: 'lamp.shade', pal: 'metal' }], az: 100 },
  { id: 'rug', zone: 'zal', name: 'Gilam 300 × 230', price: 1850000, size: [300, 230, 2], text: 'Qisqa tukli', opts: [{ label: 'Rang', mat: 'rug.fab', pal: 'rug' }], free: 1, az: 25 },
  { id: 'kitchen', zone: 'kitchen', name: 'Oshxona garnituri 3,65 m', price: 14800000, size: [365, 58, 218], text: 'Yuqori, pastki modullar va penal', opts: [...ldsp('kitchen').map(o => ({ ...o, mat: o.mat.replace('kitchen', 'kit') })), { label: 'Stoleshnitsa', mat: 'kit.top', pal: 'wood' }], az: 20 },
  { id: 'table', zone: 'kitchen', name: 'Oshxona stoli 210 sm', price: 5400000, size: [210, 96, 75], text: 'Olti kishilik, yumaloq burchakli', opts: [wood('table.wood')], free: 1, az: 35 },
  { id: 'chair', zone: 'kitchen', name: 'Yumshoq stul', price: 890000, size: [52, 52, 79], text: 'Belni ushlab turadigan suyanchiq', opts: [fab('chair.fab'), wood('chair.wood')], free: 1, az: 150 },
  { id: 'pend', zone: 'kitchen', name: 'Osma chiroq, uchtalik', price: 1680000, size: [161, 37, 20], text: 'Stol ustiga', opts: [{ label: 'Qalpoq', mat: 'pend.shade', pal: 'metal' }], free: 1, az: 20 },
  { id: 'bed', zone: 'bed', name: 'Krovat 160 × 200', price: 9800000, size: [182, 220, 115], text: 'Yumshoq bosh qismli', opts: [fab('bed.fab')], az: 35 },
  { id: 'night', zone: 'bed', name: 'Krovat yoni tumbasi', price: 390000, size: [46, 40, 50], text: 'Ikki tortma', opts: ldsp('night'), az: -18 },
  { id: 'bench', zone: 'bed', name: 'Banketka 130 sm', price: 1450000, size: [130, 45, 48], text: 'Krovat oldi uchun yumshoq o‘rindiq', opts: [fab('bench.fab'), wood('bench.wood')], free: 1, az: 30 },
  { id: 'kbed', zone: 'kids', name: 'Bolalar krovati «Uycha»', price: 3950000, size: [98, 198, 184], text: '90 × 190 matras uchun, himoya to‘sig‘i bilan', opts: [{ label: 'Karkas', mat: 'kbed.body', pal: 'front' }, { label: 'Yon taxta', mat: 'kbed.front', pal: 'front' }, { label: 'Choyshab', mat: 'kbed.fab', pal: 'fab' }], az: 40 },
  { id: 'kdesk', zone: 'kids', name: 'Parta 100 sm', price: 850000, size: [100, 50, 75], text: 'Uch tortmali dars stoli', opts: ldsp('kdesk'), az: -22 },
  { id: 'kshelf', zone: 'kids', name: 'Kitob va o‘yinchoq javoni', price: 1150000, size: [100, 34, 110], text: 'Pastida ikki tortma', opts: ldsp('kshelf'), az: 20 },
  { id: 'desk', zone: 'office', name: 'Ish stoli 160 sm', price: 3900000, size: [160, 75, 75], text: 'Uch tortmali, metall oyoqli', opts: [wood('desk.wood')], free: 1, az: -28 },
  { id: 'ochair', zone: 'office', name: 'Ofis kreslosi', price: 2350000, size: [68, 66, 104], text: 'Aylanadi, balandligi sozlanadi', opts: [fab('ochair.fab')], free: 1, az: -40 },
  { id: 'shelf', zone: 'office', name: 'Kitob javoni 220 sm', price: 5200000, size: [220, 34, 210], text: 'Ochiq va yopiq bo‘limli', opts: [wood('shelf.wood')], az: -18 },
  { id: 'van', zone: 'bath', name: 'Lavabo tumbasi, ko‘zguli', price: 2650000, size: [80, 48, 164], text: 'Osma tumba, lavabo va ko‘zguli shkaf', opts: [{ label: 'Fasad', mat: 'van.front', pal: 'front' }, { label: 'Korpus', mat: 'van.body', pal: 'wood' }], az: 18 },
  { id: 'penal', zone: 'bath', name: 'Osma penal 170 sm', price: 1350000, size: [35, 34, 170], text: 'Ikki eshik, ochiq bo‘lim', opts: [{ label: 'Fasad', mat: 'pen.front', pal: 'front' }, { label: 'Korpus', mat: 'pen.body', pal: 'wood' }], az: -24 },
  { id: 'ward4', zone: 'ward', name: 'Shkaf 4 eshikli, 200 sm', price: 5900000, size: [200, 60, 230], text: 'Ikki keng bo‘lim', opts: ldsp('ward4'), az: 24 },
  { id: 'ward3', zone: 'ward', name: 'Shkaf 3 bo‘limli, 150 sm', price: 4700000, size: [150, 60, 230], text: 'Tortma va ochiq polka bilan', opts: ldsp('ward3'), az: 18 },
  { id: 'ward2', zone: 'ward', name: 'Shkaf 2 eshikli, 100 sm', price: 2900000, size: [100, 60, 230], text: 'Kichik xona uchun', opts: ldsp('ward2'), az: -20 },
  { id: 'panA', zone: 'walls', name: 'Reykali panel', price: 420000, size: [64, 3, 250], text: 'Qora asosda yog‘och reyka', opts: [{ label: 'Rang', mat: 'panA.pan', pal: 'wood' }], az: 25 },
  { id: 'panB', zone: 'walls', name: 'Yog‘och panel', price: 360000, size: [64, 2, 250], text: 'Tekis LDSP panel', opts: [{ label: 'Rang', mat: 'panB.pan', pal: 'wood' }], az: 25 },
  { id: 'panC', zone: 'walls', name: 'Marmar panel', price: 480000, size: [64, 1, 250], text: 'Yaltiroq, tosh naqshli', opts: [{ label: 'Rang', mat: 'panC.pan', pal: 'stone' }], az: -25 },
  { id: 'panD', zone: 'walls', name: 'Yumshoq panel', price: 690000, size: [64, 5, 250], text: 'Mato qoplangan, kvadratli', opts: [{ label: 'Mato', mat: 'panD.pan', pal: 'fab' }], az: -25 },
  { id: 'panE', zone: 'walls', name: 'To‘lqinli panel', price: 390000, size: [64, 3, 250], text: 'Vertikal to‘lqin relyefi', opts: [{ label: 'Rang', mat: 'panE.pan', pal: 'front' }], az: -25 },
  { id: 'pufA', zone: 'puf', name: 'Yumaloq pufik, buklé', price: 450000, size: [47, 47, 43], text: 'Mayda tukli mato', opts: [fab('pufA.fab')], free: 1, az: -15 },
  { id: 'pufB', zone: 'puf', name: 'Kvadrat pufik', price: 420000, size: [45, 45, 45], text: 'Yumshoq ustki qismi', opts: [fab('pufB.fab')], free: 1, az: 20 },
  { id: 'pufC', zone: 'puf', name: 'Yumaloq pufik, och rang', price: 450000, size: [47, 47, 43], text: 'Mayda tukli mato', opts: [fab('pufC.fab')], free: 1, az: 10 },
  { id: 'pufD', zone: 'puf', name: 'Kvadrat pufik, to‘q rang', price: 420000, size: [45, 45, 45], text: 'Yumshoq ustki qismi', opts: [fab('pufD.fab')], free: 1, az: 10 },
  ...tumbas,
  { id: 'komA', zone: 'komod', name: 'Komod 4 tortmali, 80 sm', price: 980000, size: [80, 45, 85], text: 'Tor joy uchun', opts: ldsp('komA'), az: 20 },
  { id: 'komB', zone: 'komod', name: 'Komod 6 tortmali, 120 sm', price: 1390000, size: [120, 45, 80], text: 'Ikki qator tortma', opts: ldsp('komB'), az: -20 },
  { id: 'komC', zone: 'komod', name: 'Komod 6 tortmali, 150 sm', price: 1650000, size: [150, 45, 72], text: 'Past va keng', opts: ldsp('komC'), az: -22 },
];
