import {$,all,state as s,pairs,dreams,pair,product,esc,money,date,icon,action as btn,options,field,select,save,
  sheet,modal,toast,post,change,share,shoe,cutouts,reduced} from './common.js';

// Layered flat-lay illustration. Each item has its own cut, seams and color.
function board(l,p=pair(l.pair)){
  const pants={
    jeans:'M41 33L186 33L210 340L130 346L113 142L96 346L18 340Z',
    jogger:'M41 33L186 33Q217 110 190 337H139L113 130L88 337H37Q9 112 41 33',
    short:'M39 33H186L213 199L126 208L112 130L100 208L14 199Z'
  };
  const tops={
    tee:'M83 45L31 68L1 136L49 157L66 126L60 264Q140 274 220 264L214 126L231 157L279 136L249 68L197 45L168 32Q140 57 112 32Z',
    hood:'M90 48L42 71L5 262L45 276L76 150L66 271H216L204 150L235 276L275 262L238 71L190 48Q193 0 140 2Q87 0 90 48Z',
    jersey:'M85 29L111 20Q140 100 169 20L195 29Q184 96 221 107L216 268H64L59 107Q96 96 85 29'
  };
  return `<div class="board">
    <svg viewBox="0 0 510 465" aria-label="Trang phục phối cùng ${esc(p.name)}">
    <g stroke="#0003" stroke-width="2" transform="translate(253 26) rotate(10 110 190)">
      <path d="${pants[l.pants]}" fill="${l.pantsColor}"/>
      <path d="M40 49H186M43 92Q76 86 77 51M185 92Q151 86 150 51M112 51V128" fill="none"/>
      <path d="M43 38H185" stroke="#ffffff44" stroke-width="6"/>
      <path d="M59 100L46 ${l.pants==='short'?185:320}M166 100L179 ${l.pants==='short'?185:320}" fill="none" stroke="#0001" stroke-width="14"/>
    </g>
    <g transform="translate(14 16) rotate(-9 140 145)" stroke="#0003" stroke-width="2">
      <path fill="${l.shirtColor}" d="${tops[l.top]}"/>
      <path d="M71 255Q140 262 209 255M81 86L82 222M199 86V222" fill="none" stroke="#0002" stroke-width="5"/>
      ${l.top==='hood'?'<path fill="#0002" d="M100 42Q140 0 180 42L140 78ZM104 177H176L200 227H80Z"/><path d="M130 74v48m20-48v40" stroke="#fff9" stroke-width="4"/>':l.top==='jersey'?'<text x="140" y="188" text-anchor="middle" font-size="85" font-weight="800" fill="#fffb">23</text>':'<path d="M110 35Q140 75 170 35" stroke-width="7" fill="none"/><path d="M168 91h25v26l-13 6-12-6Z" fill="#ffffff24"/>'}
    </g>
    <g transform="translate(45 315) rotate(-14 65 50)" stroke="#0003" fill="${l.accent}" stroke-width="2">
      ${l.accessory==='cap'?'<path d="M6 70Q0 0 72 2Q139 2 142 74Z"/><path d="M6 70Q65 56 142 74Q68 129 6 70"/><path d="M42 67Q40 9 72 2Q105 9 106 67" fill="#fff2"/>':l.accessory==='bag'?'<path d="M5 48Q70-35 137 48" stroke-width="10" fill="none"/><rect x="1" y="36" rx="12" width="142" height="78"/><rect x="14" y="60" rx="6" width="116" height="48" fill="#0002"/><path d="M20 67H124" stroke="#fff8"/>':''}
    </g></svg>
    <div>${shoe(p)}</div>
  </div>`;
}
function saved(l){
  const p=pair(l.pair);
  return `<article data-look="${l.id}">${board(l)}<h3>${esc(l.name)}</h3><p>${esc(p.name)} · EU ${p.size}</p><div class="row">
    ${btn('showLook','Xem 3D','primary',l.id)}
    ${s.private?
      (l.shared&&s.public?btn('send','Sao chép / Chia sẻ','primary',l.id):'')+
      btn('downloadLook','Tải ảnh PNG','',l.id)+
      btn('publish',l.shared?'Ẩn outfit':'Công khai','',l.id)+btn('removeLook','Xóa','danger',l.id):
      btn('detail','Xem giày','',p.id)}
    </div></article>`;
}
let studioController;
export function closeStudio(){
  studioController?.abort();
  studioController=null;
}

