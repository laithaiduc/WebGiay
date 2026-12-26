import {$,all,state as s,pairs,dreams,pair,product,esc,money,date,icon,action as btn,options,field,select,save,
  sheet,modal,toast,post,change,share,shoe,cutouts,reduced} from './common.js';

import {studio,styleActions,wrapped,closeStudio} from './studio.js?v=studio-human-1';
import {tools,decorate,settings,stickers,spin} from './tools.js';
const root=$('#closet'), area=$('#area');
const tab=()=>s.private&&['dream','studio','wrapped'].includes(location.hash.slice(1))?location.hash.slice(1):'owned';
const list=()=>tab()==='dream'?dreams:pairs;
function header(){
  const rank=s.levels?.[s.level-1],next=s.levels?.[s.level];
  const percent=next?Math.round((s.xp-rank[0])*100/(next[0]-rank[0])):100;
  const level=s.private?`<button data-cmd="badges" class="level"><span class="rank">LV ${s.level}</span>
    <span><b>${rank[1]}</b> · ${s.xp}${next?' / '+next[0]:''} XP<i><em style="width:${percent}%"></em></i></span></button>`:'';
  const social=s.self?'<a class="sc-btn" href="/closet/">Tủ của tôi</a>':s.signed?
    btn('like','♥ '+s.likes,s.liked?'primary':'')+btn('follow',s.following?'Đang theo dõi':'Theo dõi',s.following?'':'primary'):
    `<a class="sc-btn" href="/login/?next=${encodeURIComponent(location.pathname)}">Đăng nhập để theo dõi</a>`;
  $('#room-head').innerHTML=`<div><p class="sc-kicker">Virtual Sneaker Closet</p><h1>${esc(s.name)}</h1>
    <div class="sc-stats">${pairs.length} đôi · ${s.followers} người theo dõi · ${s.likes} lượt thích</div></div>
    <div class="room-tools">${s.private?level+btn('settings','Tùy chỉnh')+btn('privacy',s.public?'Công khai ↗':icon('lock')+' Riêng tư'):social}</div>`;
}
function render(){
  closeStudio();
  sheet.close();
  if(s.preview)return studio();
  const items=[['owned','Bộ sưu tập',pairs.length],['dream','Tủ mơ ước',dreams.length],['studio','Phối đồ',s.outfits.length],['wrapped','Wrapped','']];
  $('#tabs').innerHTML=(s.private?items.map(([k,title,n])=>`<a href="#${k}" class="${tab()===k?'on':''}">${title} <small>${n}</small></a>`).join('')+btn('badges','Huy hiệu'):'')+
    '<a class="community" href="/closet/community/">Cộng đồng ↗</a>';
  if(tab()==='studio'||s.single)return studio();
  if(tab()==='wrapped')return wrapped(s.wrapped);
  const dreaming=tab()==='dream',arr=list(),notices=dreams.filter(p=>p.notice);
  area.innerHTML=`<div class="shelf-toolbar">
    <div><p class="sc-kicker">${dreaming?'Dream Closet':'My Collection'}</p><h2>${dreaming?'Tủ mơ ước':'Kệ trưng bày'}</h2></div>
    <div class="row">${s.private?(!dreaming&&arr.length?btn('today','Hôm nay đi giày gì?'):'')+
      btn('add',dreaming?'+ Thêm mơ ước':'+ Thêm giày','primary'):''}</div>
    </div>
    ${s.private&&notices.length?`<div class="alerts">${notices.map(p=>btn('detail',esc(p.name)+' · EU '+p.size+' · '+esc(p.notice),'',p.id)).join('')}</div>`:''}
    <div class="cabinet">
      <div class="rack-head"><span>TA / ${esc(settings.theme)}</span><span>${dreaming?'DREAM':'COLLECTION'} — ${String(arr.length).padStart(2,'0')}</span></div>
      <div class="rack"></div>
    </div>
    <p class="sc-help">${s.private?(arr.length?'Kéo tay nắm để đổi vị trí. Chọn một đôi để xem chi tiết.':dreaming?'Chọn mẫu và cỡ bạn muốn. Khi nhận hàng, hình chiếu sẽ chuyển thành đôi thật.':'Thêm giày đã có hoặc xác nhận đã nhận hàng trong <a href="/profile/orders/">Đơn hàng</a>.'):'Chọn một đôi để xem sản phẩm.'}</p>
    ${!s.private?'<section id="shared-looks"></section>':''}`;
  decorate(settings);
  drawShelf();
  if(!s.private&&s.outfits.length)studio(true);
}
function slot(p,i){
  const item=product(p.product), locked=p.dream&&item&&(item.unavailable.includes(p.size)||p.size<item.low||p.size>item.high);
  return `<article class="slot ${p.dream?'holo':''} ${p.dream&&item?.sale?'sale':''} ${esc(p.arrival)}" data-id="${p.id}" style="--i:${Math.min(i,12)}">
    <div class="slot-number">${String(i+1).padStart(2,'0')}</div>
    ${s.private?`<button type="button" class="handle" aria-label="Di chuyển ${esc(p.name)}" data-cmd="move" data-id="${p.id}">⠿</button>`:''}
    <button class="inspect" data-cmd="detail" data-id="${p.id}">
      <span class="led"></span><span class="sticker">${stickers[settings.sticker]}</span>
      <span class="display-shoe">${shoe(p)}</span>
      ${p.arrival==='box'?'<span class="shoe-box"><i></i>TA</span>':''}
      <span class="tag"><b>${esc(p.name)}</b><small>EU ${p.size} · ${esc(p.color)}</small></span>
      ${locked?`<span class="stock-badge">${icon('lock')} Hết cỡ</span>`:p.dream&&item?.sale?'<span class="stock-badge">Giảm giá</span>':''}
    </button>
  </article>`;
}
function drawShelf(){
  const rack=$('.rack'),arr=list();
  rack.innerHTML=arr.map(slot).join('');
  for(const el of all('.slot[data-id]',rack)){
    const light=pair(el.dataset.id).lighting;
    if(light.light)el.style.setProperty('--led',light.light);
    if(light.intensity!=null)el.style.setProperty('--power',light.intensity/100);
  }
  const columns=getComputedStyle(rack).gridTemplateColumns.split(' ').length;
  const count=s.private?Math.ceil((arr.length+1)/columns)*columns-arr.length:0;
  for(let i=0;i<count;i++){
    rack.insertAdjacentHTML('beforeend',`<button class="slot vacant" data-cmd="add" style="--i:${Math.min(arr.length+i,12)}"><span class="led"></span>
      <span>＋</span>${tab()==='dream'?'Thêm mơ ước':'Thêm giày'}</button>`);
  }
  if(!arr.length&&!s.private)rack.innerHTML='<p>Tủ chưa có giày trưng bày.</p>';
  cutouts(rack);
  if(s.private)dragShelf(rack,arr);
  const arrivals=arr.filter(p=>p.arrival);
  if(arrivals.length){
    $('.slot.box,.slot.unlock')?.scrollIntoView({block:'nearest'});
    post('seen',{ids:arrivals.map(p=>p.id)}).catch(()=>{});
    arrivals.forEach(p=>p.arrival='');
  }
}

