import * as T from 'three';
import { release, load } from './assets.js';
import { createRenderer } from './renderer.js';
export { createStudio } from './tryon.js';

export async function mount(stage,data,signal) {
  const [object,original]=await load(data,signal);
  if (signal.aborted) { release(object); return; }
  const scene=new T.Scene();
  const pivot=new T.Group();
  const bounds=new T.Box3().setFromObject(object);
  object.position.sub(bounds.getCenter(new T.Vector3()));
  pivot.scale.setScalar(1/bounds.getSize(new T.Vector3()).length());
  pivot.add(object);
  scene.add(pivot,new T.HemisphereLight(0xffffff,0xd6dfef,1.95));
  const key=new T.DirectionalLight(0xfffaf4,1.85);
  key.position.set(-2,4,3);
  const rim=new T.DirectionalLight(0xe6edff,1.65);
  rim.position.set(1,3,-3);
  scene.add(key,rim);
  const camera=new T.PerspectiveCamera(32,1,.01,50);
  const renderer=createRenderer();
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  stage.replaceChildren(renderer.domElement);

  let yaw,pitch,zoom,frame;
  function draw(){
    frame=0;
    pivot.rotation.set(pitch,yaw,0,'XYZ');
    camera.position.z=Math.max(1.42,1.83/camera.aspect);
    camera.zoom=zoom;
    camera.updateProjectionMatrix();
    renderer.render(scene,camera);
  }
  function change(x=0,y=0,scale=1) {
    yaw+=x;
    pitch=T.MathUtils.clamp(pitch+y,-Math.PI/2,Math.PI/2);
    zoom=T.MathUtils.clamp(zoom*scale,.65,2.75);
    if (!frame) frame=requestAnimationFrame(draw);
  }
  const commands={
    reset:()=>{yaw=.32;pitch=.22;zoom=1;change()},
    left:()=>change(-.4), right:()=>change(.4), up:()=>change(0,.25), down:()=>change(0,-.25),
    in:()=>change(0,0,1.2), out:()=>change(0,0,1/1.2)
  };
  const keys={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',
    '+':'in','=':'in','-':'out',Home:'reset'};
  const on=(type,listener)=>stage.addEventListener(type,listener,{signal});
  stage.parentElement.querySelectorAll('[data-view]').forEach(b=>{
    b.addEventListener('click',commands[b.dataset.view],{signal});
  });
  on('keydown',e=>{
    if (keys[e.key]) {e.preventDefault();commands[keys[e.key]]()}
  });
  on('wheel',e=>{e.preventDefault();change(0,0,Math.exp(-e.deltaY*.001))});
  const pointers=new Map();
  function distance() {
    const [a,b]=pointers.values();
    return Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY));
  }
  on('pointerdown',e=>{
    stage.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,e);
  });
  on('lostpointercapture',e=>pointers.delete(e.pointerId));
  on('pointermove',e=>{
    const last=pointers.get(e.pointerId);
    if (!last) return;
    const before=pointers.size===2 && distance();
    pointers.set(e.pointerId,e);
    if (before) change(0,0,distance()/before);
    else change((e.clientX-last.clientX)*.012,(e.clientY-last.clientY)*.012);
  });
  const observer=new ResizeObserver(()=>{
    const {clientWidth:w,clientHeight:h}=stage;
    if (!w || !h) return;
    renderer.setSize(w,h);
    camera.aspect=w/h;
    change();
  });
  commands.reset();
  observer.observe(stage);
  signal.addEventListener('abort',()=>{
    observer.disconnect();
    cancelAnimationFrame(frame);
    release(scene);
    renderer.dispose();
    renderer.forceContextLoss?.();
  },{once:true});
  return original;
}
