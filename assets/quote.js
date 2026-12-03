/* Business quote request: builds a structured WhatsApp message. No server, nothing is stored except the
   chosen equipment list (localStorage "rw_quote") so "Add to quote" buttons can pre-fill this page. */
(function(){
'use strict';
var form=document.getElementById('quoteForm'); if(!form||!window.CATALOG) return;
var LANG=document.documentElement.lang==='en'?'en':'ar';
var ITEMS=window.CATALOG.items, CATS=window.CATALOG.categories, BYSLUG={};
ITEMS.forEach(function(i){BYSLUG[i.slug]=i;});
var WA=form.dataset.wa, EMAIL=form.dataset.email||'';
var KEY='rw_quote';
var T={
ar:{req:'هذا الحقل مطلوب.',phone:'أدخل رقم جوال سعودي صحيح، مثل 0569146444.',region:'اختر المنطقة.',
  startReq:'اختر تاريخ بدء الإيجار.',startPast:'تاريخ البدء لا يمكن أن يكون في الماضي.',
  days:'أدخل مدة بالأيام من 1 إلى 3650.',equip:'أضف معدة واحدة على الأقل من القائمة.',
  fix:'راجع الحقول المظللة ثم أعد المحاولة.',
  add:'إضافة',added:'مضافة',remove:'إزالة',more:'زيادة الكمية',less:'إنقاص الكمية',qty:'الكمية',
  noMatch:'لا توجد معدة بهذا الاسم.',hintPick:'اكتب اسم المعدة أو اختر قسماً لعرض المعدات.',
  head:'طلب عرض سعر (شركات) — رقم واحد | تأجير المعدات الصناعية',
  company:'الشركة',contact:'المسؤول',phone2:'الجوال',region2:'المنطقة',location:'موقع المشروع',start:'تاريخ البدء',
  duration:'المدة',equip2:'المعدات المطلوبة',vat:'فاتورة ضريبية',yes:'نعم',no:'لا',notes:'ملاحظات',
  d1:'يوم واحد',d2:'يومان',d3:'{n} أيام',dn:'{n} يوم',
  sent:'تم فتح واتساب. أرسل الرسالة ليصلنا الطلب.',copied:'تم نسخ الطلب. الصقه في واتساب أو البريد.',copyFail:'تعذّر النسخ تلقائياً. حدّد النص وانسخه يدوياً.',
  mailSub:'طلب عرض سعر — {c}'},
en:{req:'This field is required.',phone:'Enter a valid Saudi mobile number, e.g. 0569146444.',region:'Choose a region.',
  startReq:'Choose the rental start date.',startPast:'The start date cannot be in the past.',
  days:'Enter a duration in days from 1 to 3650.',equip:'Add at least one item of equipment.',
  fix:'Please check the highlighted fields and try again.',
  add:'Add',added:'Added',remove:'Remove',more:'Increase quantity',less:'Decrease quantity',qty:'Quantity',
  noMatch:'No equipment matched that search.',hintPick:'Type an equipment name or choose a category to list equipment.',
  head:'Quote request (business) — Raqam Wahed | Industrial Equipment Rental',
  company:'Company',contact:'Contact person',phone2:'Mobile',region2:'Region',location:'Project location',start:'Start date',
  duration:'Duration',equip2:'Equipment needed',vat:'VAT invoice needed',yes:'Yes',no:'No',notes:'Notes',
  d1:'1 day',d2:'2 days',d3:'{n} days',dn:'{n} days',
  sent:'WhatsApp opened. Send the message so the request reaches us.',copied:'Request copied. Paste it into WhatsApp or email.',copyFail:'Could not copy automatically. Select the text and copy it manually.',
  mailSub:'Quote request — {c}'}
};
function t(k,v){var s=(T[LANG]&&T[LANG][k])||T.ar[k]||k; if(v)Object.keys(v).forEach(function(x){s=s.replace('{'+x+'}',v[x]);}); return s;}
function $(s,r){return (r||document).querySelector(s);}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function nameOf(i){return LANG==='en'?(i.nameEn||i.name):i.name;}
function catOf(i){return LANG==='en'?(i.catEn||i.cat):i.cat;}
function latin(s){return String(s).replace(/[\u0660-\u0669]/g,function(c){return c.charCodeAt(0)-0x660;}).replace(/[\u06F0-\u06F9]/g,function(c){return c.charCodeAt(0)-0x6F0;});}
function norm(s){return String(s).toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/ؤ/g,'و').replace(/ئ/g,'ي');}
var today=new Date(Date.now()+3*3600*1000).toISOString().slice(0,10); // Asia/Riyadh date

/* ---- selection (persisted on this device only) ---- */
var sel=[];
try{var raw=JSON.parse(localStorage.getItem(KEY)||'[]'); if(Array.isArray(raw)) raw.forEach(function(r){
  if(r&&BYSLUG[r.s]&&!sel.some(function(x){return x.s===r.s;})) sel.push({s:r.s,q:Math.max(1,Math.min(999,parseInt(r.q,10)||1))});});}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(sel));}catch(e){}}

