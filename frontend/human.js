import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

const base=new URL('../closet/model/',import.meta.url);
const path=file=>new URL(file,base).href;
const cloth=(color,map=null,opts={})=>new T.MeshStandardMaterial({color,map,roughness:.83,...opts});
let resources;

// The same meshes are shared by the editor and the saved outfit dialog.
export function loadHuman(){
  if(!resources)resources=prepare().catch(error=>{
    resources=null;
    throw error;
  });
  return resources;
}
async function prepare(){
  const loader=new T.TextureLoader();
  const maps={};
  const names=['skin','eyes','hair','brows','lashes','casual','folds','cotton','drape'];
  const [model]=await Promise.all([
    new GLTFLoader().loadAsync(path('studio.glb')),
    ...names.map(async name=>{
      const map=await loader.loadAsync(path(name+'.webp'));
      if(name!=='cotton')map.colorSpace=T.SRGBColorSpace;
      map.anisotropy=4;
      map.userData.studioAsset=true;
      maps[name]=map;
    })
  ]);
  const shapes={};
  model.scene.traverse(m=>{
    if(!m.isMesh)return;
    shapes[m.name]=m.geometry;
    m.geometry.userData.studioAsset=true;
    m.geometry.userData.edges=m.userData.edges;
    m.material.dispose();
  });
  for(const key of ['head','shoulders','hands','arms','calves','hair','eyes','brows','lashes','tee','hood','jersey','short','jeans','jogger']){
    if(!shapes[key])throw Error('Missing avatar mesh: '+key);
  }
  // Bake soft occlusion into the shared vertices. Keep the cap shadow separate.
  const {smoothstep}=T.MathUtils;
  shapes.capped=shapes.head.clone();
  for(const name of ['head','capped','arms','calves','jogger','jeans','short']){
    const geo=shapes[name],pos=geo.attributes.position;
    const colors=new T.BufferAttribute(new Float32Array(pos.count*3),3);
    for(let i=0;i<pos.count;i++){
      const x=Math.abs(pos.getX(i)),y=pos.getY(i),z=pos.getZ(i);
      let level=1;
      if(name==='head'||name==='capped'){
        level=.74+.26*smoothstep(y,5.75,6.5);
        if(name==='capped')level*=1-.48*smoothstep(y,6.99,7.57)*smoothstep(z,.4,1.2);
      }else if(name==='arms'){
        level=1-.38*smoothstep(y,3.18,3.82)-.24*(1-smoothstep(x,1.8,2.32));
      }else if(name==='calves'){
        level=1-.55*smoothstep(y,-3.56,-3.04);
      }else{
        level=1-.36*smoothstep(y,-.23,.53)-.31*(1-smoothstep(x,.04,.57));
      }
      colors.setXYZ(i,level,level,level);
    }
    geo.setAttribute('color',colors);
  }
  return look=>dress(look,shapes,maps);
}

