(function(){
'use strict';
var WA='966569146444', DELIVERY=100, OPRATE=0.5, VAT_RATE=0.15;
var LANG=document.documentElement.lang==='en'?'en':'ar';
var ROOT=(document.body&&document.body.dataset.root)||'./';
if(!/\/$/.test(ROOT)) ROOT+='/';
var ASSET=(document.body&&document.body.dataset.asset)||(ROOT+'assets/');
if(!/\/$/.test(ASSET)) ASSET+='/';
var DATA=window.CATALOG, ITEMS=DATA.items, CATS=DATA.categories;
var BYID={}, BYSLUG={};
ITEMS.forEach(function(i){BYID[i.id]=i; BYSLUG[i.slug]=i;});
var $=function(s,r){return (r||document).querySelector(s);};
var I={
ar:{
  all:'الكل', allEquip:'كل المعدات', equipWord:'معدة', currency:'ر.س', perDay:'ر.س / اليوم', perDayShort:'ر.س/يوم',
  priceOnReq:'السعر حسب الطلب', calcOrder:'احسب واطلب', addCart:'أضف للسلة', askPrice:'اسأل عن السعر',
  askPriceWa:'اسأل عن السعر عبر واتساب', orderWa:'اطلب عبر واتساب',
  from:'من تاريخ', to:'إلى تاريخ', name:'الاسم', loc:'الموقع / الحي', namePh:'اسمك', locPh:'مثال: المدينة والحي',
  noStore:'لا نحفظ بياناتك في الموقع — تُرسل فقط ضمن رسالة واتساب.',
  delivery:'توصيل داخل تبوك (+'+DELIVERY+' ر.س) — خارجها حسب الاتفاق', deliveryCart:'توصيل داخل تبوك (+'+DELIVERY+' ر.س للطلب) — خارجها حسب الاتفاق',
  deliveryLine:'توصيل داخل تبوك', operator:'مشغّل معدة (+50% من الإيجار)', operatorShort:'مع مشغّل',
  operatorFee:'مشغّل (+50%)', total:'الإجمالي التقديري', rent:'الإيجار', rentN:'إيجار {n} معدات',
  vatNote:'الأسعار غير شاملة ضريبة القيمة المضافة 15٪', subtotal:'الإجمالي قبل الضريبة',
  vatLine:'ضريبة القيمة المضافة 15٪', totalIncl:'الإجمالي شامل الضريبة',
  dateNeed:'اختر تاريخ البداية والنهاية.', datePast:'تاريخ البداية لا يمكن أن يكون في الماضي.',
  dateOrder:'تاريخ النهاية يجب أن يكون بعد البداية أو نفس اليوم.',
  inCart:'المعدة موجودة في السلة', added:'أُضيفت إلى السلة', cartTitle:'سلة الطلب',
  cartEmpty:'السلة فارغة. أضف معدات من القائمة ثم أرسل الطلب عبر واتساب.', browse:'تصفّح المعدات',
  clearCart:'تفريغ السلة', remove:'إزالة', close:'إغلاق',
  crewHint:'هذه الخدمة (معدة + عامل) تُسعَّر حسب الموقع والمدة. اسألنا عبر واتساب للحصول على عرض سعر.',
  emptySearch:'ما لقينا معدة بهذا الاسم.', emptyWa:'مرحباً، أبحث عن معدة: {q} — هل تتوفر لديكم؟',
  waHello:'مرحباً، أرغب بطلب تأجير من «رقم واحد | تأجير المعدات الصناعية»:',
  waFrom:'من: ', waTo:'  إلى: ', waDeliv:'التوصيل للموقع: ', yes:'نعم (داخل تبوك +'+DELIVERY+' ر.س، وخارجها حسب الاتفاق)', no:'لا',
  waOp:'أجرة المشغّل: ', waSub:'الإجمالي قبل الضريبة: ', waVat:'ضريبة القيمة المضافة 15٪: ',
  waTotal:'الإجمالي شامل الضريبة: ', waName:'الاسم: ', waLoc:'الموقع: ',
  waInquiry:'مرحباً، أرغب بالاستفسار عن سعر وتوفّر: {name} (قسم: {cat})',
  share:'شارك', shareCopy:'نسخ الرابط', shareWa:'مشاركة عبر واتساب', shareCopied:'تم نسخ الرابط',
  shareFail:'ما قدرنا ننسخ الرابط', shareText:'{name} — للإيجار في السعودية من رقم واحد لتأجير المعدات الصناعية',
  detailsOf:'تفاصيل ', back:'العودة إلى المعدات', related:'معدات مشابهة',
  day1:'يوم واحد', day2:'يومان', days3:'{n} أيام', daysN:'{n} يوم',
  withOp:' (مع مشغّل)',
  offerPct:'خصم {n}٪', offerSpecial:'عرض خاص', offerNote:'عرض ساري: ', seeOffers:'التفاصيل',
  addQuote:'أضف لطلب عرض سعر (شركات)', quoteAdded:'أُضيفت إلى طلب عرض السعر', quoteHas:'المعدة موجودة في طلب عرض السعر', openQuote:'فتح الطلب'
},
en:{
  all:'All', allEquip:'All equipment', equipWord:'items', currency:'SAR', perDay:'SAR / day', perDayShort:'SAR/day',
  priceOnReq:'Price on request', calcOrder:'Calculate & order', addCart:'Add to cart', askPrice:'Ask for a price',
  askPriceWa:'Ask for a price on WhatsApp', orderWa:'Order via WhatsApp',
  from:'From', to:'To', name:'Name', loc:'Location / district', namePh:'Your name', locPh:'e.g. city and district',
  noStore:'We do not store your details on this site — they are sent only in the WhatsApp message.',
  delivery:'Delivery within Tabuk (+'+DELIVERY+' SAR) — outside Tabuk by agreement', deliveryCart:'Delivery within Tabuk (+'+DELIVERY+' SAR per order) — outside Tabuk by agreement',
  deliveryLine:'Delivery within Tabuk', operator:'Equipment operator (+50% of rental)', operatorShort:'With operator',
  operatorFee:'Operator (+50%)', total:'Estimated total', rent:'Rental', rentN:'Rental of {n} items',
  vatNote:'Prices exclude 15% VAT', subtotal:'Subtotal (excl. VAT)',
  vatLine:'VAT 15%', totalIncl:'Total incl. VAT',
  dateNeed:'Choose a start and end date.', datePast:'The start date cannot be in the past.',
  dateOrder:'The end date must be on or after the start date.',
  inCart:'This item is already in the cart', added:'Added to cart', cartTitle:'Order cart',
  cartEmpty:'Your cart is empty. Add equipment from the list, then send the order on WhatsApp.', browse:'Browse equipment',
  clearCart:'Empty cart', remove:'Remove', close:'Close',
  crewHint:'This service (equipment + operator) is priced by location and duration. Ask us on WhatsApp for a quote.',
  emptySearch:'No equipment matched that search.', emptyWa:'Hello, I am looking for: {q} — do you have it available?',
  waHello:'Hello, I would like to rent from “Raqam Wahed | Industrial Equipment Rental”:',
  waFrom:'From: ', waTo:'  To: ', waDeliv:'Site delivery: ', yes:'Yes (within Tabuk +'+DELIVERY+' SAR; outside Tabuk by agreement)', no:'No',
  waOp:'Operator fee: ', waSub:'Subtotal (excl. VAT): ', waVat:'VAT 15%: ',
  waTotal:'Total incl. VAT: ', waName:'Name: ', waLoc:'Location: ',
  waInquiry:'Hello, I would like to ask about the price and availability of: {name} (category: {cat})',
  share:'Share', shareCopy:'Copy link', shareWa:'Share on WhatsApp', shareCopied:'Link copied',
  shareFail:'Could not copy the link', shareText:'{name} — for rent in Saudi Arabia from Raqam Wahed Industrial Equipment Rental',
  detailsOf:'Details: ', back:'Back to equipment', related:'Similar equipment',
  day1:'1 day', day2:'2 days', days3:'{n} days', daysN:'{n} days',
  withOp:' (with operator)',
  offerPct:'{n}% off', offerSpecial:'Special offer', offerNote:'Active offer: ', seeOffers:'Details',
  addQuote:'Add to business quote', quoteAdded:'Added to your quote request', quoteHas:'Already in your quote request', openQuote:'Open request'
}
};
function t(k, vars){
  var s=(I[LANG]&&I[LANG][k])||I.ar[k]||k;
  if(vars) Object.keys(vars).forEach(function(v){s=s.replace('{'+v+'}',vars[v]);});
  return s;
}
function itemName(it){return LANG==='en'?(it.nameEn||it.name):it.name;}
function itemDesc(it){return LANG==='en'?(it.descEn||it.desc):it.desc;}
function itemCat(it){return LANG==='en'?(it.catEn||it.cat):it.cat;}
function catName(c){return LANG==='en'?(c.nameEn||c.name):c.name;}
function itemHref(it){return ROOT+(LANG==='en'?'en/':'')+'item/'+it.slug+'.html';}

var PH='<div class="ph" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94z"/></svg></div>';
window.__PH=PH;

function pad(n){return (n<10?'0':'')+n;}
function iso(d){return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());}
var today=iso(new Date());
var S={cat:'all',q:'',sort:'def',start:today,end:today,delivery:false,name:'',loc:'',cart:[],cur:null,curOp:false};
try{var sc=JSON.parse(sessionStorage.getItem('rw_cart')||'[]'); if(Array.isArray(sc)) S.cart=sc.filter(function(c){return BYID[c.id];});}catch(e){}
function saveCart(){try{sessionStorage.setItem('rw_cart',JSON.stringify(S.cart));}catch(e){} updBadge();}

function norm(s){return String(s).toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/ؤ/g,'و').replace(/ئ/g,'ي');}
function fmt(n){n=Math.round(n*100)/100;return n.toLocaleString('en-US',{minimumFractionDigits:(Math.abs(n%1)>1e-9?2:0),maximumFractionDigits:2});}
function days(){
  var a=new Date(S.start+'T00:00:00'), b=new Date(S.end+'T00:00:00');
  if(isNaN(a)||isNaN(b)||b<a) return 0;
  return Math.round((b-a)/86400000)+1;
}
function dateErr(){
  if(!S.start||!S.end) return t('dateNeed');
  if(S.start<today) return t('datePast');
  if(S.end<S.start) return t('dateOrder');
  return '';
}
function dayWord(n){
  if(n===1) return t('day1');
  if(n===2) return t('day2');
  if(LANG==='ar' && n>=3 && n<=10) return t('days3',{n:n});
  return t('daysN',{n:n});
}
function calc(list){
  var d=days(), rent=0, op=0;
  list.forEach(function(e){ if(e.item.price==null) return; var r=e.item.price*d; rent+=r; if(e.op) op+=r*OPRATE; });
  var dl=(S.delivery&&list.length)?DELIVERY:0;
  var sub=rent+op+dl;
  var vat=Math.round(sub*VAT_RATE*100)/100;
  return {days:d,rent:rent,op:op,delivery:dl,subtotal:sub,vat:vat,total:sub+vat};
}
function imgHtml(it,eager){
  if(!it.img) return PH;
  var stem=String(it.img).replace(/\.(webp|jpg|jpeg|png)$/i,'');
  return '<picture><source type="image/webp" srcset="'+ASSET+'img/'+stem+'.webp"><img src="'+ASSET+'img/'+stem+'.jpg" alt="'+esc(itemName(it))+'" width="320" height="240" '+(eager?'':'loading="lazy" ')+'decoding="async" onerror="this.outerHTML=window.__PH"></picture>';
}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function waLink(msg){return 'https://wa.me/'+WA+'?text='+encodeURIComponent(msg);}
function toast(msg,href,linkText){var el=$('#toast'); if(!el) return; el.textContent=msg; if(href){var a=document.createElement('a'); a.href=href; a.textContent=linkText; el.appendChild(document.createTextNode(' ')); el.appendChild(a);} el.classList.add('on'); clearTimeout(toast._t); toast._t=setTimeout(function(){el.classList.remove('on');},href?4200:2200);}
/* ---- offers (data/offers.json -> assets/offers.js); filtered here so expiry needs no rebuild ---- */
var RIYADH=new Date(Date.now()+3*3600*1000).toISOString().slice(0,10);
function activeOffers(){return (window.OFFERS||[]).filter(function(o){return o.active!==false&&(!o.start||o.start<=RIYADH)&&(!o.end||RIYADH<=o.end);});}
function offerFor(slug){var best=null; activeOffers().forEach(function(o){ if((o.items||[]).indexOf(slug)>-1&&(!best||(o.discountPercent||0)>(best.discountPercent||0))) best=o;}); return best;}
function offerTag(o){return o.discountPercent!=null?t('offerPct',{n:o.discountPercent}):t('offerSpecial');}
function offerTitle(o){return (o.title&&(o.title[LANG]||o.title.ar))||'';}
function pageUrl(f){return ROOT+(LANG==='en'?'en/':'')+f;}
/* ---- business quote list (device-only localStorage, read by quote.js) ---- */
function addToQuote(slug){
  var L=[]; try{L=JSON.parse(localStorage.getItem('rw_quote')||'[]'); if(!Array.isArray(L)) L=[];}catch(e){L=[];}
  if(L.some(function(x){return x&&x.s===slug;})){toast(t('quoteHas'),pageUrl('quote.html'),t('openQuote')); return;}
  L.push({s:slug,q:1}); try{localStorage.setItem('rw_quote',JSON.stringify(L));}catch(e){}
  toast(t('quoteAdded'),pageUrl('quote.html'),t('openQuote'));
}

