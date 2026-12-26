import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { makeShoe } from './shoe.js';
export function release(root) {
  const resources=new Set();
  root.traverse(node=>{
    if (!node.isMesh) return;
    resources.add(node.geometry);
    for (const material of [node.material].flat()) {
      resources.add(material);
      for (const value of Object.values(material)) if (value?.isTexture) resources.add(value);
    }
  });
  resources.forEach(r=>{if(!r.userData?.studioAsset)r.dispose()});
}

export async function load({model,image,profile,color},signal) {
  if (model) {
    try {
      const response=await fetch(model,{signal});
      if (!response.ok) throw new Error();
      const gltf=await new GLTFLoader().parseAsync(await response.arrayBuffer(),'');
      if (new T.Box3().setFromObject(gltf.scene).isEmpty()) throw new Error();
      return [gltf.scene,true];
    } catch {
      signal.throwIfAborted();
    }
  }
  return [await makeShoe(profile,image,color),false];
}