function put(root,geo,mat,x=0,y=0,z=0){
  const mesh=new T.Mesh(geo,mat);
  mesh.position.set(x,y,z);
  root.add(mesh);
  return mesh;
}
function ellipsoid(root,mat,x,y,z,w,h,d){
  const mesh=put(root,new T.SphereGeometry(1,32,18),mat,x,y,z);
  mesh.scale.set(w,h,d);
  return mesh;
}
function seam(root,mat,r,points){
  const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
  return put(root,new T.TubeGeometry(curve,points.length*5,r,7),mat);
}
function finishEdges(mesh,type){
  const rib=cloth(mesh.material.color.clone().multiplyScalar(.62));
  const piping=cloth(0xf8f6ee);
  for(const loop of mesh.geometry.userData.edges??[]){
    const y=loop[0][1],neck=y>5,sleeve=y>3&&!neck;
    if(type==='hood'&&neck)continue;
    const curve=new T.CatmullRomCurve3(loop.map(p=>new T.Vector3(...p)),true);
    const band=(r,mat,offset=0)=>put(mesh,new T.TubeGeometry(curve,loop.length*2,r,7,true),mat,0,offset);
    if(type==='jersey'&&(neck||sleeve)){
      band(.066,rib);
      band(.034,piping,neck?-.07:.07);
    }else band(neck?.073:type==='hood'?.05:.029,rib);
  }
}
function badge(root,text,mat,w,h,x,y,z){
  const canvas=document.createElement('canvas');
  canvas.width=384;canvas.height=256;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#'+mat.color.getHexString();
  ctx.font='italic 1000 222px Arial';
  ctx.textAlign='center';
  ctx.fillText(text,192,207,374);
  const map=new T.CanvasTexture(canvas);
  map.colorSpace=T.SRGBColorSpace;
  return put(root,new T.PlaneGeometry(w,h),cloth(0xffffff,map,{transparent:true,alphaTest:.24}),x,y,z);
}
function cap(root,accent,trim){
  const hat=new T.Group();
  root.add(hat);
  root=hat;
  hat.position.set(0,-.477,.037);
  hat.scale.set(1.024,1.067,1.105);
  const crown=put(root,new T.SphereGeometry(1,48,22,0,Math.PI*2,0,1.57),accent,0,7.526,.34);
  crown.scale.set(.822,1.04,1.136);
  const band=put(root,new T.CylinderGeometry(.828,.814,.157,56),accent,0,7.52,.34);
  band.scale.z=1.38;
  const peak=ellipsoid(root,accent,0,7.466,1.369,.752,.053,.74);
  peak.rotation.x=.108;
  ellipsoid(root,accent,0,8.57,.34,.066,.043,.065);
  for(let i=0;i<6;i++){
    const a=(2*i+1)*Math.PI/6;
    const arc=Array.from({length:10},(_,j)=>{
      const b=j/9*Math.PI/2;
      return [.824*Math.sin(b)*Math.sin(a),7.526+1.04*Math.cos(b),.34+1.139*Math.sin(b)*Math.cos(a)];
    });
    seam(root,trim,.007,arc);
    ellipsoid(root,trim,...arc[5],.028,.028,.028);
  }
  badge(root,'TA',cloth(0xfffcf2),.49,.32,0,7.9,1.438).rotation.x=-.39;
}
// Fit the prints and pocket seams to the cloth's local surface.
function trace(fabric,x,y,side=1){
  const ray=new T.Raycaster(new T.Vector3(x,y,side*3),new T.Vector3(0,0,-side));
  const hit=ray.intersectObject(fabric,false)[0];
  return (hit?.point.z??side)+side*.017;
}
function printOn(fabric,text,mat,w,h,x,y,side){
  const print=badge(fabric,text,mat,w,h,0,0,0);
  print.geometry.dispose();
  const geo=new T.PlaneGeometry(w,h,10,10);
  print.geometry=geo;
  const pos=geo.attributes.position;
  for(let i=0;i<pos.count;i++){
    const px=x+side*pos.getX(i),py=y+pos.getY(i);
    pos.setXYZ(i,px,py,trace(fabric,px,py,side));
  }
  geo.computeVertexNormals();
}
function crossbody(root,accent,trim,top){
  const tee=top==='tee',hood=top==='hood';
  const strap=cloth(0x212327);
  const route=[[1.27,hood?5.72:5.91,-.12],[1.29,hood?5.65:5.78,.4],
    [1.15,5.37,tee?.862:.753],[.83,4.72,tee?1.349:1.191],
    [.19,4.025,tee?1.544:1.447],[-.64,3.18,1.616],[-1.43,2.641,1.037],
    [hood?-1.721:-1.597,2.46,.15],[-1.423,2.56,-.555],[-.57,3.267,-1.029],
    [.502,4.428,hood?-1.53:-.997],[1.165,5.207,-.901],[1.27,hood?5.72:5.91,-.12]];
  seam(root,strap,.096,route);
  const bag=new T.Group();
  root.add(bag);
  bag.position.set(-.495,3.17,tee||hood?1.701:1.552);
  bag.rotation.set(0,-.234,.328);
  const box=(mat,w,h,d,r,x,y,z)=>put(bag,new RoundedBoxGeometry(w,h,d,4,r),mat,x,y,z);
  box(accent,2.24,1.064,.58,.219,0,0,0);
  box(trim,1.99,.57,.25,.123,0,-.092,.259);
  box(strap,1.762,.06,.026,.01,0,.073,.379);
  const metal=cloth(0xbfc2cc,null,{metalness:.55,roughness:.32});
  box(metal,.091,.24,.042,.021,.764,-.024,.415);
  box(strap,.492,.243,.026,.012,0,-.159,.389);
  badge(bag,'TA',cloth(0xffffff),.308,.17,0,-.159,.409);
}
function hoodie(root,shirt,fabric){
  const inset=cloth(shirt.color.clone().multiplyScalar(.65));
  const cord=cloth(0xeeeae1);
  const fleece=cloth(shirt.color);
  const hood=ellipsoid(root,fleece,0,4.842,-.994,1.145,1.014,.497);
  const pos=hood.geometry.attributes.position;
  for(let i=0;i<pos.count;i++){
    const x=pos.getX(i),y=pos.getY(i);
    pos.setX(i,x*(1+y*.24));
    pos.setZ(i,pos.getZ(i)+.084*Math.sin(11*x+2*y));
  }
  hood.geometry.computeVertexNormals();
  const fold=seam(root,fleece,.284,[[-.041,5.455,.903],[-.741,5.723,.724],[-.924,5.828,-.184],
    [-.636,5.483,-1.006],[0,5.176,-1.333],[.636,5.483,-1.006],[.924,5.828,-.184],[.741,5.723,.724],[.041,5.455,.896]]);
  fold.scale.y=1.012;
  for(const side of [-1,1]){
    const end=4.065+.114*side;
    seam(root,cord,.023,[[.334*side,5.613,1.212],[.32*side,5.04,1.249],[.333*side,4.55,1.351],[.385*side,end,1.462]]);
    put(root,new T.CylinderGeometry(.031,.03,.121,10),inset,.385*side,end,1.462);
  }
  for(const s of [-1,1]){
    const patch=[[0,2.24],[.512,2.235],[.693,2.211],[.879,1.821],[1.186,1.435],[1.169,.928],[.713,.86],[0,.858]];
    seam(root,inset,.016,patch.map(([x,y])=>[s*x,y,trace(fabric,s*x,y)]));
  }
}
function socks(root,short,jog,pants){
  const sock=cloth(0xf5f2e9);
  for(const s of [-1,1]){
    const cuff=short?-5.87:-7.02;
    const leg=put(root,new T.CylinderGeometry(short?.456:.321,.318,cuff+8,32),sock,1.363*s,(cuff-8)/2,short?.044:.107);
    leg.rotation.z=(short?.064:0)*s;
    leg.rotation.x=short?-.074:0;
    leg.scale.z=1.14;
    if(short)for(const h of [.12,.272]){
      const radius=.466-h*.065;
      put(leg,new T.CylinderGeometry(radius+.003,radius-.003,.086,32),pants,0,(cuff+8)/2-h,0);
    }
    if(jog)put(root,new T.CylinderGeometry(.39,.369,.398,32),pants,1.376*s,-7.044,.137).scale.z=1.26;
  }
}

