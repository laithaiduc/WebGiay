export const $ = (selector, parent=document) => parent.querySelector(selector);
export const all = (selector, parent=document) => [...parent.querySelectorAll(selector)];
export const state = JSON.parse($('#closet-data').textContent);
export const pairs = state.pairs.filter(p=>!p.dream);
export const dreams = state.pairs.filter(p=>p.dream);
export const pair = id=>state.pairs.find(p=>p.id===Number(id));
export const product = id=>state.catalog.find(p=>p.id===Number(id));
export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const esc = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const money = n=> n==null?'Chưa nhập':Number(n).toLocaleString('vi-VN')+' ₫';
export const date = d=>d?d.split('-').reverse().join('/'):'—';
export const icon = name=>`<svg aria-hidden="true"><use href="#${name}"/></svg>`;
export const action = (cmd,label,style='',id='')=>`<button type="button" class="sc-btn ${style}" data-cmd="${cmd}" data-id="${id}">${label}</button>`;
export const options = (obj,selected)=>Object.entries(obj).map(([k,v])=>`<option value="${esc(k)}" ${String(selected)===k?'selected':''}>${esc(v)}</option>`).join('');
export const field = (label,name,type='text',value='',attrs='')=>`<label>${label}<input name="${name}" type="${type}" value="${esc(value)}" ${attrs}></label>`;
export const select = (label,name,choices,value)=>`<label>${label}<select name="${name}">${options(choices,value)}</select></label>`;
export const save = text=>`<button class="sc-btn primary" type="submit">${text} ${icon('arrow')}</button>`;
export const sheet=$('#sheet');
export function modal(title,html,cls=''){
  sheet.className=cls;
  sheet.innerHTML=`<div class="sheet-head"><h2 id="sheet-title">${esc(title)}</h2>${action('close',icon('close'),'round')}</div><div class="sheet-body">${html}</div><div role="alert" id="sc-error"></div>`;
  $('.sheet-head button').setAttribute('aria-label','Đóng');
  if(!sheet.open)sheet.showModal();
  sheet.scrollTop=0;
  cutouts(sheet);
}
let timer;
export function toast(text){
  if(sheet.open){
    $('#sc-error').textContent=text;
    $('#sc-error').scrollIntoView({block:'nearest'});
    return;
  }
  const node=$('#toast');
  node.textContent=text;
  node.classList.add('show');
  clearTimeout(timer);
  timer=setTimeout(()=>node.classList.remove('show'),3400);
}
export async function post(cmd,values={}){
  const body=values instanceof FormData ? values : new FormData();
  if(body!==values)for(const [key,value] of Object.entries(values)){
    for(const item of [value].flat())body.append(key,item);
  }
  const url=cmd.startsWith('/') ? cmd : '/closet/action/'+cmd+'/';
  const res=await fetch(url,{method:'POST',headers:{'X-CSRFToken':$('#closet input[name=csrfmiddlewaretoken]').value},body});
  if(res.redirected) throw Error('Phiên đã hết hạn, hãy tải lại trang.');
  const result=await res.json().catch(()=>null);
  if(!res.ok||!result)throw Error(result?.error||'Không thể lưu. Vui lòng tải lại trang.');
  return result;
}
export async function change(cmd,data,hash){
  await post(cmd,data);
  if(hash) history.replaceState(null,'','#'+hash);
  location.reload();
}
export async function share(path){
  const url=new URL(path,location.origin).href;
  if(navigator.share){
    try{await navigator.share({url,title:state.name});return}
    catch(e){if(e.name==='AbortError')return}
  }
  try{await navigator.clipboard.writeText(url);toast('Đã sao chép liên kết.')}
  catch{prompt('Sao chép liên kết',url)}
}
export const shoe = p=>`<img class="cutout" data-product="${p.product||0}" src="${esc(p.image)}" alt="${esc(p.name)}" draggable="false">`;

// Drop only the studio backdrop connected to the outside of a catalog photo.
// White leather and highlights inside the contour retain their own opacity.
const cache=new Map();
function silhouette(img){
  const canvas=document.createElement('canvas');
  const scale=Math.min(1,800/Math.max(img.naturalWidth,img.naturalHeight));
  canvas.width=Math.round(img.naturalWidth*scale);canvas.height=Math.round(img.naturalHeight*scale);
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#fff';
  ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(img,0,0,canvas.width,canvas.height);
  const w=canvas.width,h=canvas.height,pixels=ctx.getImageData(0,0,w,h),d=pixels.data;
  const limit=Math.max(230,d[0]-10);
  const stack=[0];
  let left=w,right=0,top=h,bottom=0;
  while(stack.length){
    const i=stack.pop(),p=i*4;
    if(!d[p+3])continue;
    const low=Math.min(d[p],d[p+1],d[p+2]);
    if(low<limit)continue;
    d[p+3]=0;
    if(i%w)stack.push(i-1);
    if(i%w!==w-1)stack.push(i+1);
    if(i>=w)stack.push(i-w);
    if(i<w*(h-1))stack.push(i+w);
  }
  for(let i=0;i<w*h;i++){
    if(!d[i*4+3])continue;
    const x=i%w,y=Math.floor(i/w);
    left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
  }
  if(right<=left||bottom<=top)return img.src;

  canvas.width=right-left+1;canvas.height=bottom-top+1;
  ctx.putImageData(pixels,-left,-top);
  return canvas.toDataURL();
}
export function cutouts(scope=document){
  for(const img of all('img.cutout:not([data-ready])',scope)){
    img.dataset.ready='1';
    if(!Number(img.dataset.product))continue;
    const src=img.src;
    const apply=()=>{
      if(!img.naturalWidth)return;
      if(!cache.has(src))cache.set(src,silhouette(img));
      img.src=cache.get(src);
    };
    if(img.complete)apply();else img.addEventListener('load',apply,{once:true});
  }
}