function tail(){ return '\n'+t('waName')+(S.name.trim()||'—')+'\n'+t('waLoc')+(S.loc.trim()||'—'); }
function msgOrder(list){
  var c=calc(list), L=[t('waHello'),''];
  list.forEach(function(e){
    L.push('• '+itemName(e.item)+' — '+fmt(e.item.price)+' '+t('perDayShort')+(e.op?t('withOp'):''));
  });
  L.push('');
  L.push(t('waFrom')+S.start+t('waTo')+S.end+'  ('+dayWord(c.days)+')');
  L.push(t('waDeliv')+(S.delivery?t('yes'):t('no')));
  if(c.op) L.push(t('waOp')+fmt(c.op)+' '+t('currency'));
  L.push(t('waSub')+fmt(c.subtotal)+' '+t('currency'));
  L.push(t('waVat')+fmt(c.vat)+' '+t('currency'));
  L.push(t('waTotal')+fmt(c.total)+' '+t('currency'));
  return L.join('\n')+'\n'+tail();
}
function msgInquiry(it){ return t('waInquiry',{name:itemName(it),cat:itemCat(it)})+'\n'+tail(); }

var si=$('#statItems'), scn=$('#statCats');
if(si) si.textContent=ITEMS.length;
if(scn) scn.textContent=CATS.length;
function updBadge(){
  var a=$('#cartCount'), b=$('#cartCount2');
  if(a) a.textContent=S.cart.length;
  if(b) b.textContent=S.cart.length;
}

