"""Turns build.py output into web assets. Usage: pack.py BUILD_DIR SITE_ASSETS_DIR GLTF_TRANSFORM_BIN"""
import sys, json, os, shutil, glob, subprocess
import numpy as np
from PIL import Image
src, dst, cli = sys.argv[1:4]
for f in glob.glob(src + '/lm_*.webp'): shutil.copy(f, dst)
# three.js puts -Z at a quarter of the panorama, Blender at its centre
e = np.asarray(Image.open(src + '/env.webp')); Image.fromarray(np.roll(e, -e.shape[1] // 4, 1)).save(dst + '/env.webp', quality=88, method=6)
subprocess.run([cli, 'quantize', src + '/scene_raw.glb', dst + '/scene.glb', '--quantize-position', '16', '--quantize-normal', '8', '--quantize-texcoord', '16'], check=True)
m = json.load(open(src + '/scene.json')); m['bytes'] = sum(os.path.getsize(f) for f in glob.glob(dst + '/*') if not f.endswith('.json')); json.dump(m, open(dst + '/scene.json', 'w'), separators=(',', ':'))
print(m['bytes'] / 1e6, 'MB')
