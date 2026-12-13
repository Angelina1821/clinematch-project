const $=q=>document.querySelector(q), main=$('main'), modal=$('dialog')
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const btn=(label,action,hot=false)=>`<button class="${hot?'hot':''}" onclick="${action}">${label}</button>`
const genres={Comedy:'Комедия',Drama:'Драма',Action:'Боевик',Romance:'Мелодрама',Adventure:'Приключения',Thriller:'Триллер',Horror:'Ужасы',Animation:'Анимация',Family:'Семейный',Fantasy:'Фэнтези','Sci-Fi':'Фантастика',Crime:'Криминал',Mystery:'Детектив',History:'История',Music:'Музыка',War:'Военный',Documentary:'Документальный',Biography:'Биография',Sport:'Спорт',Western:'Вестерн'}
const moods={'Удивите меня':[],'Посмеяться':['Comedy'],'Расслабиться':['Family','Animation','Romance'],'Пощекотать нервы':['Horror','Thriller'],'Поразмышлять':['Drama','Mystery','Sci-Fi'],'Почувствовать драйв':['Action','Adventure']}
const company={'Неважно':[],'Вдвоём':['Romance','Drama'],'С друзьями':['Comedy','Action'],'С семьёй':['Animation','Family']}
let s=null,page='',busy=false
function save(){localStorage.cm2=JSON.stringify({id:s.id,page:s.page,finalVote:s.finalVote,winner:s.winner})}
async function request(path,data){
 const r=await fetch('/api/sessions'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 if(!r.ok)throw Error(r.status===422?'Нет совпадений. Смягчи фильтры.':'Не удалось сохранить действие. Обнови страницу.')
 return r.json()
}
async function change(action,data,done){
 if(busy)return
 busy=true
 try{
  const result=await request('/'+s.id+'/'+action,{...data,rev:s.rev})
  const winner=s.winner
  Object.assign(s,result)
  if(winner!=null)s.winner=winner
  done()
 }catch(err){alert(err.message)}finally{busy=false}
}
function poster(m){return `<img draggable="false" class="poster" alt="${esc(m.name)}" src="${esc(/^https:\/\//.test(m.poster)?m.poster:'/static/fallback.svg')}" onerror="this.onerror=null;this.src='/static/fallback.svg'">`}
const tags=m=>(m.genres||[]).map(g=>genres[g]||esc(g)).join(' · ')
const info=m=>[esc(m.year),m.runtime&&parseInt(m.runtime)+' мин',m.imdbRating&&'★ '+esc(m.imdbRating)].filter(Boolean).join('　')
function popup(html){modal.innerHTML=html;modal.showModal()}
function detail(i){const m=s.list[i];popup('<h2>'+esc(m.name)+'</h2>'+info(m)+'<p>'+tags(m)+'</p><p>'+esc(m.description||'Нет описания')+'</p>'+btn('Закрыть','modal.close()'))}
function select(label,name,items){return '<label>'+label+'<select name="'+name+'">'+Object.entries(items).map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')+'</select></label>'}
const options=a=>Object.fromEntries(Object.keys(a).map(k=>[k,k]))
function quiz(){
 const g={'-':'Любой',...genres}
 return '<h1>Что хочется посмотреть?</h1><form onsubmit="start(event)"><div class="fields">'+
 select('Настроение','mood',options(moods))+select('Компания','with',options(company))+
 select('Предпочтительный жанр','genre',g)+select('Исключить жанр','exclude',{...g,'-':'Без исключений'})+
 select('Длительность','time',{any:'Любая',a:'До 90 минут',b:'До 120 минут',c:'До 150 минут'})+
 select('Рейтинг IMDb','rating',{0:'Любой',6:'От 6',7:'От 7',8:'От 8'})+
 '</div><input id="research" type="checkbox" name="research" value="yes"> Участвую в исследовании (время, действия и выбор сохраняются локально)<p>Настроение, компания и любимый жанр влияют на порядок. Возрастной ценз проверь отдельно.</p><button class="hot">Начать свайпы →</button><button name="mode" value="grid">Смотреть сеткой</button></form>'
}
async function start(e){
 e.preventDefault()
 if(busy||s&&!confirm('Заменить прошлую сессию новой?'))return
 busy=true
 try{
  s=await request('',{...Object.fromEntries(new FormData(e.target)),mode:e.submitter?.value||'deck'})
  show(s.mode)
 }catch(err){alert(err.message)}finally{busy=false}
}
function feature(i){
 const m=s.list[i]
 return '<section class="feature">'+poster(m)+'<div><b>'+info(m)+'</b><h1>'+esc(m.name)+'</h1>'+tags(m)+'<p>'+esc(m.description)+'</p>'+btn('О фильме','detail('+i+')')+'</div></section>'
}
function progress(){
 const total=s.likes.length-1
 const done=s.likes.length-s.round.length
 return `<div class="steps" role="status">Сравнений выполнено: ${done} из ${total}
 <progress aria-label="Прогресс турнира" value="${done}" max="${total}"></progress></div>`
}
function show(p){
 modal.close();page=p;window.scrollTo(0,0)
 if(s&&!['home','quiz'].includes(p)){s.page=p;save()}
 $('nav').innerHTML=btn('Главная',"show('home')")+(s?btn('♥ '+s.likes.length,"show('likes')"):'')
 const back=btn('К фильмам','show(s.mode)'), again=btn('Новая сессия',"show('quiz')")
 if(p==='home')main.innerHTML=`<section class="hero"><div><b>КИНО НА ВЕЧЕР　/　01</b><h1>Листай.<br>Выбирай.<br><i>Смотри.</i></h1><p>От первого лайка до финальной дуэли. Выбери один фильм из тех, что тебе понравились.</p>${btn(s?'Продолжить →':'Подобрать фильм →',s?'show(s.page)':"show('quiz')",true)}${s?again:''}</div><div class="fan">${[2,5,1].map(i=>poster(backup[i])).join('')}</div></section>`
 if(p==='quiz')main.innerHTML=quiz()
 if(p==='deck'){
  if(s.i===s.list.length)main.innerHTML='<h1>Карточки закончились</h1>'+btn('Моя подборка',"show('likes')",true)+again
  else{
   main.innerHTML='<small>КАРТОЧКА　'+(s.i+1)+' / '+s.list.length+'</small>'+feature(s.i)+btn('← Пропустить','vote(false)')+btn('♥ Нравится →','vote(true)',true)
   drag($('.feature'),vote)
  }
 }
 if(p==='deck'&&s.i)main.insertAdjacentHTML('beforeend',btn('↶ Отменить свайп','undo()'))
 if(p==='grid'||p==='likes'){
  const liked=p==='likes', ids=liked?s.likes:s.list.map((_,i)=>i)
  main.innerHTML='<h1>'+(liked?'Моя подборка':'Каталог')+'</h1>'+(liked?back+(ids.length>1?btn(s.round?.length>1?'Продолжить турнир':'Начать турнир','tourney()',true):''):'')+
  (!ids.length?'<p>Здесь появятся твои лайки. Смахни карточку вправо.</p>':'')+
  '<div class="grid">'+ids.map(i=>'<article>'+poster(s.list[i])+'<strong>'+esc(s.list[i].name)+'</strong><p>'+info(s.list[i])+'</p>'+btn('Подробнее','detail('+i+')')+btn('Выбрать','win('+i+')',true)+(liked?btn('Убрать','removeLike('+i+')'):'')+'</article>').join('')+'</div>'
 }
 if(p==='battle'){
  main.innerHTML='<b>ОСТАЛОСЬ ФИЛЬМОВ　'+s.round.length+'</b><h1>Кто проходит дальше?</h1>'+progress()+'<div class="duel">'+s.round.slice(0,2).map((i,j)=>'<article>'+poster(s.list[i])+btn((j?'':'← ')+esc(s.list[i].name)+(j?' →':''),'pick('+j+')',true)+'<br>'+btn('Подробнее','detail('+i+')')+'</article>').join('')+'</div><small>Свайпни в сторону фаворита или нажми на название</small>'
  drag($('.duel'),r=>pick(+r))
 }
 if(p==='winner')main.innerHTML='<b>✦　ПОБЕДИТЕЛЬ　✦</b><h1>Фильм на вечер найден!</h1>'+(s.finalVote&&s.round?.length===1?progress():'')+feature(s.winner)+'<p>До первого выбора: '+s.seconds+' сек.　·　Лайков: '+s.likes.length+'</p>'+btn('Скачать CSV','csv()')+(s.likes.length>1?btn('Повторить турнир','tourney(true)'):'')+again
}
function undo(){change('undo',{},()=>show('deck'))}
function removeLike(i){change('remove',{movie:s.list[i].id},()=>show('likes'))}
function vote(right){
 if(s.i>=s.list.length)return
 change('swipe',{like:right},()=>{
  show('deck')
  if(right&&s.total%5===0)popup('<h1>♥ '+s.total+' лайков!</h1><p>В подборке сейчас '+s.likes.length+'. Выбираем?</p>'+btn('Моя подборка',"show('likes')",true)+(s.likes.length>1?btn('Турнир','tourney()'):'')+btn('Продолжить','modal.close()'))
 })
}
function tourney(reset=false){
 if(!reset&&s.round?.length>1)return show('battle')
 change('tournament',{},()=>show('battle'))
}
function pick(j){
 const i=s.round[j]
 change('vote',{movie:s.list[i].id},()=>{
  if(s.round.length===1){s.finalVote=true;s.winner=i;show('winner')}else show('battle')
 })
}
function win(i){change('select',{movie:s.list[i].id},()=>{s.finalVote=false;s.winner=i;show('winner')})}
function csv(){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\uFEFFmode;seconds;swipes;likes;winner_id\r\n'+[s.mode,s.seconds,s.i,s.likes.length,s.list[s.winner].id].join(';')]))
 a.download='CineMatch-'+s.id+'.csv';a.click()
}
function drag(el,action){
 let x=null
 el.classList.add('drag')
 el.onpointerdown=e=>{
  if(e.target.closest('button')||!e.isPrimary)return
  x=e.clientX;el.setPointerCapture(e.pointerId)
 }
 el.onpointermove=e=>{if(x!==null)el.style.transform='translateX('+(e.clientX-x)*.55+'px) rotate('+(e.clientX-x)/28+'deg)'}
 el.onpointercancel=()=>{x=null;el.style.transform=''}
 el.onpointerup=e=>{
  if(x===null)return
  const dx=e.clientX-x;el.onpointercancel()
  if(Math.abs(dx)>50)action(dx>0)
 }
}
window.onkeydown=e=>{
 if(modal.open||e.repeat||!['ArrowLeft','ArrowRight'].includes(e.key))return
 const right=e.key==='ArrowRight'
 if(page==='deck')vote(right)
 if(page==='battle')pick(+right)
}
async function init(){
 const saved=JSON.parse(localStorage.cm2||'null')
 if(saved){
  try{
   s=await request('/'+saved.id)
   s.page=saved.page
   s.finalVote=saved.finalVote
   if(saved.winner!=null)s.winner=saved.winner
   if(s.page==='battle'&&!(s.round?.length>1))s.page='likes'
  }catch{localStorage.removeItem('cm2')}
 }
 show(s?.page||'home')
 const data=await fetch('/api/movies').then(r=>r.json())
 $('footer').innerHTML=esc(data.source)+' · '+data.movies.length+' фильмов <a href="/analytics">Аналитика</a>'
}
init()
