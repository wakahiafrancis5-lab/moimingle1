(function(){
  var root=document.getElementById('chat');if(!root)return;
  var uid=+root.dataset.uid,me=+root.dataset.me;window.CHAT_WITH=uid;
  document.body.classList.add('inchat');
  var list=document.getElementById('msgs'),input=document.getElementById('msgInput'),sendBtn=document.getElementById('sendBtn');
  var statusEl=document.getElementById('pStatus'),dot=document.getElementById('pDot'),typingEl=document.getElementById('typing');
  var seen={},lastDay=list.dataset.lastday||'',typingOn=false,typeTimer=null,hideTyping=null;
  [].forEach.call(list.querySelectorAll('.bub[data-id]'),function(b){seen[b.dataset.id]=1;});
  function scroll(){list.scrollTop=list.scrollHeight;}
  function today(){return new Date().toLocaleDateString('en-CA');}
  function hhmm(){var d=new Date();return ('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);}
  function sep(day){var s=document.createElement('div');s.className='dsep';s.textContent=day===today()?'Today':day;return s;}
  function tickHtml(m){return m.pending?'🕓':(m.read?'✓✓':'✓');}
  function bubble(m){
    var mine=m.from===me,el=document.createElement('div');
    el.className='bub '+(mine?'me':'them');if(m.id){el.dataset.id=m.id;}el.dataset.day=m.day;
    var t=document.createElement('div');t.className='btxt';t.textContent=m.body;
    var meta=document.createElement('div');meta.className='bmeta';
    meta.innerHTML='<span>'+m.time+'</span>'+(mine?'<i class="tick'+(m.read?' read':'')+'">'+tickHtml(m)+'</i>':'');
    el.appendChild(t);el.appendChild(meta);return el;}
  function addMsg(m){
    if(m.day!==lastDay){list.insertBefore(sep(m.day),typingEl);lastDay=m.day;}
    var el=bubble(m);list.insertBefore(el,typingEl);scroll();return el;}
  function setStatus(online,text){
    dot.classList.toggle('on',online);
    statusEl.textContent=online?'Online':(text||'Offline');statusEl.dataset.online=online?'1':'';}
  function sendRead(){if(document.visibilityState==='visible')Live.send({type:'read',to:uid});}
  function typing(on){if(typingOn===on)return;typingOn=on;Live.send({type:'typing',to:uid,on:on});}

  // ----- live events
  Live.on('message',function(e){
    if(e.from!==uid&&e.to!==uid)return;
    if(e.cid){var p=list.querySelector('[data-cid="'+e.cid+'"]');
      if(p){p.dataset.id=e.id;seen[e.id]=1;p.removeAttribute('data-cid');
        var tk=p.querySelector('.tick');if(tk){tk.textContent='✓';}p.querySelector('.bmeta span').textContent=e.time;return;}}
    if(seen[e.id])return;seen[e.id]=1;
    addMsg(e);
    if(e.from===uid){typingEl.hidden=true;sendRead();}
  });
  Live.on('typing',function(e){if(e.from!==uid)return;typingEl.hidden=!e.on;if(e.on){scroll();clearTimeout(hideTyping);hideTyping=setTimeout(function(){typingEl.hidden=true;},4000);}
    statusEl.textContent=e.on?'typing…':(statusEl.dataset.online?'Online':statusEl.dataset.last||'Offline');});
  Live.on('read',function(e){if(e.by!==uid)return;
    list.querySelectorAll('.bub.me .tick').forEach(function(t){t.textContent='✓✓';t.classList.add('read');});});
  Live.on('presence',function(e){if(e.user!==uid)return;statusEl.dataset.last='Last seen just now';setStatus(e.online,'Last seen just now');});
  Live.on('online_list',function(e){setStatus(e.ids.indexOf(uid)>=0,statusEl.dataset.last);});
  Live.on('open',function(){root.classList.remove('offline');sendRead();});
  Live.on('close',function(){root.classList.add('offline');});

  // ----- sending
  function send(text){
    text=(text||input.value).trim();if(!text)return;
    var cid='c'+Date.now()+Math.random().toString(36).slice(2,6);
    var el=addMsg({from:me,body:text,time:hhmm(),day:today(),pending:true});el.dataset.cid=cid;
    input.value='';grow();typing(false);document.getElementById('ice')&&(document.getElementById('ice').remove());
    if(!Live.send({type:'send',to:uid,body:text,cid:cid})){
      fetch('/chat/'+uid+'/send/',{method:'POST',credentials:'same-origin',headers:{'X-CSRFToken':moiCsrf(),'Content-Type':'application/json'},body:JSON.stringify({body:text})})
      .then(function(r){return r.json();}).then(function(d){
        if(d.ok){el.dataset.id=d.msg.id;seen[d.msg.id]=1;el.removeAttribute('data-cid');el.querySelector('.tick').textContent='✓';}
        else{el.classList.add('failed');}}).catch(function(){el.classList.add('failed');});}
  }
  sendBtn.onclick=function(){send();input.focus();};
  input.addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}});
  function grow(){input.style.height='auto';input.style.height=Math.min(input.scrollHeight,120)+'px';}
  input.addEventListener('input',function(){grow();typing(true);clearTimeout(typeTimer);typeTimer=setTimeout(function(){typing(false);},2500);});
  document.addEventListener('visibilitychange',function(){if(document.visibilityState==='visible')sendRead();});

  // ----- icebreakers + emojis
  document.querySelectorAll('.ice-chip').forEach(function(c){c.onclick=function(){send(c.dataset.t);};});
  var em=document.getElementById('emojis');
  document.getElementById('emojiBtn').onclick=function(){em.hidden=!em.hidden;};
  em.querySelectorAll('button').forEach(function(b){b.onclick=function(){input.value+=b.textContent;input.focus();grow();};});

  // ----- older messages
  var more=document.getElementById('moreBtn');
  if(more)more.onclick=function(){
    var first=list.querySelector('.bub[data-id]');if(!first)return;
    fetch('/chat/'+uid+'/history/?before='+first.dataset.id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(d){
      var h=list.scrollHeight,prev='';var anchor=more.nextSibling;
      d.messages.forEach(function(m){if(seen[m.id])return;seen[m.id]=1;
        if(m.day!==prev){var s=sep(m.day);list.insertBefore(s,anchor);prev=m.day;}list.insertBefore(bubble(m),anchor);});
      if(!d.more)more.remove();list.scrollTop=list.scrollHeight-h;});};

  scroll();sendRead();
})();
