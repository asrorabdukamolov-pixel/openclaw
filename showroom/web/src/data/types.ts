export type Vec2 = [number, number];
export type Option = { label: string; slot: string; palette: string };
export type Product = {
  id: string; sku: string; department: string; zone: string; name: string; price: number;
  size: [number, number, number]; text: string; material: string; stock: number; deliveryDays: number;
  options: Option[]; view: { angle: number; free: boolean }; keywords?: string;
};
/** eye: where the visitor stands [x, z]; look: target; box: limits for the orbit camera [x0, x1, z0, z1] */
export type Zone = { id: string; name: string; eye: Vec2; look: [number, number, number]; box: [number, number, number, number] };
export type StoreData = {
  name: string; start: string; checkoutZone: string; departments: { id: string; name: string }[]; zones: Zone[];
  route: { nodes: Vec2[]; links: Vec2[] }; palettes: Record<string, [string, string][]>; promos: Record<string, number>; payments: { id: string; name: string }[];
};
export type CartLine = { id: string; sel: number[]; n: number };
export type Customer = { name: string; phone: string; address: string; payment: string };
export type Order = { id: string; at: string; lines: CartLine[]; customer: Customer; promo: string; total: number };
