// 하단 메뉴: 게임처럼 숫자 키로도 이동
const tabs = [...document.querySelectorAll('.hud a:not(.date)')];
addEventListener('keydown', e => {
  if (e.ctrlKey || e.altKey || e.metaKey || e.target.closest('input,textarea,iframe')) return;
  tabs[e.key - 1]?.click();
});
const seen = new IntersectionObserver(list => list.forEach(x => {
  if (x.isIntersecting) tabs.forEach(t => t.hash === '#' + x.target.id ? t.setAttribute('aria-current', 'true') : t.removeAttribute('aria-current'));
}), { rootMargin: '-45% 0px -50%' });
document.querySelectorAll('header[id],section[id]').forEach(s => seen.observe(s));

document.querySelector('[data-yt]').addEventListener('click', e => {
  const f = document.createElement('iframe');
  f.src = 'https://www.youtube-nocookie.com/embed/' + e.currentTarget.dataset.yt + '?autoplay=1&rel=0';
  f.title = '강철제국 리워크 소개 영상';
  f.allow = 'autoplay; encrypted-media; fullscreen';
  f.className = 'screen';
  e.currentTarget.replaceWith(f);
});

// 최신 배포판의 설치 파일로 바로 연결. 실패하면 배포 페이지 링크가 그대로 남는다.
fetch('https://api.github.com/repos/pol2002co-cloud/steel-empire-rework/releases/latest')
  .then(r => r.ok ? r.json() : Promise.reject())
  .then(r => {
    document.querySelectorAll('[data-zip]').forEach(a => {
      const z = r.assets.find(x => x.name === `SteelEmpire-Rework-${r.tag_name}-${a.dataset.zip}`);
      if (!z) return;
      a.href = z.browser_download_url;
      document.querySelector(`[data-size="${a.dataset.zip}"]`).textContent = `${Math.round(z.size / 1048576)}MB`;
    });
    const d = new Date(r.published_at);
    document.querySelector('[data-ver]').textContent =
      `지금 버전은 ${r.tag_name.replace(/^v/, '')}, ${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일에 올렸습니다.`;
  }).catch(() => {});
