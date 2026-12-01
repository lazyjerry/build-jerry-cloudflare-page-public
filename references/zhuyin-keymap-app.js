// 行銷頁「支援的鍵盤配置」：滑鼠移到配置名稱上、或點按（觸控與鍵盤）時切換示意圖。
// 沒有 JS 時顯示第一張。
document.querySelectorAll('[data-layouts]').forEach((box) => {
  const buttons = box.querySelectorAll('button[data-layout]');
  const images = box.querySelectorAll('img[data-layout]');
  const show = (id) => {
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.layout === id)));
    images.forEach((img) => { img.hidden = img.dataset.layout !== id; });
  };
  buttons.forEach((b) => {
    b.addEventListener('click', () => show(b.dataset.layout));
    // 觸控也會送 pointerenter，只讓滑鼠以 hover 切換，避免點按時先跳一次。
    b.addEventListener('pointerenter', (e) => {
      if (e.pointerType === 'mouse') show(b.dataset.layout);
    });
  });
});
