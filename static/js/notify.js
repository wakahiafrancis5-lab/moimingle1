(function(){
  window.NOTIF_PAGE=true;
  var list=document.getElementById('notes'),empty=document.getElementById('nempty'),tab=list.dataset.tab;
  Live.on('notification',function(e){
    if(tab==='likes'&&e.kind!=='like'&&e.kind!=='match')return;
    if(tab==='views'&&e.kind!=='view')return;
    var li=document.createElement('li');li.className='new';
    var icon={view:'👀',like:'💘',match:'🎉',message:'💬'}[e.kind]||'🔔';
    li.innerHTML='<a href="'+(e.url||'#')+'">'+(e.photo?'<img class="avatar md" src="'+e.photo+'" alt="">':'<div class="avatar md ph">'+(e.initial||'♥')+'</div>')+
      '<div class="ntext"><span></span><small class="muted">just now</small></div><i class="dot"></i></a>';
    li.querySelector('.ntext span').textContent=icon+' '+e.text;
    var first=list.querySelector('li:not(.ngroup)');
    if(!list.querySelector('.ngroup')){var g=document.createElement('li');g.className='ngroup';g.textContent='Today';list.insertBefore(g,list.firstChild);}
    list.insertBefore(li,list.querySelector('.ngroup').nextSibling);
    empty.hidden=true;Live.send({type:'notif_read'});
  });
  // desktop alerts opt-in
  var b=document.getElementById('enableDesk');
  if(b&&window.Notification&&Notification.permission==='default'){b.hidden=false;b.onclick=function(){Notification.requestPermission().then(function(p){if(p==='granted'){b.hidden=true;toast('Desktop alerts on ✅');}});};}
})();