/* ---- catalog ---- */
var chipsEl=$('#chips'), gridEl=$('#grid');
function filtered(){
  var q=norm(S.q.trim()), r=ITEMS.filter(function(i){
    if(S.cat!=='all' && i.cat!==S.cat) return false;
    if(!q) return true;
    return norm([i.name,i.nameEn,i.cat,i.catEn,i.desc,i.descEn].join(' ')).indexOf(q)>-1;
  });
  if(S.sort==='asc'||S.sort==='desc'){
    var k=S.sort==='asc'?1:-1;
    r=r.slice().sort(function(a,b){
      if(a.price==null&&b.price==null)return 0; if(a.price==null)return 1; if(b.price==null)return -1;
      return k*(a.price-b.price);
    });
  }
  return r;
}
function renderChips(){
  if(!chipsEl) return;
  var h='<button class="chip" role="tab" data-c="all" aria-selected="'+(S.cat==='all')+'">'+t('all')+'<small>'+ITEMS.length+'</small></button>';
  CATS.forEach(function(c){h+='<button class="chip" role="tab" data-c="'+esc(c.name)+'" aria-selected="'+(S.cat===c.name)+'">'+esc(catName(c))+'<small>'+c.count+'</small></button>';});
  chipsEl.innerHTML=h;
}
function renderGrid(){
  if(!gridEl) return;
  var r=filtered(), h='';
  r.forEach(function(it,ix){
    var priced=it.price!=null, href=itemHref(it);
    var of=offerFor(it.slug);
    h+='<article class="card" data-id="'+it.id+'">'+(of?'<span class="offer-tag">'+esc(offerTag(of))+'</span>':'')+'<a class="card-img" href="'+href+'" aria-label="'+esc(t('detailsOf')+itemName(it))+'">'+imgHtml(it,ix<4)+'</a>'+
      '<div class="card-b"><h3><a href="'+href+'">'+esc(itemName(it))+'</a></h3><span class="tag">'+esc(itemCat(it))+'</span>'+(itemDesc(it)?'<p class="desc">'+esc(itemDesc(it))+'</p>':'')+
      (priced?'<div class="price"><b>'+fmt(it.price)+'</b><span>'+t('perDay')+'</span></div><p class="vat-note">'+t('vatNote')+'</p>':'<div class="price req"><b>'+t('priceOnReq')+'</b></div>')+
      '<div class="card-act">'+(priced?'<a class="btn btn-primary" href="'+href+'#order">'+t('calcOrder')+'</a><button class="btn" type="button" data-add="'+it.id+'">'+t('addCart')+'</button>'
        :'<a class="btn btn-wa" target="_blank" rel="noopener" href="'+waLink(msgInquiry(it))+'">'+t('askPrice')+'</a>')+'</div>'+
      '<button class="qadd" type="button" data-quote="'+esc(it.slug)+'">+ '+t('addQuote')+'</button></div></article>';
  });
  gridEl.innerHTML=h;
  var cnt=$('#count');
  if(cnt) cnt.textContent=(S.cat==='all'?t('allEquip'):itemCat({cat:S.cat,catEn:(CATS.filter(function(c){return c.name===S.cat;})[0]||{}).nameEn}))+' — '+r.length+(LANG==='en'?' '+t('equipWord'):' '+t('equipWord'));
  var em=$('#empty'); if(em) em.hidden=r.length>0;
  var ew=$('#emptyWa'); if(ew&&!r.length) ew.href=waLink(t('emptyWa',{q:S.q.trim()}));
}
if(chipsEl){
  chipsEl.addEventListener('click',function(e){var b=e.target.closest('.chip');if(!b)return;S.cat=b.dataset.c;renderChips();renderGrid();var s=$('.chip[aria-selected=true]');if(s&&s.scrollIntoView)s.scrollIntoView({inline:'center',block:'nearest'});});
  var prev=$('#chipPrev'), next=$('#chipNext');
  if(prev) prev.addEventListener('click',function(){chipsEl.scrollBy({left: LANG==='en'?-240:240,behavior:'smooth'});});
  if(next) next.addEventListener('click',function(){chipsEl.scrollBy({left: LANG==='en'?240:-240,behavior:'smooth'});});
}
if(gridEl){
  gridEl.addEventListener('click',function(e){
    var a=e.target.closest('[data-add]'); if(a){addToCart(+a.dataset.add,false);}
    var q=e.target.closest('[data-quote]'); if(q){addToQuote(q.dataset.quote);}
  });
  var qt; var qel=$('#q'); if(qel) qel.addEventListener('input',function(e){clearTimeout(qt);var v=e.target.value;qt=setTimeout(function(){S.q=v;renderGrid();},120);});
  var so=$('#sort'); if(so) so.addEventListener('change',function(e){S.sort=e.target.value;renderGrid();});
}

