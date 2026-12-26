// Clear any tab-local portrait left by older versions of the closet.
try{sessionStorage.removeItem('ta.tryon.avatar')}catch{}
const slides = [...document.querySelectorAll('.slide')];
let index = 0;
function changeSlide(step) {
  slides[index].hidden = true;
  index = (index + slides.length + step) % slides.length;
  slides[index].hidden = false;
  document.querySelector('.pager b').textContent = String(index + 1).padStart(2, '0');
  document.querySelector('.track i').style.transform = 'translateX(' + index * 100 + '%)';
}
document.querySelector('.pager .prev')?.addEventListener('click', () => changeSlide(-1));
document.querySelector('.next')?.addEventListener('click', () => changeSlide(1));
document.querySelector('.sort select')?.addEventListener('change', e => e.target.form.requestSubmit());

for (const form of document.querySelectorAll('.favorite')) {
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const button = form.querySelector('button');
    button.disabled = true;
    try {
      const res = await fetch(form.action, {method:'POST', body:new FormData(form)});
      if (!res.ok) throw new Error();
      const {saved} = await res.json();
      button.setAttribute('aria-pressed', saved);
      if (!saved && document.querySelector('.tools .active')) location.reload();
    } catch {
      alert('Không thể lưu yêu thích. Vui lòng thử lại.');
    } finally {
      button.disabled = false;
    }
  });
}

const dialog = document.querySelector('#viewer');
const stage = dialog.querySelector('#stage');
const message = dialog.querySelector('#status');
dialog.querySelector('.icon').onclick = () => dialog.close();
dialog.addEventListener('click', e => {
  const box = dialog.getBoundingClientRect();
  if (e.target === dialog && (e.clientX < box.left || e.clientX > box.right ||
      e.clientY < box.top || e.clientY > box.bottom)) dialog.close();
});
for (const spin of document.querySelectorAll('.spin')) {
  spin.onclick = () => spin.closest('.slide').querySelector('.view').click();
}

async function preview({name, image, profile, model}) {
  const controller = new AbortController();
  const {signal} = controller;
  dialog.querySelector('h2').textContent = name;
  dialog.querySelector('.controls').hidden = true;
  dialog.addEventListener('close', () => {
    controller.abort();
    stage.replaceChildren();
  }, {once:true});
  dialog.showModal();
  message.textContent = 'Đang tải mô hình…';
  try {
    const {mount} = await import(dialog.dataset.script);
    if (signal.aborted) return;
    const original = await mount(stage, {image, profile, model}, signal);
    if (signal.aborted) return;
    message.textContent = (original ? '' : 'Mô hình minh họa · ') + 'Kéo để xoay, cuộn hoặc chụm để thu phóng';
    dialog.querySelector('.controls').hidden = false;
  } catch (error) {
    if (signal.aborted) return;
    const fallback = new Image();
    fallback.alt = name;
    fallback.src = image;
    stage.replaceChildren(fallback);
    message.textContent = 'Không mở được chế độ 3D. Bạn có thể xem ảnh sản phẩm tại đây.';
  }
}
document.addEventListener('click', event => {
  const button = event.target.closest('button.view, button[data-closet-model]');
  if (button) preview(button.dataset);
});


const filters = document.querySelector('#filters');
if (filters) {
  document.querySelector('.open-filters').onclick = () => {
    filters.querySelector('form').reset();
    filters.showModal();
  };
  filters.querySelector('.icon').onclick = () => filters.close();
  filters.addEventListener('click', event => {
    if (event.target === filters && event.clientX < filters.getBoundingClientRect().left) filters.close();
  });
  filters.querySelector('form').addEventListener('formdata', ({formData}) => {
    for (const key of ['size', 'price']) if (!formData.get(key)) formData.delete(key);
  });
}

document.querySelectorAll('.reveal').forEach(button => {
  button.addEventListener('click', () => {
    const field = document.getElementById(button.getAttribute('aria-controls'));
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(visible));
    button.setAttribute('aria-label', visible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
    button.querySelector('use').setAttribute('href', visible ? '#eye-off' : '#eye');
  });
});

const userMenu = document.querySelector('.user-menu');
if (userMenu) {
  document.addEventListener('click', e => {
    if (!userMenu.contains(e.target)) userMenu.open = false;
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && userMenu.open) {
      userMenu.open = false;
      userMenu.querySelector('summary').focus();
    }
  });
}

const soldSizes = document.getElementById('sold-sizes');
if (soldSizes) {
  const sold = JSON.parse(soldSizes.textContent);
  const size = document.getElementById('size');
  const buy = document.getElementById('buy-pair');
  const initial = buy.innerHTML;
  function updateAvailability() {
    buy.disabled = sold.includes(Number(size.value));
    buy.innerHTML = buy.disabled ? 'Cỡ này tạm hết hàng' : initial;
  }
  size.addEventListener('change', updateAvailability);
  updateAvailability();
}
