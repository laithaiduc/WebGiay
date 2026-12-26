import * as T from 'three';

// Some embedded browsers provide Canvas 2D but cannot create a WebGL 2 context.
// Keep the same scene, camera and materials. Project and depth-test the triangles
// locally instead of substituting a flat image or a fixed set of viewpoints.
export function createRenderer(software=false){
  if(!software){
    const canvas=document.createElement('canvas');
    try{
      const context=canvas.getContext('webgl2',{alpha:true,antialias:true});
      if(context){
        const renderer=new T.WebGLRenderer({canvas,context,alpha:true,antialias:true});
        canvas.dataset.renderer='webgl';
        return renderer;
      }
    }catch(error){
      console.warn('WebGL unavailable, using software rendering',error);
    }
  }
  return new SoftwareRenderer();
}

const clamp=T.MathUtils.clamp;
const stride=6;
class SoftwareRenderer{
  constructor(){
    this.domElement=document.createElement('canvas');
    this.domElement.dataset.renderer='cpu';
    this.ctx=this.domElement.getContext('2d',{alpha:true});
    if(!this.ctx)throw new Error('Canvas unavailable');
    this.textures=new WeakMap();
    this.vertices=new Float32Array(0);
    this.projection=new T.Matrix4();
    this.transform=new T.Matrix4();
    this.normal=new T.Matrix3();
    this.ratio=1;
  }
  setPixelRatio(ratio){this.ratio=Math.min(1.4,ratio)}
  getPixelRatio(){return this.ratio}
  getSize(out){return out.set(this.width,this.height)}
  setDrawingBufferSize(w,h,ratio){
    this.ratio=ratio;this.width=w;this.height=h;
    const width=Math.max(1,Math.round(w*ratio)),height=Math.max(1,Math.round(h*ratio));
    if(this.buffer?.width===width&&this.buffer.height===height)return;
    this.domElement.width=width;
    this.domElement.height=height;
    this.buffer=this.ctx.createImageData(width,height);
    this.depth=new Float32Array(width*height);
  }
  setSize(w,h,style=true){
    this.setDrawingBufferSize(w,h,Math.min(this.ratio,Math.sqrt(650000/(w*h))));
    if(style){
      this.domElement.style.width=w+'px';
      this.domElement.style.height=h+'px';
    }
  }
  texture(map){
    if(!map?.image)return null;
    if(this.textures.has(map))return this.textures.get(map);
    const img=map.image;
    const canvas=document.createElement('canvas');
    const scale=Math.min(1,1024/Math.max(img.width,img.height));
    canvas.width=Math.max(1,Math.round(img.width*scale));
    canvas.height=Math.max(1,Math.round(img.height*scale));
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    let pixels=null;
    try{
      ctx.drawImage(img,0,0,canvas.width,canvas.height);
      pixels=ctx.getImageData(0,0,canvas.width,canvas.height);
    }catch{
      // Unsupported compressed textures can still use the material's base color.
    }
    this.textures.set(map,pixels);
    return pixels;
  }
  render(scene,camera){
    if(!this.buffer)return;
    scene.updateMatrixWorld();
    camera.updateMatrixWorld();
    this.projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    this.buffer.data.fill(0);
    this.depth.fill(0);
    const translucent=[];
    scene.traverseVisible(mesh=>{
      if(!mesh.isMesh)return;
      if(mesh.material.transparent)translucent.push(mesh);
      else this.mesh(mesh);
    });
    for(const mesh of translucent)this.mesh(mesh);
    this.ctx.putImageData(this.buffer,0,0);
  }
  mesh(mesh){
    const geo=mesh.geometry;
    const {position,normal,uv,color}=geo.attributes;
    if(!position)return;
    const m=this.transform.multiplyMatrices(this.projection,mesh.matrixWorld).elements;
    const n=this.normal.getNormalMatrix(mesh.matrixWorld).elements;
    const w=this.buffer.width*.5,h=this.buffer.height*.5;
    if(position.count*stride>this.vertices.length)this.vertices=new Float32Array(position.count*stride);
    const v=this.vertices;
    for(let i=0,j=0;i<position.count;i++,j+=stride){
      const x=position.getX(i),y=position.getY(i),z=position.getZ(i);
      const q=1/(m[3]*x+m[7]*y+m[11]*z+m[15]);
      v[j]=w*(1+(m[0]*x+m[4]*y+m[8]*z+m[12])*q)-.5;
      v[j+1]=h*(1-(m[1]*x+m[5]*y+m[9]*z+m[13])*q)-.5;
      v[j+2]=q;
      v[j+3]=1;
      if(normal){
        const a=normal.getX(i),b=normal.getY(i),c=normal.getZ(i);
        const nx=n[0]*a+n[3]*b+n[6]*c,ny=n[1]*a+n[4]*b+n[7]*c,nz=n[2]*a+n[5]*b+n[8]*c;
        const inv=1/(Math.sqrt(nx*nx+ny*ny+nz*nz)||1);
        const key=Math.max(0,(.38*nx+.768*ny+.512*nz)*inv);
        const rim=Math.max(0,(-.22*nx+.87*ny-.44*nz)*inv);
        v[j+3]=.71+.36*key+.31*rim+.09*ny*inv;
        if(color&&mesh.material.vertexColors)v[j+3]*=Math.sqrt(color.getX(i));
      }
      if(uv){
        v[j+4]=uv.getX(i)*q;
        v[j+5]=uv.getY(i)*q;
      }
    }
    const flipped=mesh.matrixWorld.determinant()<0;
    if(Array.isArray(mesh.material)){
      for(const group of geo.groups){
        this.triangles(geo,mesh.material[group.materialIndex],group.start,group.count,flipped);
      }
    }else this.triangles(geo,mesh.material,0,geo.index?.count??position.count,flipped);
  }
  triangles(geo,mat,start,count,flipped){
    if(!mat?.visible)return;
    const {width,height,data}=this.buffer,depth=this.depth,v=this.vertices;
    const indices=geo.index?.array;
    const tex=geo.attributes.uv&&this.texture(mat.map);
    const color=mat.color?.getHex()??0xffffff;
    const r=color>>16,g=(color>>8)&255,b=color&255;
    const cull=mat.side===T.DoubleSide?0:(flipped?-1:1)*(mat.side===T.BackSide?-1:1);
    for(let t=start;t<start+count;t+=3){
      const i=(indices?indices[t]:t)*stride,j=(indices?indices[t+1]:t+1)*stride,k=(indices?indices[t+2]:t+2)*stride;
      const ax=v[i],ay=v[i+1],bx=v[j],by=v[j+1],cx=v[k],cy=v[k+1];
      const abx=bx-ax,aby=by-ay,acx=cx-ax,acy=cy-ay;
      const area=abx*acy-aby*acx;
      if(area*cull>0||Math.abs(area)<.00001||v[i+2]<=0||v[j+2]<=0||v[k+2]<=0)continue;
      const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),x1=Math.min(width-1,Math.floor(Math.max(ax,bx,cx)));
      const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy))),y1=Math.min(height-1,Math.floor(Math.max(ay,by,cy)));
      if(x0>x1||y0>y1)continue;
      const dx1=acy/area,dx2=-aby/area;
      for(let y=y0;y<=y1;y++){
        let u=(x0-ax)*dx1-(y-ay)*acx/area;
        let f=(x0-ax)*dx2+(y-ay)*abx/area;
        for(let x=x0,p=y*width+x0;x<=x1;x++,p++,u+=dx1,f+=dx2){
          const a=1-u-f;
          if(a<-.000001||u<-.000001||f<-.000001)continue;
          const q=a*v[i+2]+u*v[j+2]+f*v[k+2];
          if(q<=depth[p])continue;
          const light=mat.isMeshBasicMaterial?1:a*v[i+3]+u*v[j+3]+f*v[k+3];
          let red=r*light,green=g*light,blue=b*light,alpha=mat.opacity;
          if(tex){
            // Perspective-correct UVs for the product photos and garment prints.
            const s=(a*v[i+4]+u*v[j+4]+f*v[k+4])/q;
            const h=(a*v[i+5]+u*v[j+5]+f*v[k+5])/q;
            const tx=clamp(Math.floor(s*tex.width),0,tex.width-1);
            const ty=clamp(Math.floor((mat.map.flipY?1-h:h)*tex.height),0,tex.height-1);
            const offset=(ty*tex.width+tx)*4;
            red*=tex.data[offset]/255;
            green*=tex.data[offset+1]/255;
            blue*=tex.data[offset+2]/255;
            alpha*=tex.data[offset+3]/255;
          }
          if(alpha<=0||alpha<mat.alphaTest)continue;
          const out=p*4;
          if(alpha<1){
            const old=(1-alpha)*data[out+3]/255,total=alpha+old;
            red=(red*alpha+data[out]*old)/total;
            green=(green*alpha+data[out+1]*old)/total;
            blue=(blue*alpha+data[out+2]*old)/total;
            alpha=total;
          }
          data[out]=red;data[out+1]=green;data[out+2]=blue;data[out+3]=255*alpha;
          if(mat.depthWrite)depth[p]=q;
        }
      }
    }
  }
  dispose(){
    this.buffer=this.depth=this.vertices=this.textures=null;
    this.domElement.width=this.domElement.height=0;
  }
}
