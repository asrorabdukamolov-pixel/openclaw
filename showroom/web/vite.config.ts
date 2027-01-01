import tailwind from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({ base: './', plugins: [react(), tailwind()], build: { chunkSizeWarningLimit: 1200, rollupOptions: { output: { manualChunks: { three: ['three'], react: ['react', 'react-dom', '@react-three/fiber', 'zustand'] } } } } });