function addToCart(id,op){
  var ex=S.cart.filter(function(c){return c.id===id;})[0];
  if(ex){ex.op=op||ex.op; toast(t('inCart'));}
  else{S.cart.push({id:id,op:!!op}); toast(t('added'));}
  saveCart();
}

function datesHtml(){
  return '<div class="two"><label class="field">'+t('from')+'<input type="date" id="fStart" min="'+today+'" value="'+S.start+'"></label>'+
    '<label class="field">'+t('to')+'<input type="date" id="fEnd" min="'+today+'" value="'+S.end+'"></label></div>'+
    '<p class="err" id="dErr" role="alert"></p>';
}
function whoHtml(){
  return '<div class="two"><label class="field">'+t('name')+'<input type="text" id="fName" autocomplete="name" value="'+esc(S.name)+'" placeholder="'+esc(t('namePh'))+'"></label>'+
    '<label class="field">'+t('loc')+'<input type="text" id="fLoc" autocomplete="off" value="'+esc(S.loc)+'" placeholder="'+esc(t('locPh'))+'"></label></div>'+
    '<p class="hint">'+t('noStore')+'</p>';
}
function bindShared(root,onChange){
  var s=$('#fStart',root),e=$('#fEnd',root),n=$('#fName',root),l=$('#fLoc',root),d=$('#fDel',root);
  if(s) s.addEventListener('change',function(){S.start=s.value; if(S.end<S.start){S.end=S.start; if(e) e.value=S.end;} onChange();});
  if(e) e.addEventListener('change',function(){S.end=e.value;onChange();});
  if(n) n.addEventListener('input',function(){S.name=n.value;onChange();});
  if(l) l.addEventListener('input',function(){S.loc=l.value;onChange();});
  if(d) d.addEventListener('change',function(){S.delivery=d.checked;onChange();});
}
function sumHtml(c,pricedCount){
  return '<div>'+(pricedCount>1?t('rentN',{n:pricedCount}):t('rent'))+' × '+dayWord(c.days)+'<span>'+fmt(c.rent)+' '+t('currency')+'</span></div>'+
    (c.op?'<div>'+t('operatorFee')+'<span>'+fmt(c.op)+' '+t('currency')+'</span></div>':'')+
    (S.delivery?'<div>'+t('deliveryLine')+'<span>'+fmt(c.delivery)+' '+t('currency')+'</span></div>':'')+
    '<div class="sub">'+t('subtotal')+'<span>'+fmt(c.subtotal)+' '+t('currency')+'</span></div>'+
    '<div class="vat">'+t('vatLine')+'<span>'+fmt(c.vat)+' '+t('currency')+'</span></div>'+
    '<div class="tot"><span>'+t('totalIncl')+'</span><span>'+fmt(c.total)+' '+t('currency')+'</span></div>'+
    '<p class="vat-note">'+t('vatNote')+'</p>';
}

