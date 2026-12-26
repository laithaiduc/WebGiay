import {$,all,state as s,pairs,dreams,pair,product,esc,money,date,icon,action as btn,options,field,select,save,
  sheet,modal,toast,post,change,share,shoe,cutouts,reduced} from './common.js';

const leds={Minimalist:'#fff6d7',Industrial:'#c3eaff',Japanese:'#ffe7ac',Luxury:'#ffbd56',Cyberpunk:'#a973ff',Streetwear:'#adff45',Futuristic:'#51f9ff'};
export const settings={theme:'Minimalist',material:'auto',wall:'auto',light:leds[s.decor.theme]||leds.Minimalist,intensity:88,columns:3,angle:-8,sticker:'none',aura:false,...s.decor};
export const stickers={none:'',bolt:'ϟ',crown:'♛',star:'★',love:'♥'};

function add(dream){
  modal(dream?'Thêm vào tủ mơ ước':'Thêm giày',`<form data-action="${dream?'dream':'add'}" enctype="multipart/form-data">
    <label>Mẫu giày<select name="product">${dream?'':'<option value="">Giày mua bên ngoài</option>'}
    ${s.catalog.map(a=>`<option value="${a.id}">${esc(a.name)}</option>`).join('')}</select></label>
    <div id="picked"></div>
    ${dream?'':`<fieldset id="manual">
      ${field('Tên giày','name','text','','maxlength="120" required')}
      <div class="duo">${field('Thương hiệu','brand','text','','required')+field('Màu sắc','color','text','','required')}</div>
      ${select('Loại giày','category',s.categories,'lifestyle')}
      <label>Ảnh giày · JPG, PNG, WebP tối đa 2 MB<input name="photo" type="file" accept="image/png,image/jpeg,image/webp"></label>
    </fieldset>`}
    <div class="duo">${field('Cỡ EU','size','number',40,'min="15" max="60" required')}
    ${dream?'':field('Số lần đã dùng','uses','number',0,'min="0" max="100000"')}</div>
    ${dream?'':field('Giá mua (₫) · tùy chọn','price','number','','min="0"')+`<div class="duo">${field('Ngày mua','purchased','date',s.today,`max="${s.today}"`)+field('Hết bảo hành','warranty','date')}</div>`}
    ${save('Thêm vào tủ')}
  </form>`);
  const f=$('form',sheet);
  function pick(){
    const item=product(f.elements.product.value),manual=$('#manual');
    if(manual)manual.hidden=manual.disabled=!!item;
    const size=f.elements.size;
    size.min=item?.low||15;size.max=item?.high||60;
    size.value=Math.max(+size.min,Math.min(+size.max,40));
    $('#picked').innerHTML=item?`<div class="picker-image">${shoe({...item,product:item.id})}<span>${esc(item.color)} · EU ${item.low}–${item.high}</span></div>`:'';
    cutouts(sheet);
  }
  f.elements.product.onchange=pick;pick();
}
function detail(id){
  const p=pair(id),item=product(p.product);
  const buy=item?`<a class="sc-btn primary" href="${item.url}?size=${p.size}">${s.private&&!p.dream?'Mua lại':'Xem sản phẩm'} ↗</a>`:'';
  const until=p.warranty?(p.warranty<s.today?'Đã hết hạn':'Đến '+date(p.warranty)):'Chưa nhập';
  const viewer=item?`<button type="button" class="sc-btn model-link" data-closet-model
    data-name="${esc(p.name)}" data-image="${esc(p.image)}" data-profile="${esc(item.profile)}"
    data-model="${esc(item.model)}" aria-label="Xem 3D ${esc(p.name)}">${icon('cube')} Xem 3D</button>`:'';
  const head=`<div class="spotlight">${shoe(p)}</div><div class="pair-line"><p class="pair-summary">${esc(p.brand)} · EU ${p.size} · ${esc(p.color)}</p>${viewer}</div>`;
  const remove=btn('delete','Gỡ khỏi tủ','danger',p.id);
  let body='';
  if(!s.private)body=buy;
  else if(p.dream){
    const sold=item.unavailable.includes(p.size)||p.size<item.low||p.size>item.high;
    body=`<p>${money(item.price)} · ${sold?'Hết cỡ':item.sale?'Đang giảm giá':'Còn hàng'}</p>
      <p>${esc(p.notice)}</p><form data-action="watch" data-id="${p.id}">
      <label class="tick"><input type="checkbox" name="watch" value="1" ${p.watch?'checked':''}>Thông báo trong tủ khi giá giảm hoặc có lại cỡ này</label>
      ${save('Lưu và đánh dấu đã đọc')}</form><div class="row">${buy+remove}</div>`;
  }else{
    body=`<div class="pair-facts">
      ${[['Ngày mua',date(p.purchased)],['Giá mua',money(p.price)],['Đã dùng',p.uses+' lần'],['Bảo hành',until]].map(([k,v])=>`<span>${k}<b>${v}</b></span>`).join('')}
      </div><div class="row">${btn('wear','+ Đã đi hôm nay','',p.id)+buy}</div>
      <form data-action="edit" data-id="${p.id}">
        <div class="duo">${select('Tình trạng','condition',Object.fromEntries(s.conditions.map(k=>[k,k])),p.condition)}
        ${select('Đánh giá','rating',{0:'Chưa đánh giá',1:'★',2:'★★',3:'★★★',4:'★★★★',5:'★★★★★'},p.rating)}</div>
        ${field('Hạn bảo hành','warranty','date',p.warranty)}
        <label>Nhận xét<textarea name="review" maxlength="800">${esc(p.review)}</textarea></label>
        <label>Ghi chú riêng<textarea name="notes" maxlength="1500">${esc(p.notes)}</textarea></label>
        ${save('Lưu thông tin')}
      </form>${p.delivered?'':remove}`;
  }
  const from=$('.slot[data-id="'+p.id+'"] img')?.getBoundingClientRect();
  const lamp=s.private?`<details class="lamp"><summary>Đèn LED riêng · ${p.lighting.intensity==null?'Theo tủ':p.lighting.intensity+'%'}</summary>
    <form data-action="lighting" data-id="${p.id}">
      <label class="tick"><input name="custom" value="1" type="checkbox" ${p.lighting.intensity==null?'':'checked'}>Dùng đèn riêng cho đôi này</label>
      <div class="duo">${field('Đèn RGB'+(s.level<2?' · cấp 2':''),'light','color',p.lighting.light||settings.light,s.level<2?'disabled':'')}
      ${field('Cường độ','intensity','range',p.lighting.intensity??settings.intensity,'min="0" max="100"')}</div>
      ${save('Lưu đèn')}
    </form></details>`:'';
  modal(p.name,head+body+lamp,'pair-detail');
  if(s.private){
    const f=$('.lamp form');
    f.oninput=e=>{
      if(e.target.name!=='custom')f.elements.custom.checked=true;
      const power=f.elements.custom.checked?f.elements.intensity.value:settings.intensity;
      const color=f.elements.custom.checked?f.elements.light.value:settings.light;
      $('.spotlight').style.background='radial-gradient(ellipse at top,'+color+Math.round(power*2.55).toString(16).padStart(2,'0')+',transparent)';
    };
  }
  const img=$('.spotlight img');
  if(from&&!reduced){
    const to=img.getBoundingClientRect();
    img.animate([{transform:`translate(${from.x+from.width/2-to.x-to.width/2}px,${from.y+from.height/2-to.y-to.height/2}px) scale(.58) rotate(-12deg)`},{transform:'none'}],{duration:450,easing:'cubic-bezier(.2,.8,.3,1)'});
  }
}
export function decorate(d){
  const cabinet=$('.cabinet');
  if(!cabinet)return;
  Object.assign(cabinet.dataset,{theme:d.theme,material:d.material,wall:d.wall});
  cabinet.classList.toggle('aura',!!d.aura);
  for(const [name,value] of Object.entries({cols:d.columns,led:d.light,power:d.intensity/100,angle:d.angle+'deg'})){
    cabinet.style.setProperty('--'+name,value);
  }
  for(const badge of all('.sticker'))badge.textContent=stickers[d.sticker];
  $('.rack-head span').textContent='TA / '+d.theme;
}
function customize(){
  const d=settings;
  modal('Tùy chỉnh tủ',`<form data-action="decor">
    ${field('Tên tủ','name','text',s.name,'required maxlength="60"')}
    <label>Chủ đề<select name="theme">${Object.entries(s.themes).map(([t,l])=>`<option value="${t}" ${d.theme===t?'selected':''} ${s.level<l?'disabled':''}>${t} ${s.level<l?'· cấp '+l:''}</option>`).join('')}</select></label>
    <div class="duo">
    ${select('Chất liệu','material',{auto:'Theo chủ đề',wood:'Gỗ',steel:'Thép',glass:'Kính',stone:'Bê tông'},d.material)}
    ${select('Hình nền','wall',{auto:'Theo chủ đề',grid:'Lưới',track:'Đường chạy',city:'Thành phố',mountain:'Núi'},d.wall)}</div>
    <div class="duo">${field('Đèn RGB'+(s.level<2?' · cấp 2':''),'light','color',d.light,s.level<2?'disabled':'')}
    ${field('Cường độ','intensity','range',d.intensity,'min="0" max="100"')}</div>
    <div class="duo">${select('Ngăn mỗi hàng','columns',{2:'2',3:'3',4:'4',5:'5'},d.columns)}
    ${field('Góc đặt','angle','range',d.angle,'min="-25" max="25"')}</div>
    ${select('Sticker'+(s.level<3?' · cấp 3':''),'sticker',{none:'Không dùng',bolt:'ϟ Tia chớp',star:'★ Ngôi sao',crown:'♛ Vương miện',love:'♥ Trái tim'},d.sticker)}
    <label class="tick"><input type="checkbox" name="aura" ${d.aura?'checked':''} ${s.level<5?'disabled':''}>Hologram cho giày đã sở hữu · cấp 5</label>
    ${save('Lưu thiết kế')}
  </form>`,'design');
  const f=$('form',sheet);
  f.elements.sticker.disabled=s.level<3;
  f.oninput=e=>{
    if(e.target.name==='theme')f.elements.light.value=leds[e.target.value];
    decorate({...Object.fromEntries(new FormData(f)),light:f.elements.light.value,sticker:f.elements.sticker.value,aura:f.elements.aura.checked});
  };
  sheet.addEventListener('close',()=>decorate(settings),{once:true});
}
function badges(){
  modal('Cấp độ & huy hiệu',`<p class="xp-label">${s.levels[s.level-1][1]} · ${s.xp} XP</p>
    <p>Nhận hàng +50 XP/đôi · Thêm thủ công +20 · Chấm sao +15 · Lưu outfit +20 · Hoàn tất hồ sơ +50.</p>
    <div class="medals">${s.badges.map(([title,text,won],i)=>`<div class="${won?'won':''}"><span>${['🏆','🔥','🌈','👑','🎨','💎'][i]}</span><b>${title}</b><small>${text}</small></div>`).join('')}</div>
    ${s.levels.map(([xp,name,prize],i)=>`<p class="prize"><b>${s.level>i?'✓':'○'} ${name} · ${xp} XP</b>${prize}</p>`).join('')}`);
}
function today(){
  modal('Hôm nay đi giày gì?',`<form data-action="spin">
  ${select('Dịp','purpose',{school:'Đi học',work:'Đi làm',fun:'Đi chơi',date:'Hẹn hò',run:'Chạy bộ',trip:'Du lịch'})}
  ${select('Thời tiết','weather',{any:'Bất kỳ',sun:'Nắng',rain:'Mưa',cold:'Lạnh'})}
  ${select('Tông trang phục','tone',{any:'Tùy ý',light:'Sáng',dark:'Tối',warm:'Ấm',cool:'Lạnh'})}
  ${save('Chọn giúp tôi')}</form>`);
}
export async function spin(data){
  const purpose={school:['skate','lifestyle'],work:['lifestyle','tennis'],fun:['skate','basketball','lifestyle'],date:['lifestyle','tennis'],run:['running','trail'],trip:['trail','running']}[data.purpose];
  const weather={any:[],sun:['running','tennis'],rain:['trail'],cold:['trail','basketball']}[data.weather];
  const tone={any:/^$/,light:/white|trắng|kem|be\b/i,dark:/đen|black|navy/i,warm:/đỏ|vàng|cam|nâu/i,cool:/xanh|tím|blue/i}[data.tone];
  const score=p=>5*purpose.includes(p.category)+2*weather.includes(p.category)+2*tone.test(p.color)+1/(1+p.uses)+Math.random()-(p.last===s.today?1:0);
  const pick=pairs.map((p,i)=>[i,score(p)]).sort((a,b)=>b[1]-a[1])[0][0];
  sheet.close();
  const slots=all('.slot[data-id]');
  const steps=Math.min(16,slots.length*2);
  for(let i=reduced?steps:0;i<=steps;i++){
    const el=slots[(slots.length*2+pick-steps+i)%slots.length];
    if(!el.isConnected)return;
    el.classList.add('winner');
    if(!reduced)await new Promise(done=>setTimeout(done,i===steps?570:65+i*8));
    el.classList.remove('winner');
  }
  const p=pairs[pick];
  modal('Hôm nay chọn '+p.name,`<div class="spotlight">${shoe(p)}</div><p>${esc(s.categories[p.category])} · EU ${p.size} · Đã dùng ${p.uses} lần</p><div class="row">${btn('wear','Đã đi hôm nay','primary',p.id)+btn('today','Chọn lại')}</div>`);
}
function privacy(){
  modal('Chia sẻ tủ',`<p>${s.public?'Khách có thể xem tên tủ, các đôi đã sở hữu và outfit bạn cho phép chia sẻ. Chuyển về riêng tư sẽ ẩn tất cả outfit.':'Chỉ bạn nhìn thấy tủ này. Khi bật công khai, mọi người có thể xem tên tủ, ảnh của giày đã sở hữu, màu và cỡ. Hãy kiểm tra nội dung ảnh trước khi chia sẻ.'}</p>
    <p>Giá mua, đơn hàng, ghi chú, số lần dùng và tủ mơ ước luôn riêng tư.</p>
    <div class="row">${s.public?btn('copy','Chia sẻ','primary')+`<a class="sc-btn" href="${s.url}">Xem trang công khai</a>`:''}
    ${btn('visibility',s.public?'Chuyển về riêng tư':'Bật tủ công khai',s.public?'danger':'primary')}</div>`);
}
export const tools={add,detail,settings:customize,badges,today,privacy};