var elSel=$('#qSel'), elNone=$('#qNone'), elRes=$('#qResults'), elClear=$('#qClear');
function renderSel(){
  elSel.innerHTML=sel.map(function(x){var i=BYSLUG[x.s];
    return '<li data-s="'+esc(x.s)+'"><span class="sn">'+esc(nameOf(i))+'<small>'+esc(catOf(i))+'</small></span>'+
      '<span class="qty"><button type="button" data-a="dec" aria-label="'+t('less')+'">−</button>'+
      '<input type="number" inputmode="numeric" min="1" max="999" value="'+x.q+'" aria-label="'+t('qty')+': '+esc(nameOf(i))+'">'+
      '<button type="button" data-a="inc" aria-label="'+t('more')+'">+</button></span>'+
      '<button type="button" class="rm" data-a="rm" aria-label="'+t('remove')+': '+esc(nameOf(i))+'">✕</button></li>';}).join('');
  elNone.hidden=sel.length>0; elClear.hidden=!sel.length;
  if(sel.length) hideErr('qEquip');
  renderRes(); refresh();
}
elSel.addEventListener('click',function(e){
  var b=e.target.closest('[data-a]'); if(!b) return; var li=b.closest('li'), x=sel.filter(function(y){return y.s===li.dataset.s;})[0]; if(!x) return;
  var a=b.dataset.a;
  if(a==='inc') x.q=Math.min(999,x.q+1); else if(a==='dec') x.q=Math.max(1,x.q-1);
  else if(a==='rm') sel=sel.filter(function(y){return y!==x;});
  save(); renderSel();
  var nf=$('li[data-s="'+(x?x.s:'')+'"] input',elSel); if(nf&&a!=='rm') { nf.focus(); }
});
elSel.addEventListener('change',function(e){
  if(e.target.tagName!=='INPUT') return; var li=e.target.closest('li'), x=sel.filter(function(y){return y.s===li.dataset.s;})[0]; if(!x) return;
  x.q=Math.max(1,Math.min(999,parseInt(latin(e.target.value),10)||1)); e.target.value=x.q; save(); refresh();
});
elClear.addEventListener('click',function(){sel=[];save();renderSel();$('#qSearch').focus();});

/* ---- picker ---- */
function renderRes(){
  var q=norm($('#qSearch').value.trim()), c=$('#qCat').value;
  if(!q&&!c){elRes.innerHTML='<li class="qr-hint">'+t('hintPick')+'</li>';return;}
  var r=ITEMS.filter(function(i){ if(c&&i.cat!==c) return false; if(!q) return true;
    return norm([i.name,i.nameEn,i.cat,i.catEn].join(' ')).indexOf(q)>-1;}).slice(0,40);
  if(!r.length){elRes.innerHTML='<li class="qr-hint">'+t('noMatch')+'</li>';return;}
  elRes.innerHTML=r.map(function(i){var has=sel.some(function(x){return x.s===i.slug;});
    return '<li><span class="sn">'+esc(nameOf(i))+'<small>'+esc(catOf(i))+'</small></span><button type="button" class="btn btn-sm '+(has?'btn-ghost':'btn-primary')+'" data-add="'+esc(i.slug)+'"'+(has?' aria-pressed="true"':'')+'>'+(has?'✓ '+t('added'):'+ '+t('add'))+'</button></li>';}).join('');
}
elRes.addEventListener('click',function(e){
  var b=e.target.closest('[data-add]'); if(!b) return; var s=b.dataset.add;
  if(!sel.some(function(x){return x.s===s;})){sel.push({s:s,q:1}); save(); renderSel();}
});
var rt; $('#qSearch').addEventListener('input',function(){clearTimeout(rt);rt=setTimeout(renderRes,100);});
$('#qCat').addEventListener('change',renderRes);

