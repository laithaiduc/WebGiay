import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const {sin,cos,PI}=Math;
const sides=[-1,1];
const cloth=color=>new T.MeshStandardMaterial({color,roughness:.89});
const ink=material=>material.color.getHSL({}).l > .63 ? 0x162033 : 0xfcfcf7;
const shade=(material,k)=>cloth(material.color.clone().multiplyScalar(k));

function put(parent,geometry,material,x=0,y=0,z=0){
  const mesh=new T.Mesh(geometry,material);
  mesh.position.set(x,y,z);
  parent.add(mesh);
  return mesh;
}
function ball(parent,mat,x,y,z,w,h,d){
  const mesh=put(parent,new T.SphereGeometry(1,32,22),mat,x,y,z);
  mesh.scale.set(w,h,d);
  return mesh;
}
function box(parent,mat,x,y,z,w,h,d,r){
  return put(parent,new RoundedBoxGeometry(w,h,d,3,r),mat,x,y,z);
}
function line(parent,mat,r,points){
  const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
  return put(parent,new T.TubeGeometry(curve,Math.max(12,points.length*4),r,8),mat);
}

// Cross sections from hem to shoulder, or ankle to hip. Small irregular pleats
// keep the silhouettes soft when the camera looks across the fabric.
function tailor(parent,mat,rows,fold=0){
  const vertices=[],indices=[],n=48;
  rows.forEach(([y,w,d,x=0,z=0],j)=>{
    for(let i=0;i<n;i++){
      const a=2*PI*i/n;
      const f=1+fold*(sin(8*a+y*1.9)+.45*cos(13*a-y*4));
      vertices.push(x+w*sin(a)*f,y,z+d*cos(a)*f);
      if(j){
        const k=j*n+i,l=j*n+(i+1)%n;
        indices.push(k-n,l-n,k,k,l-n,l);
      }
    }
  });
  // Duplicate the end rims so cap normals do not distort the side fabric.
  const bottom=vertices.length/3,top=bottom+n;
  vertices.push(...vertices.slice(0,3*n),...vertices.slice(-3*n));
  for(let i=1;i<n-1;i++)indices.push(bottom,bottom+i+1,bottom+i,top,top+i,top+i+1);
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return put(parent,geo,mat);
}
function label(parent,text,color,x,y,z,w,h,back=false){
  const canvas=document.createElement('canvas');
  canvas.width=256;canvas.height=192;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#'+color.color.getHexString();
  ctx.textAlign='center';
  ctx.font='italic 1000 166px Arial';
  ctx.fillText(text,128,154,244);
  const map=new T.CanvasTexture(canvas);
  map.colorSpace=T.SRGBColorSpace;
  const mat=new T.MeshBasicMaterial({map,transparent:true,depthWrite:false});
  const print=put(parent,new T.PlaneGeometry(w,h),mat,x,y,z);
  if(back)print.rotation.y=PI;
  return print;
}
function face(root,skin,hair,white,cap){
  const eye=cloth(0x21191a),lips=cloth(0x733d32);
  tailor(root,skin,[
    [3.34,.085,.09,0,.09],[3.37,.23,.235,0,.075],[3.43,.33,.315,0,.052],
    [3.51,.403,.372,0,.03],[3.64,.468,.411,0,.019],[3.84,.486,.434],
    [4.01,.485,.43],[4.17,.437,.405],[4.31,.31,.306],[4.38,.14,.15]
  ]);
  ball(root,skin,0,3.3,0,.19,.28,.18);
  ball(root,skin,0,3.677,.423,.055,.043,.046);
  line(root,lips,.009,[[-.097,3.568,.405],[0,3.551,.418],[.097,3.568,.405]]);
  for(const side of sides){
    ball(root,skin,side*.467,3.715,-.018,.096,.133,.081);
    ball(root,shade(skin,.68),side*.504,3.716,.046,.043,.072,.013);
    ball(root,white,side*.506,3.635,.044,.024,.024,.022);
    const x=side*.191;
    ball(root,eye,x,3.785,.397,.058,.083,.037).rotation.y=side*.36;
    ball(root,white,x-.011,3.814,.43,.015,.016,.012);
    line(root,hair,.022,[[side*.107,3.918,.429],[side*.192,3.947,.408],[side*.285,3.937,.362]]);
    ball(root,hair,side*.44,3.958,.02,.057,.16,.171);
  }
  ball(root,hair,0,3.991,-.12,.501,.462,.391);
  for(let i=-4;i<=4;i++){
    const a=i*.319;
    const lock=ball(root,hair,.411*sin(a),4.11+.04*cos(i*2),.352*cos(a),.118,cap?.102:.194,.118);
    lock.rotation.z=-.29+.24*sin(i*2);
  }
  if(!cap){
    for(let i=-2;i<=2;i++){
      ball(root,hair,i*.154,4.315-.035*i*i,.089,.175,.139,.28).rotation.z=-.5;
    }
  }
}
function arms(root,skin,shirt,trim,hood,jersey,side){
  const arm=new T.Group();
  root.add(arm);
  arm.scale.x=side;
  if(!hood)tailor(arm,skin,[
    [1.96,.088,.082,.766,.117],[2.075,.098,.1,.76,.1],[2.33,.13,.122,.728,.018],
    [2.46,.12,.119,.705,-.006],[2.74,.148,.152,.652],[2.93,.163,.162,.575],
    [3.017,.13,.144,.542],[3.085,.067,.079,.504]
  ]);
  ball(arm,skin,.766,1.889,.126,.093,.154,.113);
  for(let i=0;i<4;i++){
    ball(arm,skin,.764,1.8+.023*Math.abs(i-1),.05+i*.05,.064,.106,.035).rotation.z=-.16;
  }
  ball(arm,skin,.715,1.91,.218,.049,.096,.049).rotation.z=-.34;
  if(jersey)return;
  const start=hood?[
    [1.972,.111,.113,.764,.116],[2.06,.123,.122,.766,.093],
    [2.086,.159,.157,.765,.08],[2.148,.177,.173,.763,.055],
    [2.41,.17,.167,.708,-.01],[2.48,.183,.181,.711,-.006],[2.53,.168,.17,.693,0]
  ]:[[2.54,.195,.204,.709],[2.58,.2,.206,.702]];
  tailor(arm,shirt,[...start,
    [2.79,.202,.219,.638],[2.925,.218,.227,.563],[3.025,.203,.211,.525],
    [3.103,.156,.165,.497],[3.153,.067,.084,.446]
  ],.017);
  tailor(arm,trim,hood?[[1.957,.116,.116,.765,.118],[2.061,.131,.132,.767,.09]]:
    [[2.537,.2,.212,.709],[2.565,.205,.214,.704]]);
}
function top(root,l,skin,shirt,white){
  const hood=l.top==='hood',jersey=l.top==='jersey';
  const trim=shade(shirt,.68),print=cloth(ink(shirt));
  const width=jersey?.51:hood?.625:.585;
  const hem=jersey?.583:width;
  const base=jersey?1.91:2;
  tailor(root,shirt,[
    [base,hem*.97,.347],[base+.063,hem,.35],[2.15,hem*1.024,.346],
    [2.27,width*.975,.326],[2.32,width,.319],[2.46,width*.95,.32],[2.84,width,.352],
    [3.02,width*1.01,.322],[3.114,width*.944,.28],[3.18,.367,.22],[3.216,.206,.178]
  ],.012);
  tailor(root,trim,[[base-.014,hem*.982,.354],[base+(hood?.105:.027),hem*1.015,.357]],.009);
  for(const side of sides)arms(root,skin,shirt,trim,hood,jersey,side);
  tailor(root,trim,[[3.163,.299,.267],[3.214,.254,.215],[3.237,.211,.196]]);
  if(hood){
    ball(root,shirt,0,2.99,-.29,.449,.346,.186);
    for(const side of sides){
      ball(root,shirt,side*.265,3.149,-.093,.203,.139,.297).rotation.z=side*.14;
      line(root,white,.013,[[side*.126,3.202,.189],[side*.103,3.09,.316],[side*.113,2.95,.356],[side*.135,2.787+.05*side,.361]]);
      ball(root,trim,side*.135,2.779+.05*side,.361,.019,.037,.019);
    }
    tailor(root,shade(shirt,.87),[[2.168,.404,.068,0,.299],[2.242,.396,.074,0,.298],
      [2.43,.267,.072,0,.289],[2.51,.221,.057,0,.287]]);
  }
  if(jersey){
    for(const side of sides){
      line(root,print,.022,[[.36*side,3.183,-.077],[.388*side,3.165,.12],[.411*side,3.055,.193],[.46*side,2.916,.161],[.506*side,2.755,0]]);
      line(root,print,.02,[[.504*side,2.755,0],[.46*side,2.916,-.16],[.411*side,3.055,-.194],[.36*side,3.183,-.077]]);
    }
    tailor(root,print,[[1.97,.602,.368],[2.005,.602,.368]]);
    label(root,'23',print,0,2.65,.362,.42,.432);
    label(root,'23',print,0,2.66,-.363,.522,.528,true);
    label(root,'TA',print,0,3.023,-.334,.205,.131,true);
  }else{
    label(root,'TA',print,.263,2.874,.324,.153,.106).rotation.y=.29;
    if(!hood)label(root,'TA',print,0,2.871,-.36,.504,.304,true);
  }
}
function lower(root,l,skin,pants,white){
  const short=l.pants==='short',jog=l.pants==='jogger';
  const seam=shade(pants,.59);
  tailor(root,pants,[[1.73,.245,.1],[1.84,.463,.221],[1.96,.491,.259],[2.086,.491,.27]]);
  for(const side of sides){
    const leg=new T.Group();
    root.add(leg);
    leg.scale.x=side;
    const cuff=short?1.17:jog?.46:.39;
    if(short)tailor(leg,skin,[
      [.495,.12,.114,.366],[.763,.139,.148,.345,-.015],[.964,.151,.143,.326],
      [1.085,.142,.143,.32,.02],[1.314,.173,.171,.288]
    ]);
    const w=short?.251:jog?.142:.218;
    const x=short?.31:.374;
    const low=short?[]:[
      [.51,jog?.148:.219,.211,.365],[.551,.223,.224,.373],[.602,.215,.202,.355],
      [.642,.224,.211,.363],[.763,jog?.224:.205,.203,.346],
      [1.004,.213,.224,.334,.015],[1.065,.229,.214,.311,.014],[1.126,.215,.22,.323,.019]
    ];
    tailor(leg,pants,[
      [cuff,w,w,x],...low,[1.278,short?.252:.23,.245,.299],[1.53,.252,.267,.275],
      [1.757,.264,.283,.252],[1.945,.261,.274,.24],[2.041,.235,.254,.24]
    ],.021);
    tailor(leg,seam,[[cuff-.01,w+.008,w+.008,x],[cuff+(jog?.105:.031),w+.011,w+.012,x]]);
    if(!jog){
      line(leg,seam,.008,[[.498,1.968,0],[.526,1.53,0],[.534,1.205,0],...(short?[]:[[.538,.89,0],[.58,.566,0],[.595,.411,0]])]);
      box(leg,shade(pants,.87),.258,1.736,-.28,.285,.233,.03,.021).rotation.z=-.04;
    }
    tailor(leg,white,[[.168,.109,.118,.38],[.442,.125,.131,.375],[.713,.146,.157,.35]]);
    if(short)for(const y of [.61,.671]){
      tailor(leg,pants,[[y,.147,.158,.354],[y+.028,.147,.158,.354]]);
    }
  }
}
function accessory(root,l,accent){
  const trim=shade(accent,.65),contrast=cloth(ink(accent));
  if(l.accessory==='cap'){
    tailor(root,accent,[
      [4.079,.539,.517],[4.141,.544,.523],[4.268,.525,.495],[4.39,.46,.432],
      [4.492,.351,.328],[4.555,.206,.188],[4.576,.055,.051]
    ]);
    ball(root,accent,0,4.578,0,.054,.026,.054);
    ball(root,accent,0,4.083,.436,.487,.046,.367).rotation.x=.093;
    for(const side of sides){
      line(root,trim,.007,[[0,4.58,0],[.205*side,4.516,.211],[.359*side,4.345,.329],[.417*side,4.11,.334]]);
      ball(root,trim,side*.515,4.262,.05,.016,.024,.024);
    }
    label(root,'TA',contrast,0,4.292,.497,.302,.19).rotation.x=-.346;
  }else if(l.accessory==='bag'){
    const belt=cloth(0x1d2029);
    const points=[[.448,3.086,-.251],[.463,3.202,-.077],[.441,3.197,.111],[.363,3.048,.298],
      [.204,2.871,.366],[-.056,2.662,.399],[-.345,2.399,.337],[-.545,2.281,.177],
      [-.563,2.31,-.084],[-.401,2.397,-.277],[-.128,2.615,-.377],[.199,2.856,l.top==='hood'?-.465:-.345],[.448,3.086,-.251]];
    line(root,belt,.047,points);
    const bag=new T.Group();
    root.add(bag);
    bag.rotation.z=.226;bag.position.set(-.133,2.53,.403);
    box(bag,accent,0,0,0,.711,.364,.169,.066);
    box(bag,trim,0,-.035,.087,.62,.195,.074,.036);
    box(bag,belt,0,.045,.123,.509,.019,.012,.004);
    box(bag,contrast,.197,.02,.141,.028,.068,.012,.005);
    label(bag,'TA',contrast,0,-.048,.127,.131,.096);
  }
}

export function mannequin(look){
  const root=new T.Group();
  const skin=cloth(0xc6855e),hair=cloth(0x241c20),white=cloth(0xfffcf2);
  const shirt=cloth(look.shirtColor),pants=cloth(look.pantsColor),accent=cloth(look.accent);
  face(root,skin,hair,white,look.accessory==='cap');
  lower(root,look,skin,pants,white);
  top(root,look,skin,shirt,white);
  accessory(root,look,accent);
  return root;
}
