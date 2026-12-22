// auto-submit photo upload
(function(){var i=document.getElementById('photoInput');if(i)i.addEventListener('change',function(){if(i.files.length)document.getElementById('uploadForm').submit();});})();
// bio counter
(function(){var b=document.getElementById('id_bio'),c=document.getElementById('bioCount');if(!b||!c)return;function u(){c.textContent=b.value.length}b.addEventListener('input',u);u();})();
// gallery thumbs
document.querySelectorAll('.pv-thumbs img').forEach(function(t){t.addEventListener('click',function(){document.getElementById('bigPhoto').src=t.dataset.full;});});
