// 소개 페이지의 화면 전환과 영상 재생을 관리하고 기존 오프라인 게임을 종료한다.
const choices = [...document.querySelectorAll('.choices button')];
const captions = document.querySelectorAll('figcaption span');
const shot = document.querySelector('.shot');
const image = shot.querySelector('img');
const dialog = document.querySelector('dialog');
const video = dialog.querySelector('video');
const large = dialog.querySelector('img');

function selectScene(button) {
  choices.forEach((item, index) => {
    item.setAttribute('aria-pressed', String(item === button));
    captions[index].hidden = item !== button;
  });
  shot.href = image.src = 'media/' + button.dataset.shot + '.webp';
  image.alt = button.dataset.alt;
}
choices.forEach((button, index) => {
  button.addEventListener('click', () => selectScene(button));
  button.addEventListener('keydown', event => {
    const offset = {ArrowLeft:-1, ArrowUp:-1, ArrowRight:1, ArrowDown:1}[event.key];
    if (!offset) return;
    event.preventDefault();
    const next = choices[(index + offset + choices.length) % choices.length];
    next.focus();
    selectScene(next);
  });
});

function preview(event) {
  if (!dialog.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const movie = event.currentTarget !== shot;
  video.hidden = !movie;
  large.hidden = movie;
  if (!movie) {
    large.src = image.src;
    large.alt = image.alt;
  }
  dialog.querySelector('h2').textContent = movie ? '실제 플레이 영상' : image.alt;
  dialog.showModal();
  if (movie) video.play().catch(() => { /* 브라우저가 자동 재생을 제한하면 재생 버튼을 사용한다. */ });
}
document.querySelector('.watch').addEventListener('click', preview);
shot.addEventListener('click', preview);
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});
dialog.addEventListener('close', () => {
  video.pause();
  if (video.readyState) video.currentTime = 0;
});

if ('serviceWorker' in navigator) {
  const scope = new URL('./', location.href).href;
  navigator.serviceWorker.getRegistration(scope).then(registration => {
    if (registration?.scope === scope && registration.active?.scriptURL === scope + 'sw.js') {
      return registration.update();
    }
  }).catch(() => { /* 오프라인이거나 이미 등록 해제된 경우 다음 방문 시 확인한다. */ });
}