function dress(l,geometry,maps){
  const group=new T.Group();
  // MakeHuman's unit is a decimetre. Preserve the ankle locations used by the shoe viewer.
  group.scale.setScalar(.264);
  group.position.y=8.55*.264;
  const skin=cloth(0xffffff,maps.skin,{roughness:.66});
  const layers=[l.accessory==='cap'?'capped':'head','hands'];
  if(l.top!=='hood')layers.push('arms','shoulders');
  if(l.pants==='short')layers.push('calves');
  const shaded=skin.clone();
  shaded.vertexColors=true;
  for(const key of layers)put(group,geometry[key],geometry[key].attributes.color?shaded:skin);
  put(group,geometry.eyes,cloth(0xffffff,maps.eyes,{roughness:.27,alphaTest:.47}));
  for(const key of ['brows','lashes','hair']){
    const mat=cloth(key==='hair'?0xc0b5ae:0x543833,maps[key],{alphaTest:key==='lashes'?.68:.29,side:T.DoubleSide});
    const mesh=put(group,geometry[key],mat);
    if(key==='hair'&&l.accessory==='cap'){
      mesh.position.set(0,.431,0);
      mesh.scale.set(.99,.936,1);
    }
  }
  const light=cloth(new T.Color(l.shirtColor).getHSL({}).l>.69?0x212731:0xf8f7ef);
  const hood=l.top==='hood',tee=l.top==='tee',jeans=l.pants==='jeans',short=l.pants==='short';
  const shirt=cloth(l.shirtColor,tee?maps.drape:hood?maps.folds:null,{side:T.DoubleSide});
  const pants=cloth(l.pantsColor,jeans?maps.casual:maps.drape,{side:T.DoubleSide,vertexColors:true});
  if(tee){
    shirt.normalMap=maps.cotton;
    shirt.normalScale.set(.58,.58);
  }
  if(jeans){
    pants.color.multiplyScalar(1.76);
    pants.normalMap=maps.cotton;
    pants.normalScale.set(.84,.84);
  }
  const fabric=put(group,geometry[l.top],shirt);
  const lower=put(group,geometry[l.pants],pants);
  finishEdges(fabric,l.top);
  finishEdges(lower,l.pants);
  socks(group,short,l.pants==='jogger',cloth(l.pantsColor));
  if(hood)hoodie(group,shirt,fabric);
  if(tee)printOn(fabric,'TA',light,.53,.344,.93,4.351,1);
  if(l.top==='jersey'){
    if(l.accessory!=='bag')printOn(fabric,'23',light,1.57,1.71,0,3.751,1);
    printOn(fabric,'23',light,1.63,1.7,0,3.637,-1);
  }
  const accent=cloth(l.accent);
  const trim=cloth(accent.color.clone().multiplyScalar(.655));
  if(l.accessory==='cap')cap(group,accent,trim);
  if(l.accessory==='bag')crossbody(group,accent,trim,l.top);
  return group;
}