function dragShelf(rack,arr){
  let drag;
  rack.onpointerdown=e=>{
    const handle=e.target.closest('.handle');
    if(!handle||e.button!==0)return;
    // Hit-test stable cells instead of elements sliding under the pointer.
    const cells=all('.slot[data-id]',rack).map(node=>node.getBoundingClientRect());
    drag={node:handle.closest('.slot'),x:e.clientX,y:e.clientY,scroll:window.scrollY,cells};
    rack.setPointerCapture(e.pointerId);
  };
  rack.onpointermove=e=>{
    if(!drag)return;
    if(!drag.ghost&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<6)return;
    if(!drag.ghost){
      drag.ghost=drag.node.querySelector('img').cloneNode();
      drag.ghost.className='shoe-ghost';
      document.body.append(drag.ghost);
      drag.node.classList.add('dragging');
    }
    drag.ghost.style.transform=`translate(${e.clientX}px,${e.clientY}px) translate(-50%,-50%) rotate(-12deg)`;
    if(e.clientY<55)window.scrollBy(0,-16);
    if(e.clientY>innerHeight-55)window.scrollBy(0,16);
    const y=e.clientY+window.scrollY-drag.scroll;
    const index=drag.cells.findIndex(r=>e.clientX>=r.left&&e.clientX<=r.right&&y>=r.top&&y<=r.bottom);
    const slots=all('.slot[data-id]',rack),target=slots[index];
    if(!target||target===drag.node)return;
    const rects=slots.map(el=>el.getBoundingClientRect());
    if(slots.indexOf(target)<slots.indexOf(drag.node))target.before(drag.node);else target.after(drag.node);
    if(!reduced)slots.forEach((el,i)=>{
      el.getAnimations().forEach(a=>a.cancel());
      const end=el.getBoundingClientRect();
      el.animate([{transform:`translate(${rects[i].x-end.x}px,${rects[i].y-end.y}px)`},{transform:'none'}],{duration:180});
    });
  };
  rack.onpointercancel=()=>{drag?.ghost?.remove();drag=null;drawShelf()};
  rack.onpointerup=()=>{
    if(!drag)return;
    if(!drag.ghost){const id=drag.node.dataset.id;drag=null;move(id);return}
    drag.ghost.remove();
    drag.node.classList.remove('dragging');
    drag=null;
    reorder(all('.slot[data-id]',rack).map(el=>pair(el.dataset.id)),arr).catch(e=>toast(e.message));
  };
}
async function reorder(ordered,arr){
  try{
    await post('reorder',{ids:ordered.map(p=>p.id),dream:arr===dreams?1:0});
    arr.splice(0,arr.length,...ordered);
    sheet.close();
  }finally{if($('.rack'))drawShelf()}
}
function move(id){
  const arr=list();
  modal('Đổi vị trí',`<form data-action="move" data-id="${id}">${select('Ngăn tủ','position',Object.fromEntries(arr.map((a,i)=>[i,'#'+(i+1)+' · '+a.name])),arr.indexOf(pair(id)))}${save('Đặt vào ngăn')}</form>`);
}

