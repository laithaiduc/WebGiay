import * as T from 'three';
import catalog from './catalog.json';

// Side-view landmarks in the source photos [x, upper edge, tread edge].
// The two sides share one photograph. Width and interior are approximations.
const profiles = {
  gt: {
    size:540, laces:[.30,.56], opening:[.70,.94], width:.191,
    edge:[[17,373,373],[21,359,391],[32,349,407],[56,344,428],[96,339,440],
      [143,329,450],[180,319,455],[222,300,456],[266,279,454],[300,269,455],
      [324,247,456],[353,226,456],[365,215,456],[378,218,456],[383,235,456],
      [386,277,456],[409,302,456],[430,306,456],[447,302,455],[463,264,454],
      [475,268,452],[490,286,448],[500,321,443],[510,366,434],[516,421,421]]
  },
  kd: {
    size:671, laces:[.27,.60], opening:[.71,.945], width:.198,
    edge:[[71,466,466],[77,450,483],[98,437,501],[140,419,519],[177,412,527],
      [214,403,531],[252,391,531],[310,369,532],[346,346,533],[376,323,533],
      [406,284,533],[419,272,533],[434,285,533],[454,319,533],[480,357,533],
      [501,374,533],[519,375,533],[544,350,532],[560,336,530],[575,347,526],
      [584,392,520],[596,458,504],[600,479,479]]
  },
  jd: {
    size:500, laces:[.32,.61], opening:[.73,.946], width:.177,
    edge:[[92,301,301],[95,286,310],[102,276,314],[120,273,318],[153,267,322],
      [178,263,324],[195,252,325],[222,244,325],[247,229,325],[272,212,325],
      [291,199,324],[308,188,324],[321,204,324],[329,224,323],[345,233,323],
      [362,230,322],[381,219,321],[388,235,320],[395,264,319],[398,306,306]]
  }
};

const widths = [[0,0],[.01,.30],[.035,.52],[.10,.80],[.22,.99],[.32,1],
  [.44,.94],[.58,.81],[.68,.76],[.83,.78],[.90,.73],[.96,.57],[.99,.32],[1,0]];

function interpolate(rows,x,column) {
  let i=1;
  while (i<rows.length-1 && rows[i][0]<x) i++;
  const a=rows[i-1], b=rows[i];
  return T.MathUtils.lerp(a[column],b[column],(x-a[0])/(b[0]-a[0]));
}

function tube(group,points,radius,material) {
  const curve=new T.CatmullRomCurve3(points);
  group.add(new T.Mesh(new T.TubeGeometry(curve,points.length*2,radius,8),material));
}

function personalColor(color){
  const colors={'đen':0x21212b,'trắng':0xf7f6f3,'xám':0x92969e,'xanh lá':0x208055,
    'xanh rêu':0x64704e,'xanh':0x3264cb,'đỏ':0xd63232,'hồng':0xff91b3,
    'tím':0x9e5ed5,'cam':0xf07d20,'vàng':0xeabe34,'be':0xc6a884,'nâu':0x854723};
  const text=(color||'').trim().toLowerCase();
  const key=Object.keys(colors).find(k=>text.startsWith(k));
  return colors[key]??T.Color.NAMES[text]??0x616775;
}

