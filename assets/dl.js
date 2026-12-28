// 받을 파일 고르기: 원본 게임 유무 × 그림 → 파일 하나. 최신 배포판이 있으면 그 파일로 바로 잇고, 실패하면 배포 페이지로 간다.
const REL='https://github.com/pol2002co-cloud/steel-empire-rework/releases/latest';
const FILES={'full-hd':['FullGame-HD.zip',590,'HD 전체판'],'full-sd':['FullGame.zip',393,'일반 전체판'],'patch-hd':['HD.zip',267,'HD 패치'],'patch-sd':['PatchOnly.zip',37,'일반 패치']};
const url={};
const links=()=>document.querySelectorAll('[data-file]').forEach(a=>{a.href=url[a.dataset.file]||REL});
function pick(){
  const f=document.querySelector('[data-pick]');if(!f)return;
  const own=f.elements.own.value,art=f.elements.art.value,[,mb,name]=FILES[own+'-'+art];
  const a=f.querySelector('[data-result]');a.dataset.file=own+'-'+art;a.textContent=`${name} 받기 `;
  a.append(Object.assign(document.createElement('small'),{textContent:mb+'MB'}));
  f.querySelectorAll('[data-how]').forEach(x=>x.hidden=x.dataset.how!==own);
  f.querySelectorAll('[data-cmd]').forEach(x=>x.hidden=x.dataset.cmd!==art);
  document.querySelectorAll('[data-sizes]').forEach(x=>x.textContent=Object.values(FILES).map(v=>`${v[2]} ${v[1]}MB`).join(', '));
  links();
}
document.querySelector('[data-pick]')?.addEventListener('change',pick);pick();links();
fetch('https://api.github.com/repos/pol2002co-cloud/steel-empire-rework/releases/latest').then(r=>r.ok?r.json():Promise.reject()).then(r=>{
  for(const k in FILES){const z=r.assets.find(x=>x.name===`SteelEmpire-Rework-${r.tag_name}-${FILES[k][0]}`);if(z){url[k]=z.browser_download_url;FILES[k][1]=Math.round(z.size/1048576)}}
  pick();links();
}).catch(()=>{});
// 움직이는 화면은 보일 때만 튼다. 움직임을 줄여 달라고 설정한 사람에게는 멈춘 그림을 보여 준다.
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const io=new IntersectionObserver(l=>l.forEach(x=>x.isIntersecting&&!calm&&!x.target.dataset.off?x.target.play().catch(()=>{}):x.target.pause()));
document.querySelectorAll('video').forEach(v=>io.observe(v));
document.querySelectorAll('[data-pause]').forEach(b=>b.addEventListener('click',()=>{const v=document.getElementById(b.dataset.pause),off=!v.paused;off?(v.dataset.off=1,v.pause()):(delete v.dataset.off,v.play());b.textContent=off?'화면 재생':'화면 멈춤'}));
// 1999년 화면과 새 화면 비교
document.querySelectorAll('.ba input').forEach(r=>r.addEventListener('input',()=>r.parentElement.style.setProperty('--x',r.value+'%')));
