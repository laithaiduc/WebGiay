import * as T from 'three';
import { mannequin } from './avatar.js';
import { loadHuman } from './human.js';
import { load, release } from './assets.js';
import { createRenderer } from './renderer.js';

const {PI,sin,cos}=Math;

function pedestal(scene,pivot){
  function disc(top,bottom,y,h,color){
    const mesh=new T.Mesh(new T.CylinderGeometry(top,bottom,h,100),new T.MeshStandardMaterial({color}));
    mesh.position.y=y;
    scene.add(mesh);
  }
  disc(1.55,1.59,-.097,.076,0xabb9d4);
  disc(1.53,1.565,-.043,.084,0xf8faff);
  const ring=new T.Mesh(new T.RingGeometry(1.404,1.42,112),new T.MeshBasicMaterial({color:0xacbce2}));
  ring.rotation.x=-PI/2;
  scene.add(ring);

  // Layer broad ambient occlusion and two narrower shoe contact shadows.
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=128;
  const ctx=canvas.getContext('2d'),gradient=ctx.createRadialGradient(64,64,0,64,64,64);
  gradient.addColorStop(0,'#162550b5');
  gradient.addColorStop(.55,'#16255066');
  gradient.addColorStop(1,'#16255000');
  ctx.fillStyle=gradient;
  ctx.fillRect(0,0,128,128);
  const map=new T.CanvasTexture(canvas);
  function shadow(x,z,w,h,intensity,y){
    const spot=new T.Mesh(new T.PlaneGeometry(w,h),
      new T.MeshBasicMaterial({map,transparent:true,opacity:intensity,depthWrite:false}));
    spot.rotation.x=-PI/2;
    spot.position.set(x,y,z);
    pivot.add(spot);
  }
  shadow(0,0,2.85,1.94,.38,.002);
  for(const s of [-1,1]){
    shadow(.41*s,.21,.71,1.29,.87,.005);
    shadow(.36*s,.01,.36,.52,.96,.007);
    shadow(.43*s,.42,.40,.54,.92,.007);
  }
}

// The shop's shoe profiles face -X. Fit a left/right pair to the avatar's
// ankle anchors. For uploaded GLB files assume Y up and the long axis X or Z.
function fitShoes(model){
  const dims=new T.Box3().setFromObject(model).getSize(new T.Vector3());
  const aligned=new T.Group();
  aligned.add(model);
  if(dims.z>dims.x)aligned.rotation.y=-PI/2;
  const frame=new T.Group();
  frame.add(aligned);
  const box=new T.Box3().setFromObject(frame);
  const size=box.getSize(new T.Vector3()),center=box.getCenter(new T.Vector3());
  aligned.position.set(-center.x,-box.min.y,-center.z);
  frame.scale.set(.774/size.x,T.MathUtils.clamp(.74*size.y/size.x,.296,.443)/size.y,.331/size.z);
  const pair=new T.Group();
  for(const side of [-1,1]){
    const foot=new T.Group(),shoe=side===1?frame:frame.clone();
    shoe.position.x=-.191;
    shoe.scale.z*=side;
    foot.add(shoe);
    foot.rotation.y=PI/2+side*.19;
    foot.position.set(side*.36,.006,.028);
    pair.add(foot);
  }
  return pair;
}