export async function makeShoe(profile,image,color) {
  const key=image.split('/').pop().split('.')[0];
  const {edge,size,height=size,width,opening,laces,laceColor,studs}=catalog[key] || profiles[profile] || profiles.gt;
  const start=edge[0][0], length=edge.at(-1)[0]-start;
  const group=new T.Group();
  const light=profile==='kd';
  const dark=new T.MeshStandardMaterial({color:light?0x69737f:0x18191f,roughness:.92,side:T.DoubleSide});
  const lace=new T.MeshStandardMaterial({color:laceColor || (light?0xe0e3eb:0x32323d),roughness:.78});
  const skin=new T.MeshStandardMaterial({side:T.DoubleSide,roughness:.84});
  if(!profile && image.endsWith('/silhouette.svg')){
    skin.color.set(personalColor(color));
    lace.color.set(0xeeeeea);
  }else try {
    skin.map=await new T.TextureLoader().loadAsync(image);
    skin.map.colorSpace=T.SRGBColorSpace;
    skin.map.anisotropy=4;
  } catch {
    skin.color.set(0x616775);
  }
  function section(t) {
    const pixel=start+length*t;
    const top=(height-interpolate(edge,pixel,1))/length;
    const floor=(height-interpolate(edge,pixel,2))/length;
    const half=width*interpolate(widths,t,1);
    const hole=Math.sqrt(Math.max(0,1-((2*t-opening[0]-opening[1])/(opening[1]-opening[0]))**2));
    return {pixel,top,floor,half,hole};
  }

  // Sweep a cross section from the underside around the upper to the insole.
  // Split the lining from the photo UVs to keep the inside free of branding.
  for (const side of [-1,1]) {
    const vertices=[], uv=[], outer=[], lining=[];
    const n=160;
    for (let i=0;i<=n;i++) {
      const t=i/n;
      const {pixel,top,floor,half,hole}=section(t);
      const ring=[[0,0],[.76,0],[.92,.016],[.99,.057],[1,.18],[.975,.27],
        [.965,.34],[.99,.46],[.98,.60],[.94,.71],[.86,.82],[.74,.90],
        [.60,.95],[.46,.98],[.51*hole,1],[.42*hole,1-.03*hole],
        [.39*hole,1-.13*hole],[.34*hole,1-.61*hole],[0,1-.66*hole]];
      const stride=ring.length;
      ring.forEach(([z,h],j)=>{
        const y=floor+(top-floor)*h;
        vertices.push(t,y,z*half*side);
        if(!profile)uv.push(.06+.88*t,.14+.74*h);
        else uv.push(pixel/size,(floor+(top-floor)*(.025+.95*h - (t < .32 && profile==='gt' ? .076*h**5 : 0)))*length/height);
        if (!i || !j) return;
        const a=i*stride+j, b=a-stride;
        const faces=(j<=1 || j>=16)?lining:outer;
        if (side>0) faces.push(b-1,a-1,a,b-1,a,b);
        else faces.push(b-1,a,a-1,b-1,b,a);
      });
    }
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(vertices,3));
    geometry.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geometry.setIndex([...outer,...lining]);
    geometry.addGroup(0,outer.length,0);
    geometry.addGroup(outer.length,lining.length,1);
    geometry.computeVertexNormals();
    group.add(new T.Mesh(geometry,[skin,dark]));
  }

  for (let row=0;row<6;row++) {
    for (const direction of [-1,1]) {
      const points=[];
      for (let s=-1;s<=1.01;s+=.125) {
        const t=laces[0]+(laces[1]-laces[0])*(row+.4*direction*s)/5;
        const {top,floor,half}=section(t);
        const y=top-(top-floor)*.068*s*s+.006+direction*.004;
        points.push(new T.Vector3(t,y,s*half*.65));
      }
      tube(group,points,.007,lace);
    }
  }
  if (studs) {
    const geometry=new T.CylinderGeometry(.028,.019,.056,12);
    for (const t of [.1,.22,.34,.46,.76,.88]) {
      const {floor,half}=section(t);
      for (const side of [-1,1]) {
        const stud=new T.Mesh(geometry,dark);
        stud.position.set(t,floor-.024,side*half*.59);
        group.add(stud);
      }
    }
    return group;
  }
  // Independent chevron ridges follow the curvature of the outsole.
  for (let i=1;i<34;i++) {
    const points=[];
    for (let s=-1;s<=1.01;s+=.25) {
      const t=i/34+.013*Math.abs(s);
      const {floor,half}=section(t);
      points.push(new T.Vector3(t,floor,s*half*.82));
    }
    tube(group,points,.005,dark);
  }
  return group;
}
