"""Turns build.py output into web assets. Usage: pack.py BUILD_DIR WEB_ASSETS_DIR GLTF_TRANSFORM_BIN"""
import sys, json, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image
src, dst, cli = sys.argv[1:4]
os.makedirs(dst, exist_ok=True)
def polish(f):
    """Evens out leftover bake grain; real shadow edges are far stronger than the grain, so they stay."""
    v = np.asarray(Image.open(f).convert('RGB')).astype('f4')
    for _ in range(3): v = cv2.bilateralFilter(v, 13, 16, 4)
    v += np.random.default_rng(1).uniform(0, 1, v.shape[:2] + (1,)) - .5
    Image.fromarray(np.clip(v + .5, 0, 255).astype('uint8')).save(f'{dst}/{os.path.basename(f)}', quality=90, method=6)
with ThreadPoolExecutor(4) as p: list(p.map(polish, glob.glob(src + '/lm_*.webp')))
# three.js puts -Z at a quarter of the panorama, Blender at its centre
e = np.asarray(Image.open(src + '/env.webp')); Image.fromarray(np.roll(e, -e.shape[1] // 4, 1)).save(dst + '/env.webp', quality=88, method=6)
m = json.load(open(src + '/scene.json'))
Q = ['--quantize-position', '14', '--quantize-normal', '8', '--quantize-texcoord', '14']
def run(*a): subprocess.run([cli, *a], check=True, stdout=subprocess.DEVNULL)
def chunk(c):
    raw = f'{src}/chunk_{c}.glb'; run('quantize', raw, f'{dst}/{c}.glb', *Q)
    if c == 'shell': return
    a, b = f'{src}/{c}.w.glb', f'{src}/{c}.s.glb'          # light version for distance and weak devices
    run('weld', raw, a); run('simplify', a, b, '--ratio', '0.22', '--error', '0.004'); run('quantize', b, f'{dst}/{c}.low.glb', *Q)
with ThreadPoolExecutor(4) as p: list(p.map(chunk, m['chunks']))
m['size'] = {os.path.basename(f): os.path.getsize(f) for f in glob.glob(dst + '/*') if not f.endswith('.json')}
json.dump(m, open(dst + '/scene.json', 'w'), separators=(',', ':')); print(round(sum(m['size'].values()) / 1e6, 1), 'MB in all')