export async function createStudio(stage,signal,report){
  const screen=stage.querySelector('.try-screen');
  let makeBody;
  try{
    makeBody=await loadHuman();
    stage.dataset.avatar='human';
  }catch(error){
    console.warn('Studio model not available',error);
    stage.dataset.avatar='simple';
    makeBody=mannequin;
  }
  if(signal.aborted)return;
  let renderer=createRenderer();
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.8));
  const scene=new T.Scene(),pivot=new T.Group();
  const camera=new T.PerspectiveCamera(30,1,.01,60);
  scene.add(pivot,new T.HemisphereLight(0xfff9f6,0xc0c8da,1.15));
  for(const [color,intensity,x,y,z] of [[0xfff5ea,2.62,3,5,5],[0xe2edff,1.03,-4,2,3],[0xfff8ea,3.14,-2,3,-4]]){
    const light=new T.DirectionalLight(color,intensity);
    light.position.set(x,y,z);
    scene.add(light);
  }
  pedestal(scene,pivot);
  screen.replaceChildren(renderer.domElement);
  const auto=stage.querySelector('[data-turn="play"]');
  const angle=stage.querySelector('.try-angle');
  let body,shoes,pending,loadedKey,styleKey,request,frame=0;
  let yaw=.27,pitch=.062,zoom=1,focus=2.27,spin=false,last=0;

  function schedule(){
    if(!frame&&!signal.aborted)frame=requestAnimationFrame(render);
  }
  function draw(){
    pivot.rotation.y=yaw;
    const degrees=((Math.round(yaw*180/PI)%360)+360)%360;
    angle.textContent=degrees+'°';
    const distance=Math.max(9.94,6.3/camera.aspect)/zoom;
    camera.position.set(0,focus+distance*sin(pitch),distance*cos(pitch));
    camera.lookAt(0,focus,0);
    camera.updateProjectionMatrix();
    renderer.render(scene,camera);
  }
  function render(time){
    frame=0;
    if(pending){
      if(body){pivot.remove(body);release(body)}
      body=makeBody(pending);
      pending=null;
      pivot.add(body);
    }
    if(spin){
      yaw+=Math.min(50,time-last)*.00069;
      last=time;
      schedule();
    }
    draw();
  }
  function snapshot(){
    if(!shoes||!body)return;
    const canvas=document.createElement('canvas');
    canvas.width=1080;
    canvas.height=1350;
    const ctx=canvas.getContext('2d');
    const fill=ctx.createRadialGradient(540,510,30,540,510,1100);
    fill.addColorStop(0,'#fff');
    fill.addColorStop(1,'#cedbf2');
    ctx.fillStyle=fill;
    ctx.fillRect(0,0,1080,1350);
    const size=renderer.getSize(new T.Vector2()),ratio=renderer.getPixelRatio();
    try{
      renderer.setDrawingBufferSize(1080,1350,1);
      camera.aspect=.8;
      draw();
      ctx.drawImage(renderer.domElement,0,0);
    }finally{
      renderer.setDrawingBufferSize(size.x,size.y,ratio);
      camera.aspect=size.x/size.y;
      draw();
    }
    canvas.toBlob(blob=>{
      if(!blob||signal.aborted)return;
      const link=document.createElement('a');
      link.href=URL.createObjectURL(blob);
      link.download='Outfit-3D.png';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    });
  }
  function rotate(playing){
    spin=playing;
    last=performance.now();
    auto.setAttribute('aria-pressed',String(spin));
    auto.textContent=spin?'Dừng xoay':'Tự xoay';
    schedule();
  }
  function change(dx,dy=0,factor=1){
    rotate(false);
    yaw+=dx;
    if(zoom>1.2)focus=T.MathUtils.clamp(focus+dy,.43,4.025);
    else pitch=T.MathUtils.clamp(pitch+dy,.015,.62);
    zoom=T.MathUtils.clamp(zoom*factor,.8,3.65);
    if(zoom<=1.2)focus=2.27;
  }
  const actions={
    left:()=>change(-PI/4),right:()=>change(PI/4),
    reset:()=>{yaw=0;pitch=.062;focus=2.27;zoom=1;rotate(false)},
    portrait:()=>{focus=3.771;pitch=.052;zoom=2.85;rotate(false)},
    feet:()=>{focus=.56;pitch=.27;zoom=2.55;rotate(false)},
    in:()=>change(0,0,1.18),out:()=>change(0,0,1/1.18),
    play:()=>rotate(!spin),snapshot
  };
  const on=(el,event,fn)=>el.addEventListener(event,fn,{signal});
  for(const button of stage.querySelectorAll('[data-turn]')){
    on(button,'click',actions[button.dataset.turn]);
  }
  on(screen,'keydown',e=>{
    const cmd={ArrowLeft:'left',ArrowRight:'right',Home:'reset','+':'in','=':'in','-':'out',' ':'play'}[e.key];
    if(e.key==='ArrowUp'||e.key==='ArrowDown'){
      e.preventDefault();change(0,e.key==='ArrowUp'?.15:-.15);
    }
    if(cmd){e.preventDefault();actions[cmd]()}
  });
  const pointers=new Map();
  function distance(){
    const [a,b]=pointers.values();
    return Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY));
  }
  on(screen,'pointerdown',e=>{
    screen.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,e);
    rotate(false);
  });
  on(screen,'lostpointercapture',e=>pointers.delete(e.pointerId));
  on(screen,'pointermove',e=>{
    const previous=pointers.get(e.pointerId);
    if(!previous)return;
    const pinch=pointers.size===2?distance():0;
    pointers.set(e.pointerId,e);
    if(pinch)change(0,0,distance()/pinch);
    else change((e.clientX-previous.clientX)*.015,(e.clientY-previous.clientY)*.006);
  });
  on(screen,'wheel',e=>{
    if(!screen.matches(':focus')&&!e.ctrlKey)return;
    e.preventDefault();
    change(0,0,Math.exp(-e.deltaY*.0014));
  });
  on(document,'visibilitychange',()=>{if(document.hidden)rotate(false)});
  function resize(){
    const {clientWidth:w,clientHeight:h}=screen;
    if(!w||!h)return;
    renderer.setSize(w,h,false);
    camera.aspect=w/h;
    schedule();
  }
  on(renderer.domElement,'webglcontextlost',()=>{
    if(signal.aborted)return;
    try{
      renderer.dispose();
      renderer=createRenderer(true);
      renderer.setPixelRatio(devicePixelRatio);
      screen.replaceChildren(renderer.domElement);
      resize();
    }catch{report('fallback')}
  });
  const observer=new ResizeObserver(resize);
  observer.observe(screen);
  signal.addEventListener('abort',()=>{
    request?.abort();
    observer.disconnect();
    cancelAnimationFrame(frame);
    release(scene);
    renderer.dispose();
    renderer.forceContextLoss?.();
  },{once:true});

  return async (look,item)=>{
    const signature=[look.top,look.pants,look.accessory,look.shirtColor,look.pantsColor,look.accent].join(':');
    if(signature!==styleKey){
      styleKey=signature;
      pending=look;
      schedule();
    }
    const key=JSON.stringify([item.image,item.model,item.profile,item.color]);
    if(key===loadedKey)return;
    loadedKey=key;
    request?.abort();
    request=new AbortController();
    const token=request.signal;
    report('loading');
    try{
      const [model,original]=await load(item,token);
      if(token.aborted){release(model);return}
      if(shoes){pivot.remove(shoes);release(shoes)}
      shoes=fitShoes(model);
      pivot.add(shoes);
      schedule();
      report(original?'model':'estimate');
    }catch{
      if(!token.aborted)report('fallback');
    }
  };
}