/* ---- cart ---- */
var cdlg=$('#cartDlg');
function openCart(){
  if(!cdlg) return;
  var h='<button class="dlg-x" type="button" aria-label="'+t('close')+'" data-close>×</button><div class="cart-in"><h2 class="cart-h" id="cartTitle">'+t('cartTitle')+'</h2>';
  h+='<div id="cartBody"></div></div>';
  cdlg.innerHTML=h; renderCartBody(true);
  if(!cdlg.open) cdlg.showModal();
}
function renderCartBody(){
  var b=$('#cartBody',cdlg); if(!b) return;
  if(!S.cart.length){b.innerHTML='<p class="hint">'+t('cartEmpty')+'</p><div class="d-act"><a class="btn btn-primary" href="'+ROOT+(LANG==='en'?'en/':'')+'#catalog" data-close>'+t('browse')+'</a></div>';return;}
  b.innerHTML='<ul class="cart-list" id="cartList"></ul><div class="form-g">'+datesHtml()+
    '<label class="chk"><input type="checkbox" id="fDel"'+(S.delivery?' checked':'')+'> '+t('deliveryCart')+'</label>'+whoHtml()+'</div>'+
    '<div class="sum" id="sum" aria-live="polite"></div><div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">'+t('orderWa')+'</a><button class="btn btn-ghost" type="button" id="clearBtn">'+t('clearCart')+'</button></div>';
  bindShared(b,updCart);
  $('#clearBtn',b).addEventListener('click',function(){S.cart=[];saveCart();renderCartBody();});
  $('#cartList',b).addEventListener('click',function(e){
    var r=e.target.closest('[data-rm]'); if(r){S.cart=S.cart.filter(function(c){return c.id!==+r.dataset.rm;});saveCart();renderCartBody();}
  });
  $('#cartList',b).addEventListener('change',function(e){
    var o=e.target.closest('[data-op]'); if(o){var c=S.cart.filter(function(x){return x.id===+o.dataset.op;})[0];if(c){c.op=o.checked;saveCart();updCart();}}
  });
  var li='';
  S.cart.forEach(function(c){var it=BYID[c.id];
    li+='<li><div>'+imgHtml(it,true)+'</div><div><b>'+esc(itemName(it))+'</b><small>'+fmt(it.price)+' '+t('perDayShort')+'</small><label class="chk"><input type="checkbox" data-op="'+it.id+'"'+(c.op?' checked':'')+'> '+t('operatorShort')+'</label></div><button class="rm" type="button" data-rm="'+it.id+'" aria-label="'+t('remove')+' '+esc(itemName(it))+'">×</button></li>';});
  $('#cartList',b).innerHTML=li; updCart();
}
function updCart(){
  var b=$('#cartBody',cdlg); if(!b||!$('#sum',b)) return;
  var list=S.cart.map(function(c){return {item:BYID[c.id],op:c.op};});
  var err=dateErr(); $('#dErr',b).textContent=err;
  $('#sum',b).innerHTML=sumHtml(calc(list),list.length);
  var w=$('#waBtn',b);
  if(err){w.removeAttribute('href');w.style.opacity=.5;w.style.pointerEvents='none';}
  else{w.href=waLink(msgOrder(list));w.style.opacity='';w.style.pointerEvents='';}
}
if(cdlg){
  cdlg.addEventListener('click',function(e){if(e.target===cdlg||e.target.closest('[data-close]'))cdlg.close();});
}
var oc=$('#openCart'), oc2=$('#openCart2');
if(oc) oc.addEventListener('click',openCart);
if(oc2) oc2.addEventListener('click',openCart);