function stageMarkup(){
  return `<div class="try-on">
    <div class="try-screen" tabindex="0" role="group" aria-label="Nhân vật 3D. Kéo để xoay hoặc dùng phím mũi tên, cộng trừ để thu phóng, Home để đặt lại."></div>
    <div class="try-caption"><b>${icon('cube')} 3D</b><span class="try-angle">360°</span></div>
    <div class="try-zoom">
      <button type="button" data-turn="in" aria-label="Phóng to">+</button>
      <button type="button" data-turn="out" aria-label="Thu nhỏ">−</button>
      <button type="button" data-turn="snapshot" disabled aria-label="Chụp ảnh 3D" title="Tải ảnh ở góc đang xem">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h4l2-3h6l2 3h4v13H3Z"/><circle cx="12" cy="13" r="4"/></svg>
      </button>
    </div>
    <div class="try-buttons">
      <button type="button" data-turn="left" aria-label="Xoay trái">↶</button>
      <button type="button" data-turn="play" aria-pressed="false">Tự xoay</button>
      <button type="button" data-turn="right" aria-label="Xoay phải">↷</button>
      <button type="button" data-turn="portrait">Chân dung</button>
      <button type="button" data-turn="feet">Giày</button>
      <button type="button" data-turn="reset">Đặt lại</button>
    </div>
    <p class="try-hint" role="status">Đang dựng nhân vật…</p>
  </div>`;
}

// One renderer per active editor or pop-up. Ignore late imports after leaving the room.
function fitting(stage,controller){
  const {signal}=controller;
  let apply,latest,flat=false;
  function paint(){
    if(signal.aborted||!latest)return;
    const [look,p]=latest;
    if(flat){
      stage.innerHTML=board(look,p)+'<p class="try-hint">Thiết bị không mở được 3D. Đang xem bản phối 2D.</p>';
      cutouts(stage);
      return;
    }
    if(apply)apply(look,{...product(p.product),image:p.image,color:p.color});
  }
  const graphics=new AbortController();
  signal.addEventListener('abort',()=>graphics.abort(),{once:true});
  function report(state){
    if(signal.aborted)return;
    if(state==='fallback'){
      flat=true;
      graphics.abort();
      stage.classList.add('flat');
      paint();
    }else{
      $('.try-hint',stage).textContent=state==='loading'?'Đang tải giày…':
        'Kéo để xoay 360° · Chụm để thu phóng'+(state==='estimate'?' · Giày minh họa':'');
      stage.dataset.status=state;
      $('[data-turn="snapshot"]',stage).disabled=state==='loading';
    }
  }
  import($('#viewer').dataset.script).then(async({createStudio})=>{
    if(signal.aborted)return;
    apply=await createStudio(stage,graphics.signal,report);
    paint();
  }).catch(error=>{
    console.warn('Outfit Studio: could not start 3D',error);
    report('fallback');
  });
  return (look,p)=>{latest=[look,p];paint()};
}

function showLook(id){
  const l=s.outfits.find(item=>item.id===+id),p=pair(l.pair);
  $('#preview [data-turn="play"][aria-pressed="true"]')?.click();
  modal(l.name,stageMarkup()+'<p>'+esc(p.name)+' · EU '+p.size+'</p>','try-dialog');
  const controller=new AbortController();
  sheet.addEventListener('close',()=>{
    controller.abort();
    if(!sheet.open)sheet.replaceChildren();
  },{once:true});
  fitting($('.try-on',sheet),controller)(l,p);
}

