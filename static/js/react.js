window.toast=function(msg){var box=document.querySelector('.toasts');if(!box){box=document.createElement('div');box.className='toasts';document.body.appendChild(box);}
  var t=document.createElement('div');t.className='toast';t.textContent=msg;box.appendChild(t);setTimeout(function(){t.style.opacity=0;setTimeout(function(){t.remove();},500);},2600);};
function moiCsrf(){var m=document.cookie.match(/csrftoken=([^;]+)/);return m?decodeURIComponent(m[1]):'';}
function moiReact(uid,kind){
  return fetch('/react/'+uid+'/',{method:'POST',credentials:'same-origin',
    headers:{'X-CSRFToken':moiCsrf(),'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'},body:'kind='+kind})
  .then(function(r){return r.json();})
  .then(function(d){if(d.status==='match')moiShowMatch(d.match);if(d.status==='limit')toast('No super-likes left today ⭐ — they refill tomorrow');return d;})
  .catch(function(){toast('Network problem, please try again');return {status:'error'};});
}
function moiPhoto(src,initial){return src?'<img src="'+src+'" alt="">':'<div class="mph">'+initial+'</div>';}
function moiShowMatch(m){
  var o=document.createElement('div');o.className='matchov';var c='';
  for(var i=0;i<22;i++){c+='<span style="left:'+(Math.random()*100)+'%;animation-delay:'+(Math.random()*2)+'s;font-size:'+(14+Math.random()*22)+'px">'+['♥','💗','✨','💕'][i%4]+'</span>';}
  o.innerHTML='<div class="confetti">'+c+'</div><div class="mbox"><div class="mscript">It\u2019s a match!</div><p>You and <b>'+m.name+'</b> liked each other</p>'+
   '<div class="mphotos"><div class="mp a">'+moiPhoto(m.me_photo,m.me_initial)+'</div><div class="mheart">♥</div><div class="mp b">'+moiPhoto(m.photo,m.initial)+'</div></div>'+
   '<a class="btn btn-light btn-lg" href="'+m.url+'">Say hello 💬</a><button class="btn btn-ghost-w" id="mKeep">Keep going</button></div>';
  document.body.appendChild(o);
  o.querySelector('#mKeep').onclick=function(){o.remove();if(window.moiAfterMatch)window.moiAfterMatch();};
}
// generic buttons: <button data-react="like|super|pass" data-uid="5" data-done="Liked" data-remove=".rcard">
document.addEventListener('click',function(e){
  var b=e.target.closest('[data-react]');if(!b||b.disabled)return;
  var uid=b.dataset.uid,kind=b.dataset.react;b.disabled=true;
  moiReact(uid,kind).then(function(d){
    if(d.status==='limit'||d.status==='error'){b.disabled=false;return;}
    if(b.dataset.remove){var el=b.closest(b.dataset.remove);if(el&&d.status!=='match')el.remove();if(d.status==='match'){window.moiAfterMatch=function(){if(el)el.remove();};}
      if(d.status==='ok'&&kind==='like')toast('Liked 💘');return;}
    if(b.dataset.done)b.textContent=b.dataset.done;
    var sib=b.parentNode.querySelectorAll('[data-react]');sib.forEach(function(s){s.disabled=true;});
    if(d.status==='match')window.moiAfterMatch=function(){location.reload();};
  });
});
