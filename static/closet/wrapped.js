import {$,state as s,esc,money,action as btn,select,toast} from './common.js';

function download(canvas,filename){
  const link=document.createElement('a');
  link.download=filename+'.png';
  link.href=canvas.toDataURL('image/png');
  link.click();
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

export function exportWrapped(){
  download($('#report'),'Sneaker-Wrapped-'+$('[name=year]').value);
}