export function studio(embedded=false){
  const el=$(embedded?'#shared-looks':'#area');
  const demo=!pairs.length;
  const choices=demo?s.catalog.map(item=>({...item,product:item.id})):pairs;
  if(!choices.length){
    el.innerHTML='<h2>Phòng phối đồ</h2><p>Thêm một đôi giày vào bộ sưu tập trước khi phối đồ.</p><a class="sc-btn primary" href="#owned">Về kệ trưng bày</a>';
    return;
  }
  const heading=s.private?'Phòng phối đồ 3D':'Trang phục đã chia sẻ';
  el.innerHTML=`<div class="shelf-toolbar"><div><p class="sc-kicker">Outfit Studio</p><h2>${heading}</h2></div></div>
    ${s.private?`<div class="studio">
      <div id="preview">${stageMarkup()}</div>
      <form ${demo?'':'data-action="outfit"'} id="editor">
        ${s.preview?'<p class="try-demo">Chọn một đôi giày, phối trang phục rồi bấm máy ảnh để tải ảnh về.</p>':demo?'<p class="try-demo">Đang thử giày mẫu của cửa hàng. Thêm giày vào tủ để lưu outfit.</p>':field('Tên outfit','name','text','','required maxlength=60 placeholder="Ví dụ: Cuối tuần"')}
        ${select(demo?'Giày mẫu':'Giày trong tủ','id',Object.fromEntries(choices.map(p=>[p.id,p.name+(demo?'':' · EU '+p.size)])),choices[0].id)}
        ${[['top','Áo','shirtColor','#2549be'],['pants','Quần','pantsColor','#303247'],['accessory','Phụ kiện','accent','#ff7624']].map(([k,label,c,value])=>`<div class="garment">${select(label,k,s.labels[k])+field('Màu',c,'color',value,'aria-label="Màu '+label.toLowerCase()+'"')}</div>`).join('')}
        ${s.preview?'<a href="/#products" class="sc-btn primary">Xem sản phẩm</a>':demo?'<a href="#owned" class="sc-btn primary">Về tủ thêm giày</a>':save('Lưu outfit')}
        <div id="suggest"></div>
      </form></div>${s.preview?'':'<h2>Đã lưu · '+s.outfits.length+'</h2>'}`:''}
    <div class="looks ${s.single?'single':''}">${s.outfits.map(saved).join('')}</div>`;
  cutouts(el);
  if(!s.private)return;
  studioController=new AbortController();
  const dress=fitting($('.try-on',el),studioController);
  const form=$('#editor');
  const shoeId=new URLSearchParams(location.search).get('shoe');
  if(s.preview&&choices.some(item=>item.id===Number(shoeId)))form.elements.id.value=String(Number(shoeId));
  if(demo)form.onsubmit=e=>e.preventDefault();
  function paint(){
    const values=Object.fromEntries(new FormData(form));
    const selected=choices.find(p=>p.id===+values.id);
    form.elements.accent.closest('label').hidden=values.accessory==='none';
    values.accent=form.elements.accent.value;
    dress(values,selected);
    const cats=values.top==='jersey'?['basketball','training']:values.pants==='short'?['running','tennis']:['skate','lifestyle'];
    const available=choices.filter(p=>p!==selected).sort((a,b)=>Number(cats.includes(b.category))-Number(cats.includes(a.category)));
    $('#suggest').innerHTML=available.length?'Thử cùng '+available.slice(0,2).map(p=>btn('suggest',esc(p.name),'',p.id)).join(''):'';
  }
  form.oninput=paint;
  paint();
}

function download(canvas,filename){
  const link=document.createElement('a');
  link.download=filename+'.png';
  link.href=canvas.toDataURL('image/png');
  link.click();
}

// Render only the chosen look. The export doesn't publish the closet or include account data.
async function downloadLook(id){
  const look=s.outfits.find(l=>l.id===+id),p=pair(look.pair);
  const tile=$('[data-look="'+look.id+'"] .board');
  const clothes=$('svg',tile).cloneNode(true),sneaker=$('img',tile);
  clothes.setAttribute('width',1020);
  clothes.setAttribute('height',930);
  const flat=new Image();
  flat.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(clothes));
  try{
    await Promise.all([flat.decode(),document.fonts.ready]);
    if(!sneaker.complete)await new Promise(resolve=>{
      sneaker.addEventListener('load',resolve,{once:true});
      sneaker.addEventListener('error',resolve,{once:true});
    });
    await sneaker.decode();
  }catch{throw Error('Chưa tải được ảnh trang phục. Hãy thử lại.')}
  const canvas=document.createElement('canvas');
  canvas.width=1080;canvas.height=1350;
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#f1f2f6';ctx.fillRect(0,0,1080,1350);
  ctx.fillStyle='#1e4bff';ctx.fillRect(0,0,1080,110);
  ctx.fillStyle='#fff';ctx.font='italic 800 48px Barlow, sans-serif';
  ctx.fillText('TA   /   OUTFIT STUDIO',48,72);
  ctx.save();
  ctx.shadowColor='#151c3240';ctx.shadowBlur=18;ctx.shadowOffsetY=14;
  ctx.drawImage(flat,30,147,1020,930);
  ctx.translate(760,910);ctx.rotate(-Math.PI/12);
  const scale=Math.min(500/sneaker.naturalWidth,279/sneaker.naturalHeight);
  const width=sneaker.naturalWidth*scale,height=sneaker.naturalHeight*scale;
  ctx.drawImage(sneaker,-width/2,-height/2,width,height);
  ctx.restore();
  ctx.fillStyle='#141928';ctx.font='800 74px Manrope, sans-serif';
  ctx.fillText(look.name,50,1200,980);
  ctx.fillStyle='#425173';ctx.font='600 40px Manrope, sans-serif';
  ctx.fillText(p.name+'  /  '+p.color,50,1280,980);
  download(canvas,'Outfit-'+look.id);
}

