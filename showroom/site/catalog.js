// Do'kon ma'lumotlari: nom, narx (so'm), o'lcham (sm: eni x chuqurligi x balandligi) va ranglar shu yerda o'zgaradi.
export const SHOP = { name: 'Maskan' };

export const PALETTES = {
  fab: [['Qum', 'b9ab98'], ['Sut', 'e6dccb'], ['Terrakota', 'a4552f'], ['Zaytun', '5d6b57'], ['Dengiz', '3f5670'], ['Bordo', '7c2f3b'], ['Kulrang', '8a8a8a'], ['Antratsit', '3b3c40']],
  wood: [['Oq eman', 'd6bd97'], ['Eman', 'b98d5f'], ['Yong‘oq', '6b4a33'], ['Venge', '38291f']],
  metal: [['Qora', '20201f'], ['Xantal', 'd9a441'], ['Oq', 'efece6'], ['Yashil', '4c6a5a'], ['Bordo', '7c2f3b']],
  rug: [['Qum', 'cfc4b2'], ['Kulrang', 'a7a8a8'], ['Terrakota', 'b57a5c'], ['Ko‘k', '6d8299']],
};

export const ZONES = [
  { id: 'living', name: 'Yashash xonasi', eye: [-1.5, 4.9], look: [-5.5, .75, 1.7] },
  { id: 'dining', name: 'Oshxona', eye: [1.7, 5.1], look: [5.4, .85, 2.1] },
  { id: 'bedroom', name: 'Yotoqxona', eye: [-1.7, -.9], look: [-5.4, .7, -4.2] },
  { id: 'office', name: 'Ish xonasi', eye: [1.7, -.9], look: [5.5, .85, -4.1] },
  { id: 'desk', name: 'Kassa', eye: [0, -1.2], look: [0, 1.25, -6] },
];

const fab = m => ({ label: 'Mato', mat: m, pal: 'fab' }), wood = m => ({ label: 'Yog‘och', mat: m, pal: 'wood' });
// free: atrofidan to'liq aylanib ko'rish mumkin; az: boshlang'ich burchak (old tomonga nisbatan, gradus)
export const PRODUCTS = [
  { id: 'sofa', zone: 'living', name: 'Divan «Navo»', price: 8900000, size: [232, 98, 88], text: 'Uch kishilik, yumshoq yostiqli', opts: [fab('sofa.fab'), wood('sofa.wood')], az: -28 },
  { id: 'arm', zone: 'living', name: 'Kreslo «Oy»', price: 3650000, size: [84, 78, 80], text: 'Yumaloq suyanchiqli, buklé mato', opts: [fab('arm.fab'), wood('arm.wood')], free: 1, az: -25 },
  { id: 'coffee', zone: 'living', name: 'Jurnal stoli «Juft»', price: 2150000, size: [132, 100, 49], text: 'Yog‘och va marmar, ikki stoldan iborat', opts: [wood('coffee.wood')], free: 1, az: 30 },
  { id: 'tv', zone: 'living', name: 'TV tumba «Chiziq»', price: 3200000, size: [184, 42, 53], text: 'Reykali old panel, yashirin kabel joyi', opts: [wood('tv.wood')], az: 24 },
  { id: 'lamp', zone: 'living', name: 'Torsher «Yoy»', price: 1290000, size: [81, 33, 179], text: 'Marmar asosli, egilgan latun', opts: [{ label: 'Qalpoq', mat: 'lamp.shade', pal: 'metal' }], az: 20 },
  { id: 'rug', zone: 'living', name: 'Gilam «Sahro»', price: 1850000, size: [300, 230, 2], text: 'Jun aralash, qisqa tukli', opts: [{ label: 'Rang', mat: 'rug.fab', pal: 'rug' }], free: 1, az: 25 },
  { id: 'table', zone: 'dining', name: 'Oshxona stoli «Davra»', price: 5400000, size: [210, 96, 75], text: 'Olti kishilik, yumaloq burchakli', opts: [wood('table.wood')], free: 1, az: -35 },
  { id: 'chair', zone: 'dining', name: 'Stul «Gul»', price: 890000, size: [52, 52, 79], text: 'Bel qismini ushlab turadigan suyanchiq', opts: [fab('chair.fab'), wood('chair.wood')], free: 1, az: 145 },
  { id: 'side', zone: 'dining', name: 'Komod «Sokin»', price: 4100000, size: [170, 45, 78], text: 'To‘rt eshikli, idish-tovoq uchun', opts: [wood('side.wood')], az: -24 },
  { id: 'pend', zone: 'dining', name: 'Osma chiroq «Uchlik»', price: 1680000, size: [161, 37, 20], text: 'Uchta qalpoqli, stol ustiga', opts: [{ label: 'Qalpoq', mat: 'pend.shade', pal: 'metal' }], free: 1, az: -30 },
  { id: 'bed', zone: 'bedroom', name: 'Karavot «Tong»', price: 9800000, size: [182, 220, 115], text: '160×200 matras uchun, yumshoq bosh qismi', opts: [fab('bed.fab')], az: 35 },
  { id: 'night', zone: 'bedroom', name: 'Tumbochka «Tong»', price: 980000, size: [50, 42, 54], text: 'Ikki tortmali', opts: [wood('night.wood')], az: 20 },
  { id: 'ward', zone: 'bedroom', name: 'Shkaf «Keng»', price: 11500000, size: [200, 62, 230], text: 'To‘rt eshikli, o‘rtasi reykali', opts: [wood('ward.wood')], az: 28 },
  { id: 'bench', zone: 'bedroom', name: 'Banketka «Bulut»', price: 1450000, size: [130, 45, 48], text: 'Karavot oldi uchun yumshoq o‘rindiq', opts: [fab('bench.fab'), wood('bench.wood')], free: 1, az: 30 },
  { id: 'desk', zone: 'office', name: 'Ish stoli «Reja»', price: 3900000, size: [160, 75, 75], text: 'Uch tortmali, metall oyoqli', opts: [wood('desk.wood')], free: 1, az: -32 },
  { id: 'ochair', zone: 'office', name: 'Ofis kreslosi «Reja»', price: 2350000, size: [68, 66, 104], text: 'Aylanadigan, balandligi sozlanadi', opts: [fab('ochair.fab')], free: 1, az: -50 },
  { id: 'shelf', zone: 'office', name: 'Kitob javoni «Qator»', price: 5200000, size: [220, 34, 210], text: 'Ochiq va yopiq bo‘limli', opts: [wood('shelf.wood')], az: -22 },
];