/* ---- fields / validation ---- */
var F={company:$('#qCompany'),contact:$('#qContact'),phone:$('#qPhone'),region:$('#qRegion'),location:$('#qLocation'),start:$('#qStart'),days:$('#qDays'),notes:$('#qNotes'),vat:$('#qVat')};
F.start.min=today;
function showErr(id,msg){var e=$('#err-'+id); if(!e) return; e.textContent=msg; e.hidden=false; var f=$('#'+id); if(f){f.setAttribute('aria-invalid','true');f.setAttribute('aria-describedby','err-'+id);}}
function hideErr(id){var e=$('#err-'+id); if(e){e.hidden=true;e.textContent='';} var f=$('#'+id); if(f){f.removeAttribute('aria-invalid');}}
function phoneNorm(v){
  var d=latin(v).replace(/[\s\-().]/g,'');
  var m=d.match(/^(?:\+|00)?966(\d{8,9})$/); if(m) d='0'+m[1];
  else if(/^5\d{8}$/.test(d)) d='0'+d;
  return d;
}
function phoneOk(d){return /^05\d{8}$/.test(d)||/^01[1-7]\d{7}$/.test(d);}
function validate(){
  var bad=[];
  function need(id,v,msg){ if(!String(v).trim()){showErr(id,msg||t('req'));bad.push(id);return false;} hideErr(id);return true;}
  need('qCompany',F.company.value); need('qContact',F.contact.value);
  if(need('qPhone',F.phone.value)){ if(!phoneOk(phoneNorm(F.phone.value))){showErr('qPhone',t('phone'));bad.push('qPhone');} }
  if(!F.region.value){showErr('qRegion',t('region'));bad.push('qRegion');} else hideErr('qRegion');
  need('qLocation',F.location.value);
  if(!F.start.value){showErr('qStart',t('startReq'));bad.push('qStart');}
  else if(F.start.value<today){showErr('qStart',t('startPast'));bad.push('qStart');} else hideErr('qStart');
  var n=parseInt(latin(F.days.value),10);
  if(!(n>=1&&n<=3650)||!/^\d+$/.test(latin(F.days.value).trim())){showErr('qDays',t('days'));bad.push('qDays');} else hideErr('qDays');
  if(!sel.length){showErr('qEquip',t('equip'));bad.push('qEquip');} else hideErr('qEquip');
  return bad;
}
form.addEventListener('input',function(e){ if(e.target.id&&e.target.id.indexOf('q')===0) hideErr(e.target.id); refresh(); });
form.addEventListener('change',refresh);

/* ---- message ---- */
function dayWord(n){ if(n===1) return t('d1'); if(n===2) return t('d2'); if(LANG==='ar'&&n>=3&&n<=10) return t('d3',{n:n}); return t('dn',{n:n}); }
function regionLabel(){var o=F.region.options[F.region.selectedIndex]; return o&&o.value?o.textContent:'';}
function message(){
  var n=parseInt(latin(F.days.value),10), L=[t('head'),''];
  function line(k,v){L.push(t(k)+': '+(String(v).trim()||'—'));}
  line('company',F.company.value); line('contact',F.contact.value); line('phone2',phoneNorm(F.phone.value));
  line('region2',regionLabel()); line('location',F.location.value); line('start',F.start.value);
  line('duration',n>=1?dayWord(n):'');
  L.push(t('equip2')+':');
  if(sel.length) sel.forEach(function(x,ix){L.push((ix+1)+'. '+nameOf(BYSLUG[x.s])+' × '+x.q);}); else L.push('—');
  L.push(t('vat')+': '+(F.vat.checked?t('yes'):t('no')));
  if(F.notes.value.trim()) L.push(t('notes')+': '+F.notes.value.trim());
  return L.join('\n');
}
var send=$('#qSend'), mail=$('#qMail');
function refresh(){
  var m=message();
  send.href='https://wa.me/'+WA+'?text='+encodeURIComponent(m);
  if(mail) mail.href='mailto:'+EMAIL+'?subject='+encodeURIComponent(t('mailSub',{c:F.company.value.trim()||'—'}))+'&body='+encodeURIComponent(m);
}
var st=$('#qStatus');
function gate(e,ok){
  var bad=validate();
  if(bad.length){ if(e) e.preventDefault(); st.textContent=t('fix'); st.className='q-status bad'; var f=$('#'+bad[0]); if(f&&f.focus&&bad[0]!=='qEquip') f.focus(); else $('#qSearch').focus(); return false; }
  refresh(); st.className='q-status ok'; st.textContent=ok; return true;
}
send.addEventListener('click',function(e){gate(e,t('sent'));});
if(mail) mail.addEventListener('click',function(e){gate(e,'');});
$('#qCopy').addEventListener('click',function(e){
  if(!gate(e,'')) return;
  var m=message();
  function ok(){st.className='q-status ok'; st.textContent=t('copied');}
  function fb(){var ta=document.createElement('textarea'); ta.value=m; ta.style.cssText='position:fixed;opacity:0'; document.body.appendChild(ta); ta.select();
    var done=false; try{done=document.execCommand('copy');}catch(x){} ta.remove(); if(done) ok(); else {st.className='q-status bad'; st.textContent=t('copyFail');}}
  if(navigator.clipboard&&navigator.clipboard.writeText) navigator.clipboard.writeText(m).then(ok).catch(fb); else fb();
});
form.addEventListener('submit',function(e){e.preventDefault();});

renderSel();
})();