/* ---- item page calculator + share ---- */
function fillOrderBox(box, it){
  var priced=it.price!=null;
  var html='', of=offerFor(it.slug);
  if(of) html+='<p class="offer-note"><span class="offer-tag-i">'+esc(offerTag(of))+'</span> '+t('offerNote')+esc(offerTitle(of))+' <a href="'+pageUrl('offers.html')+'">'+t('seeOffers')+'</a></p>';
  var qbtn='<button class="btn btn-ghost" type="button" id="quoteBtn">+ '+t('addQuote')+'</button>';
  if(priced){
    html+='<div class="form-g">'+datesHtml()+
      '<label class="chk"><input type="checkbox" id="fDel"'+(S.delivery?' checked':'')+'> '+t('delivery')+'</label>'+
      '<label class="chk"><input type="checkbox" id="fOp"> '+t('operator')+'</label>'+
      whoHtml()+'</div><div class="sum" id="sum" aria-live="polite"></div>'+
      '<div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">'+t('orderWa')+'</a><button class="btn" type="button" id="addBtn">'+t('addCart')+'</button>'+qbtn+'</div>';
  }else{
    html+='<p class="hint">'+t('crewHint')+'</p><div class="form-g">'+whoHtml()+'</div>'+
      '<div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">'+t('askPriceWa')+'</a>'+qbtn+'</div>';
  }
  box.innerHTML=html;
  var upd=function(){
    var op=$('#fOp',box); S.curOp=op?op.checked:false;
    if(priced){
      var err=dateErr(); var de=$('#dErr',box); if(de) de.textContent=err;
      var c=calc([{item:it,op:S.curOp}]); var sm=$('#sum',box); if(sm) sm.innerHTML=sumHtml(c,1);
      var w=$('#waBtn',box); if(!w) return;
      if(err){w.removeAttribute('href');w.setAttribute('aria-disabled','true');w.style.opacity=.5;w.style.pointerEvents='none';}
      else{w.href=waLink(msgOrder([{item:it,op:S.curOp}]));w.removeAttribute('aria-disabled');w.style.opacity='';w.style.pointerEvents='';}
    }else{
      var w2=$('#waBtn',box); if(w2) w2.href=waLink(msgInquiry(it));
    }
  };
  bindShared(box,upd);
  var op=$('#fOp',box); if(op) op.addEventListener('change',upd);
  var qb=$('#quoteBtn',box); if(qb) qb.addEventListener('click',function(){addToQuote(it.slug);});
  var ab=$('#addBtn',box); if(ab) ab.addEventListener('click',function(){addToCart(it.id,S.curOp);});
  upd();
}

