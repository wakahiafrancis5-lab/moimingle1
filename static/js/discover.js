(function(){var t=document.getElementById('fToggle'),p=document.getElementById('fpanel');if(t&&p)t.onclick=function(){p.hidden=!p.hidden;};})();
document.querySelectorAll('[data-soon]').forEach(function(b){b.addEventListener('click',function(){toast(b.dataset.soon);});});

// view toggle (swipe / grid)
(function(){var seg=document.getElementById('viewSeg');if(!seg)return;
  var deckV=document.getElementById('deckView'),gridV=document.getElementById('gridView');
  function set(v){seg.querySelectorAll('button').forEach(function(b){b.classList.toggle('on',b.dataset.v===v);});
    if(deckV)deckV.hidden=v!=='deck';if(gridV)gridV.hidden=v!=='grid';try{localStorage.discView=v;}catch(e){}}
  seg.querySelectorAll('button').forEach(function(b){b.onclick=function(){set(b.dataset.v);};});
  var v='deck';try{v=localStorage.discView||'deck';}catch(e){}set(v);})();

// swipe deck
(function(){
  var deck=document.getElementById('deck');if(!deck)return;
  var cards=[].slice.call(deck.querySelectorAll('.scard'));
  var superEl=document.getElementById('superLeft');
  function stamp(dx,t){var k=Math.min(Math.abs(dx)/110,1);t.querySelector('.nope').style.opacity=dx<0?k:0;t.querySelector('.like').style.opacity=dx>0?k:0;}
  function layout(){cards.forEach(function(c,i){
      if(i>2){c.style.display='none';return;}
      c.style.display='';c.style.zIndex=100-i;c.style.opacity=1;c.style.transition='transform .3s,opacity .3s';
      c.style.transform='scale('+(1-i*0.05)+') translateY('+(i*14)+'px)';stamp(0,c);});
    deck.classList.toggle('done',cards.length===0);
    ['btnSkip','btnView','btnLike','btnSuper'].forEach(function(id){var b=document.getElementById(id);if(b)b.disabled=cards.length===0;});}
  function fly(tx,ty,rot){var t=cards.shift();t.style.transition='transform .35s,opacity .35s';
    t.style.transform='translate('+tx+'px,'+ty+'px) rotate('+rot+'deg)';t.style.opacity=0;
    setTimeout(function(){t.remove();layout();},320);}
  function snap(t){t.style.transition='transform .3s';t.style.transform='scale(1)';stamp(0,t);}
  function act(kind){var t=cards[0];if(!t)return;
    moiReact(t.dataset.uid,kind).then(function(d){
      if(d.status==='limit'||d.status==='error'){snap(t);return;}
      if(superEl&&d.supers_left!==undefined)superEl.textContent=d.supers_left;
      if(cards[0]!==t)return;
      if(kind==='pass')fly(-600,0,-25);else if(kind==='super')fly(0,-700,0);else fly(600,0,25);});}
  var start=null,dx=0,moved=false;
  deck.addEventListener('pointerdown',function(e){var t=cards[0];if(!t||!t.contains(e.target))return;
    start={x:e.clientX,y:e.clientY};moved=false;dx=0;t.style.transition='none';try{t.setPointerCapture(e.pointerId);}catch(x){}});
  deck.addEventListener('pointermove',function(e){if(!start)return;var t=cards[0];dx=e.clientX-start.x;var dy=e.clientY-start.y;
    if(Math.abs(dx)>6||Math.abs(dy)>6)moved=true;
    t.style.transform='translate('+dx+'px,'+(dy*0.25)+'px) rotate('+(dx/18)+'deg)';stamp(dx,t);});
  function end(){if(!start)return;var t=cards[0];start=null;
    if(!moved){location.href=t.dataset.url;return;}
    if(dx<-110)act('pass');else if(dx>110)act('like');else snap(t);dx=0;}
  deck.addEventListener('pointerup',end);deck.addEventListener('pointercancel',end);
  document.getElementById('btnSkip').onclick=function(){act('pass');};
  document.getElementById('btnLike').onclick=function(){act('like');};
  document.getElementById('btnSuper').onclick=function(){act('super');};
  document.getElementById('btnView').onclick=function(){if(cards[0])location.href=cards[0].dataset.url;};
  document.addEventListener('keydown',function(e){var dv=document.getElementById('deckView');if(dv&&dv.hidden)return;
    if(e.key==='ArrowLeft')act('pass');else if(e.key==='ArrowRight')act('like');else if(e.key==='ArrowUp')act('super');});
  layout();
})();
