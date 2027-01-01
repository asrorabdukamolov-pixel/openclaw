import { ShaderChunk } from 'three';

/** Baked lightmaps carry all diffuse light; the panorama adds reflections only, dimmed where the bake is dark. */
ShaderChunk.lights_fragment_maps = ShaderChunk.lights_fragment_maps
  .replace('irradiance += lightMapIrradiance;', `
    #ifdef USE_NORMALMAP_TANGENTSPACE
      vec3 keyDir = normalize((viewMatrix * vec4(.35, .8, .5, 0.)).xyz);
      lightMapIrradiance *= max(.25, 1. + .9 * (dot(normal, keyDir) - dot(nonPerturbedNormal, keyDir)));
    #endif
    irradiance += lightMapIrradiance;
    float specOcc = clamp(dot(lightMapIrradiance, vec3(.333)) * .55, .12, 1.);`)
  .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', `
    #ifndef USE_LIGHTMAP
      iblIrradiance += getIBLIrradiance( geometryNormal );
      float specOcc = 1.;
    #endif`)
  .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', 'radiance += specOcc * getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );');