function draw(w){
  const canvas=$('#report'),ctx=canvas.getContext('2d');
  const gradient=ctx.createLinearGradient(0,0,1080,1350);
  gradient.addColorStop(0,'#133eef');gradient.addColorStop(1,'#090d35');
  ctx.fillStyle=gradient;ctx.fillRect(0,0,1080,1350);
  ctx.strokeStyle='#ffffff22';ctx.lineWidth=4;
  for(let i=0;i<15;i++){ctx.beginPath();ctx.ellipse(926,220,445+i*20,120+i*12,-.71,0,Math.PI*2);ctx.stroke()}
  function text(str,x,y,font,color='#fff',width=940){
    ctx.font=font;ctx.fillStyle=color;ctx.fillText(str,x,y,width);
  }
  text(s.name,70,95,'800 44px Manrope');
  text('SNEAKER WRAPPED',64,243,'italic 800 122px Barlow');
  text(String(w.year),64,435,'italic 800 210px Barlow','#dcff50');
  const stats=[['Đôi sở hữu',w.count+' đôi'],['Thêm trong năm','+'+w.added],['Thương hiệu',w.brand],['Màu yêu thích',w.color],
    ['Đi nhiều nhất',w.best],['Lượt đi đôi này',w.wears+' lần'],['Phong cách',w.style],['Giá trị đã ghi', $('#prices').checked?money(w.value):'Đã ẩn']];
  stats.forEach(([k,v],i)=>{
    const x=70+i%2*485,y=565+Math.floor(i/2)*175;
    text(k,x,y,'600 32px Manrope','#c8d6ff');
    text(v,x,y+75,'800 54px Manrope','#fff',440);
  });
  text('TUAN ANH STORE',70,1280,'italic 800 50px Barlow','#dcff50');
}
export function wrapped(w){
  $('#area').innerHTML=`<div class="report-layout">
    <canvas width="1080" height="1350" id="report" aria-label="Tổng kết năm ${w.year}"></canvas>
    <div><p class="sc-kicker">Sneaker Wrapped</p><h2>Năm của bạn</h2>
    ${select('Năm tổng kết','year',Object.fromEntries(Array.from({length:s.wrapped.year-1899},(_,i)=>[s.wrapped.year-i,s.wrapped.year-i])),w.year)}
    <p>${w.count} đôi đến hết năm ${w.year} · ${w.added} đôi mới. Tổng giá mua đã ghi ${money(w.value)}${w.unknown?' ('+w.unknown+' đôi chưa có giá)':''}.</p>
    <p>${esc(w.brand)} · ${esc(w.color)} · ${esc(w.style)}</p><p>Đi nhiều nhất: ${esc(w.best)} · ${w.wears} lần.</p>
    <label class="tick"><input id="prices" type="checkbox"> Hiện giá trị bộ sưu tập trên ảnh</label>
    ${btn('export','Tải ảnh PNG','primary')}</div></div>`;
  const year=$('[name=year]');
  for(const opt of [...year.options])year.prepend(opt);
  year.value=String(w.year);
  year.onchange=async()=>{
    const r=await fetch('/closet/wrapped/'+year.value+'/');
    if(r.ok&&!r.redirected)wrapped(await r.json());else toast('Không tải được năm này.');
  };
  $('#prices').onchange=()=>draw(w);
  document.fonts.load('italic 800 80px Barlow').then(()=>{if($('#report'))draw(w)});
  draw(w);
}
export const styleActions={
  showLook,
  downloadLook,
  suggest:id=>{const f=$('#editor');f.elements.id.value=id;f.oninput()},
  publish:id=>{
    const look=s.outfits.find(l=>l.id===+id);
    if(!s.public&&!look.shared){toast('Hãy bật tủ công khai trong phần Riêng tư trước.');return}
    return change('share-look',{id,shared:look.shared?0:1});
  },
  send:id=>share(s.outfits.find(l=>l.id===+id).url),
  removeLook:id=>{if(confirm('Xóa outfit này?'))return change('remove-look',{id})},
  export:()=>download($('#report'),'Sneaker-Wrapped-'+$('[name=year]').value)
};
