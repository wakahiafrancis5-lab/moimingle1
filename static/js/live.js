// One shared WebSocket for every page (chat, typing, read receipts, presence; notifications arrive in Stage 6)
(function(){
  var body=document.body;if(!body.dataset.auth)return;
  var handlers={},ws=null,open=false,retry=0,ME=+body.dataset.uid;
  window.Live={ME:ME,on:function(t,f){(handlers[t]=handlers[t]||[]).push(f);},
    send:function(o){if(open){ws.send(JSON.stringify(o));return true;}return false;},isOpen:function(){return open;}};
  function emit(t,d){(handlers[t]||[]).forEach(function(f){try{f(d);}catch(e){console.error(e);}});}
  function connect(){
    var url=(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws/live/';
    try{ws=new WebSocket(url);}catch(e){return;}
    ws.onopen=function(){open=true;retry=0;emit('open',{});};
    ws.onmessage=function(e){var d;try{d=JSON.parse(e.data);}catch(x){return;}emit(d.type,d);};
    ws.onclose=function(){open=false;emit('close',{});setTimeout(connect,Math.min(1000*Math.pow(2,retry++),15000));};
    ws.onerror=function(){try{ws.close();}catch(x){}};
  }
  connect();
  setInterval(function(){Live.send({type:'ping'});},45000);

  function setBadge(n){document.querySelectorAll('.js-msgnum').forEach(function(el){el.textContent=n;});document.querySelectorAll('.js-msgbadge').forEach(function(el){el.textContent=n;el.hidden=!n;});}
  Live.on('unread',function(e){setBadge(e.count);});
  function setNotif(n){document.querySelectorAll('.js-notifbadge').forEach(function(el){el.textContent=n;el.hidden=!n;});document.querySelectorAll('.js-notifnum').forEach(function(el){el.textContent=n;});}
  function bumpLikes(){document.querySelectorAll('.js-likesbadge').forEach(function(el){el.textContent=(+el.textContent||0)+1;el.hidden=false;});document.querySelectorAll('.js-likesnum').forEach(function(el){el.textContent=(+el.textContent||0)+1;});}
  Live.on('banned',function(){location.href='/login/';});
  Live.on('notif_unread',function(e){setNotif(e.count);});
  function desk(title,body,url){try{if(window.Notification&&Notification.permission==='granted'&&document.hidden){var n=new Notification(title,{body:body});n.onclick=function(){window.focus();location.href=url;};}}catch(x){}}
  function ntoast(e){var box=document.querySelector('.toasts');if(!box){box=document.createElement('div');box.className='toasts';document.body.appendChild(box);}
    var a=document.createElement('a');a.className='ntoast';a.href=e.url||'/notifications/';
    a.innerHTML=(e.photo?'<img src="'+e.photo+'" alt="">':'<span class="nph">'+(e.initial||'♥')+'</span>')+'<span class="nt"></span>';
    a.querySelector('.nt').textContent=e.text;box.appendChild(a);
    setTimeout(function(){a.style.opacity=0;setTimeout(function(){a.remove();},500);},5500);}
  Live.on('notification',function(e){
    setNotif(e.count);if(e.kind==='like')bumpLikes();
    if(window.NOTIF_PAGE)return;            // the notifications page inserts it itself
    ntoast(e);desk('MoiMingle',e.text,e.url||'/notifications/');
  });
  function toastLink(text,url){var box=document.querySelector('.toasts');if(!box){box=document.createElement('div');box.className='toasts';document.body.appendChild(box);}
    var a=document.createElement('a');a.className='toast';a.href=url;a.style.color='#fff';a.textContent=text;box.appendChild(a);
    setTimeout(function(){a.style.opacity=0;setTimeout(function(){a.remove();},500);},4500);}
  Live.on('message',function(e){
    if(e.unread!==undefined&&e.unread!==null)setBadge(e.unread);
    if(e.to===ME&&window.CHAT_WITH!==e.from){
      toastLink('💬 '+(e.name||'New message')+': '+(e.body.length>50?e.body.slice(0,50)+'…':e.body),'/chat/'+e.from+'/');
      desk('💬 '+(e.name||'New message'),e.body,'/chat/'+e.from+'/');}
  });
})();
