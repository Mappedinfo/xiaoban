// 小伴 · 共享脚本:底部导航 + 催促轮询弹条
(function(){
  const PAGES = [
    ['today', 'index.html', '🌱', '今日'],
    ['chat',  'chat.html',  '💬', '小伴'],
    ['log',   'log.html',   '📖', '记录'],
  ];
  const nav = document.querySelector('nav');
  if (nav) {
    const cur = nav.dataset.page;
    nav.innerHTML = PAGES.map(([id, href, ico, label]) =>
      `<a href="${href}"${id === cur ? ' class="on"' : ''}><span class="ico">${ico}</span>${label}</a>`
    ).join('');
  }

  // 催促消息轮询:任何页面都能收到小伴的“唠叨”
  let showing = false;
  async function pollNag(){
    try{
      const r = await fetch('/api/nag');
      const d = await r.json();
      (d.nags || []).forEach(n => toast(n));
    }catch(e){}
    setTimeout(pollNag, 20000);
  }
  function toast(text){
    // 一次只显示一条,后面的排队
    if (showing) { setTimeout(() => toast(text), 4000); return; }
    showing = true;
    const t = document.createElement('div');
    t.className = 'toast'; t.textContent = text;
    document.body.appendChild(t);
    setTimeout(() => { t.remove(); showing = false; }, 8000);
  }
  pollNag();
})();