function setupShare(it){
  var btn=$('#shareBtn'); if(!btn) return;
  var url=location.href.split('#')[0];
  var title=itemName(it);
  var text=t('shareText',{name:title});
  var menu=$('#shareMenu');
  function showFallback(){
    if(!menu){
      menu=document.createElement('div'); menu.id='shareMenu'; menu.className='share-menu';
      menu.innerHTML='<button type="button" id="copyLink" class="btn btn-ghost">'+t('shareCopy')+'</button>'+
        '<a class="btn btn-wa" id="shareWa" target="_blank" rel="noopener">'+t('shareWa')+'</a>';
      btn.parentNode.appendChild(menu);
      $('#copyLink',menu).addEventListener('click',function(){
        function ok(){toast(t('shareCopied'));}
        if(navigator.clipboard&&navigator.clipboard.writeText){
          navigator.clipboard.writeText(url).then(ok).catch(function(){fallbackCopy();});
        } else fallbackCopy();
        function fallbackCopy(){
          var ta=document.createElement('textarea'); ta.value=url; document.body.appendChild(ta); ta.select();
          try{document.execCommand('copy'); ok();}catch(e){toast(t('shareFail'));}
          ta.remove();
        }
      });
    }
    $('#shareWa',menu).href='https://wa.me/?text='+encodeURIComponent(text+'\n'+url);
    menu.hidden=false;
  }
  btn.addEventListener('click',function(){
    if(navigator.share){
      navigator.share({title:title,text:text,url:url}).catch(function(){showFallback();});
    } else showFallback();
  });
}

var pageType=document.body.dataset.page;
if(pageType==='item'){
  var slug=document.body.dataset.slug;
  var it=BYSLUG[slug];
  var box=$('#orderBox');
  if(it&&box) fillOrderBox(box,it);
  if(it) setupShare(it);
}

if(gridEl){ renderChips(); renderGrid(); }
updBadge();

if(location.hash==='#catalog' && $('#catalog')) $('#catalog').scrollIntoView();
if(location.hash==='#order' && $('#orderBox')) $('#orderBox').scrollIntoView({block:'start'});
if(location.hash==='#contact' && $('#contact')) $('#contact').scrollIntoView();

window.__rw={activeOffers:activeOffers,offerFor:offerFor,calc:calc,days:days,S:S,t:t,LANG:LANG};
})();
