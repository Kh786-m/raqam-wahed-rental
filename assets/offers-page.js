/* Offers page: shows only offers that are active and inside their date range (Asia/Riyadh date). */
(function(){
'use strict';
var list=document.getElementById('offersList'), empty=document.getElementById('offersEmpty');
if(!list||!window.__rw||!window.CATALOG) return;
var LANG=document.documentElement.lang==='en'?'en':'ar';
var ROOT=(document.body.dataset.root||'./'); if(!/\/$/.test(ROOT)) ROOT+='/';
var BYSLUG={}; window.CATALOG.items.forEach(function(i){BYSLUG[i.slug]=i;});
var T={ar:{pct:'خصم {n}٪',price:'السعر {n} ر.س / اليوم',vat:'غير شامل ضريبة القيمة المضافة 15٪',until:'ساري حتى {d}',from:'من {a} حتى {b}',
  items:'المعدات المشمولة',order:'اطلب هذا العرض',quote:'أضف لطلب عرض سعر',hello:'مرحباً، أرغب بالاستفادة من العرض: {t}',valid:'(ساري حتى {d})',eq:'المعدات: '},
 en:{pct:'{n}% off',price:'Price {n} SAR / day',vat:'Excludes 15% VAT',until:'Valid until {d}',from:'From {a} to {b}',
  items:'Equipment included',order:'Request this offer',quote:'Add to quote',hello:'Hello, I would like to use this offer: {t}',valid:'(valid until {d})',eq:'Equipment: '}};
function t(k,v){var s=T[LANG][k]; if(v)Object.keys(v).forEach(function(x){s=s.replace('{'+x+'}',v[x]);}); return s;}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function fd(iso){var d=new Date(iso+'T12:00:00Z'); try{return d.toLocaleDateString(LANG==='ar'?'ar-u-ca-gregory-nu-latn':'en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});}catch(e){return iso;}}
function fmt(n){return Number(n).toLocaleString('en-US',{maximumFractionDigits:2});}
var act=window.__rw.activeOffers();
if(!act.length){empty.hidden=false; list.hidden=true; return;}
list.innerHTML=act.map(function(o){
  var title=(o.title&&(o.title[LANG]||o.title.ar))||'', desc=(o.description&&(o.description[LANG]||o.description.ar))||'';
  var badge=o.discountPercent!=null?t('pct',{n:fmt(o.discountPercent)}):t('price',{n:fmt(o.price)});
  var valid=o.start?t('from',{a:fd(o.start),b:fd(o.end)}):t('until',{d:fd(o.end)});
  var its=(o.items||[]).filter(function(s){return BYSLUG[s];}).map(function(s){var i=BYSLUG[s];
    return '<li><a href="'+ROOT+(LANG==='en'?'en/':'')+'item/'+esc(s)+'.html">'+esc(LANG==='en'?(i.nameEn||i.name):i.name)+'</a></li>';}).join('');
  var names=(o.items||[]).filter(function(s){return BYSLUG[s];}).map(function(s){return LANG==='en'?(BYSLUG[s].nameEn||BYSLUG[s].name):BYSLUG[s].name;});
  var msg=t('hello',{t:title})+' '+t('valid',{d:fd(o.end)})+(names.length?'\n'+t('eq')+names.join('، '):'');
  return '<article class="offer" data-offer="'+esc(o.id)+'"><div class="offer-b"><span class="offer-badge">'+esc(badge)+'</span>'+
    '<h2>'+esc(title)+'</h2>'+(desc?'<p>'+esc(desc)+'</p>':'')+
    (o.price!=null?'<p class="vat-note">'+t('vat')+'</p>':'')+
    '<p class="offer-valid">'+esc(valid)+'</p>'+
    (its?'<h3>'+t('items')+'</h3><ul class="offer-items">'+its+'</ul>':'')+
    '<a class="btn btn-wa" target="_blank" rel="noopener" href="https://wa.me/966569146444?text='+encodeURIComponent(msg)+'">'+t('order')+'</a></div></article>';
}).join('');
})();