const commands={...tools,...styleActions,close:()=>sheet.close(),move,
  add:()=>tools.add(tab()==='dream'), wear:id=>change('wear',{id}),
  delete:id=>{if(confirm('Gỡ đôi này và lịch sử sử dụng khỏi tủ?'))return change('delete',{id})},
  visibility:()=>change('privacy',{public:s.public?0:1}), copy:()=>share(s.url),
  like:()=>change(s.url+'like/',{enabled:s.liked?0:1}),
  follow:()=>change(s.url+'follow/',{enabled:s.following?0:1})
};
root.addEventListener('click',async e=>{
  const b=e.target.closest('[data-cmd]');
  if(!b)return;
  b.disabled=true;
  try{await commands[b.dataset.cmd](b.dataset.id)}
  catch(error){toast(error.message)}
  finally{b.disabled=false}
});
root.addEventListener('submit',async e=>{
  const f=e.target;
  if(!f.dataset.action)return;
  e.preventDefault();
  const data=new FormData(f),cmd=f.dataset.action;
  if(f.dataset.id)data.set('id',f.dataset.id);
  if(cmd==='decor'||cmd==='lighting'){
    if(!data.has('light'))data.set('light',f.elements.light.value);
    if(cmd==='decor'&&!data.has('sticker'))data.set('sticker','none');
  }
  const button=$('button[type=submit]',f);
  button.disabled=true;
  try{
    if(cmd==='spin')await spin(Object.fromEntries(data));
    else if(cmd==='move'){
      const arr=list(),order=arr.filter(p=>p.id!==+f.dataset.id);
      order.splice(+data.get('position'),0,pair(f.dataset.id));
      await reorder(order,arr);
    }else await change(cmd,data,cmd==='outfit'?'studio':null);
  }catch(error){toast(error.message)}
  finally{button.disabled=false}
});
sheet.onclick=e=>{
  const r=sheet.getBoundingClientRect();
  if(e.target===sheet&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))sheet.close();
};
window.addEventListener('hashchange',render);
document.addEventListener('click',e=>{
  const link=e.target.closest('a[href]');
  if(!link||e.defaultPrevented||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||reduced||!$('.rack')||link.getAttribute('href').startsWith('#')||link.target)return;
  e.preventDefault();
  root.classList.add('leaving');
  setTimeout(()=>location.assign(link.href),470);
});
window.addEventListener('pageshow',()=>root.classList.remove('leaving'));
if(!s.preview)header();
render();
