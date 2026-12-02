(function(){
'use strict';
var WA='966569146444', DELIVERY=100, OPRATE=0.5;
var DATA=window.CATALOG, ITEMS=DATA.items, CATS=DATA.categories;
var BYID={}; ITEMS.forEach(function(i){BYID[i.id]=i;});
var $=function(s,r){return (r||document).querySelector(s);};
var PH='<div class="ph" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94z"/></svg></div>';

function pad(n){return (n<10?'0':'')+n;}
function iso(d){return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());}
var today=iso(new Date());
var S={cat:'all',q:'',sort:'def',start:today,end:today,delivery:false,name:'',loc:'',cart:[],cur:null,curOp:false};
try{var sc=JSON.parse(sessionStorage.getItem('rw_cart')||'[]'); if(Array.isArray(sc)) S.cart=sc.filter(function(c){return BYID[c.id];});}catch(e){}
function saveCart(){try{sessionStorage.setItem('rw_cart',JSON.stringify(S.cart));}catch(e){} updBadge();}

/* ---- helpers ---- */
function norm(s){return String(s).toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/ؤ/g,'و').replace(/ئ/g,'ي');}
function fmt(n){return (Math.round(n*100)/100).toLocaleString('en-US');}
function days(){
  var a=new Date(S.start+'T00:00:00'), b=new Date(S.end+'T00:00:00');
  if(isNaN(a)||isNaN(b)||b<a) return 0;
  return Math.round((b-a)/86400000)+1;
}
function dateErr(){
  if(!S.start||!S.end) return 'اختر تاريخ البداية والنهاية.';
  if(S.start<today) return 'تاريخ البداية لا يمكن أن يكون في الماضي.';
  if(S.end<S.start) return 'تاريخ النهاية يجب أن يكون بعد البداية أو نفس اليوم.';
  return '';
}
function dayWord(n){return n===1?'يوم واحد':n===2?'يومان':(n>=3&&n<=10?n+' أيام':n+' يوم');}
function calc(list){ // list: [{item,op}]
  var d=days(), rent=0, op=0;
  list.forEach(function(e){ if(e.item.price==null) return; var r=e.item.price*d; rent+=r; if(e.op) op+=r*OPRATE; });
  var dl=(S.delivery&&list.length)?DELIVERY:0;
  return {days:d,rent:rent,op:op,delivery:dl,total:rent+op+dl};
}
function imgHtml(it,eager){
  if(!it.img) return PH;
  return '<img src="assets/img/'+it.img+'" alt="'+esc(it.name)+'" width="320" height="240" '+(eager?'':'loading="lazy" ')+'decoding="async" onerror="this.outerHTML=window.__PH">';
}
window.__PH=PH;
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function waLink(msg){return 'https://wa.me/'+WA+'?text='+encodeURIComponent(msg);}
function toast(t){var el=$('#toast');el.textContent=t;el.classList.add('on');clearTimeout(toast._t);toast._t=setTimeout(function(){el.classList.remove('on');},2200);}

/* ---- messages ---- */
function tail(){
  return '\nالاسم: '+(S.name.trim()||'—')+'\nالموقع: '+(S.loc.trim()||'—');
}
function msgOrder(list){
  var c=calc(list), L=['مرحباً، أرغب بطلب تأجير من «رقم واحد | تأجير المعدات»:',''];
  list.forEach(function(e){
    L.push('• '+e.item.name+' — '+fmt(e.item.price)+' ر.س/يوم'+(e.op?' (مع مشغّل)':''));
  });
  L.push('');
  L.push('من: '+S.start+'  إلى: '+S.end+'  ('+dayWord(c.days)+')');
  L.push('التوصيل للموقع: '+(S.delivery?'نعم (+'+DELIVERY+' ر.س)':'لا'));
  if(c.op) L.push('أجرة المشغّل: '+fmt(c.op)+' ر.س');
  L.push('الإجمالي التقديري: '+fmt(c.total)+' ر.س');
  return L.join('\n')+'\n'+tail();
}
function msgInquiry(it){
  return 'مرحباً، أرغب بالاستفسار عن سعر وتوفّر: '+it.name+' (قسم: '+it.cat+')'+'\n'+tail();
}

/* ---- header counts ---- */
$('#statItems').textContent=ITEMS.length;
$('#statCats').textContent=CATS.length;
function updBadge(){$('#cartCount').textContent=S.cart.length;$('#cartCount2').textContent=S.cart.length;}

/* ---- chips ---- */
var chipsEl=$('#chips');
function renderChips(){
  var h='<button class="chip" role="tab" data-c="all" aria-selected="'+(S.cat==='all')+'">الكل<small>'+ITEMS.length+'</small></button>';
  CATS.forEach(function(c){h+='<button class="chip" role="tab" data-c="'+esc(c.name)+'" aria-selected="'+(S.cat===c.name)+'">'+esc(c.name)+'<small>'+c.count+'</small></button>';});
  chipsEl.innerHTML=h;
}
chipsEl.addEventListener('click',function(e){var b=e.target.closest('.chip');if(!b)return;S.cat=b.dataset.c;renderChips();renderGrid();var s=$('.chip[aria-selected=true]');if(s&&s.scrollIntoView)s.scrollIntoView({inline:'center',block:'nearest'});});
$('#chipPrev').addEventListener('click',function(){chipsEl.scrollBy({left:240,behavior:'smooth'});});
$('#chipNext').addEventListener('click',function(){chipsEl.scrollBy({left:-240,behavior:'smooth'});});

/* ---- grid ---- */
function filtered(){
  var q=norm(S.q.trim()), r=ITEMS.filter(function(i){return (S.cat==='all'||i.cat===S.cat)&&(!q||norm(i.name+' '+i.cat+' '+(i.desc||'')).indexOf(q)>-1);});
  if(S.sort==='asc'||S.sort==='desc'){
    var k=S.sort==='asc'?1:-1;
    r=r.slice().sort(function(a,b){
      if(a.price==null&&b.price==null)return 0; if(a.price==null)return 1; if(b.price==null)return -1;
      return k*(a.price-b.price);});
  }
  return r;
}
function renderGrid(){
  var r=filtered(), h='';
  r.forEach(function(it,ix){
    var priced=it.price!=null;
    h+='<article class="card" data-id="'+it.id+'"><button class="card-img" type="button" data-open="'+it.id+'" aria-label="تفاصيل '+esc(it.name)+'">'+imgHtml(it,ix<4)+'</button>'+
      '<div class="card-b"><h3>'+esc(it.name)+'</h3><span class="tag">'+esc(it.cat)+'</span>'+(it.desc?'<p class="desc">'+esc(it.desc)+'</p>':'')+
      (priced?'<div class="price"><b>'+fmt(it.price)+'</b><span>ر.س / اليوم</span></div>':'<div class="price req"><b>السعر حسب الطلب</b></div>')+
      '<div class="card-act">'+(priced?'<button class="btn btn-primary" type="button" data-open="'+it.id+'">احسب واطلب</button><button class="btn" type="button" data-add="'+it.id+'">أضف للسلة</button>'
        :'<a class="btn btn-wa" target="_blank" rel="noopener" href="'+waLink(msgInquiry(it))+'">اسأل عن السعر</a>')+'</div></div></article>';
  });
  $('#grid').innerHTML=h;
  $('#count').textContent=(S.cat==='all'?'كل المعدات':S.cat)+' — '+r.length+' معدة';
  var em=$('#empty'); em.hidden=r.length>0;
  if(!r.length) $('#emptyWa').href=waLink('مرحباً، أبحث عن معدة: '+S.q.trim()+' — هل تتوفر لديكم؟');
}
$('#grid').addEventListener('click',function(e){
  var o=e.target.closest('[data-open]'); if(o){openItem(+o.dataset.open);return;}
  var a=e.target.closest('[data-add]'); if(a){addToCart(+a.dataset.add,false);}
});
var qt; $('#q').addEventListener('input',function(e){clearTimeout(qt);var v=e.target.value;qt=setTimeout(function(){S.q=v;renderGrid();},120);});
$('#sort').addEventListener('change',function(e){S.sort=e.target.value;renderGrid();});

/* ---- cart ops ---- */
function addToCart(id,op){
  var ex=S.cart.filter(function(c){return c.id===id;})[0];
  if(ex){ex.op=op||ex.op; toast('المعدة موجودة في السلة');}
  else{S.cart.push({id:id,op:!!op}); toast('أُضيفت إلى السلة');}
  saveCart();
}

/* ---- shared form snippets ---- */
function datesHtml(){
  return '<div class="two"><label class="field">من تاريخ<input type="date" id="fStart" min="'+today+'" value="'+S.start+'"></label>'+
    '<label class="field">إلى تاريخ<input type="date" id="fEnd" min="'+today+'" value="'+S.end+'"></label></div>'+
    '<p class="err" id="dErr" role="alert"></p>';
}
function whoHtml(){
  return '<div class="two"><label class="field">الاسم<input type="text" id="fName" autocomplete="name" value="'+esc(S.name)+'" placeholder="اسمك"></label>'+
    '<label class="field">الموقع / الحي<input type="text" id="fLoc" autocomplete="off" value="'+esc(S.loc)+'" placeholder="مثال: تبوك، حي …"></label></div>'+
    '<p class="hint">لا نحفظ بياناتك في الموقع — تُرسل فقط ضمن رسالة واتساب.</p>';
}
function bindShared(root,onChange){
  var s=$('#fStart',root),e=$('#fEnd',root),n=$('#fName',root),l=$('#fLoc',root),d=$('#fDel',root);
  s.addEventListener('change',function(){S.start=s.value; if(S.end<S.start){S.end=S.start;e.value=S.end;} onChange();});
  e.addEventListener('change',function(){S.end=e.value;onChange();});
  n.addEventListener('input',function(){S.name=n.value;onChange();});
  l.addEventListener('input',function(){S.loc=l.value;onChange();});
  d.addEventListener('change',function(){S.delivery=d.checked;onChange();});
}
function sumHtml(c,pricedCount){
  return '<div>'+(pricedCount>1?'إيجار '+pricedCount+' معدات':'الإيجار')+' × '+dayWord(c.days)+'<span>'+fmt(c.rent)+' ر.س</span></div>'+
    (c.op?'<div>مشغّل (+50%)<span>'+fmt(c.op)+' ر.س</span></div>':'')+
    (S.delivery?'<div>توصيل للموقع<span>'+fmt(c.delivery)+' ر.س</span></div>':'')+
    '<div class="tot"><span>الإجمالي التقديري</span><span>'+fmt(c.total)+' ر.س</span></div>';
}

/* ---- item dialog ---- */
var dlg=$('#itemDlg'), cdlg=$('#cartDlg');
function openItem(id){
  var it=BYID[id]; if(!it) return; S.cur=it; S.curOp=false;
  var priced=it.price!=null;
  var body='<button class="dlg-x" type="button" aria-label="إغلاق" data-close>×</button><div class="d-body"><div class="d-img">'+imgHtml(it,true)+'</div><div class="d-main">'+
    '<div><span class="tag">'+esc(it.cat)+'</span><h2 id="itemTitle">'+esc(it.name)+'</h2></div>'+
    (it.desc?'<p class="item-desc">'+esc(it.desc)+'</p>':'')+
    (priced?'<div class="price"><b>'+fmt(it.price)+'</b><span>ر.س / اليوم</span></div>':'<div class="price req"><b>السعر حسب الطلب</b></div>');
  if(priced){
    body+='<div class="form-g">'+datesHtml()+
      '<label class="chk"><input type="checkbox" id="fDel"'+(S.delivery?' checked':'')+'> توصيل للموقع (+'+DELIVERY+' ر.س)</label>'+
      '<label class="chk"><input type="checkbox" id="fOp"> مشغّل معدة (+50% من الإيجار)</label>'+
      whoHtml()+'</div><div class="sum" id="sum" aria-live="polite"></div>'+
      '<div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">اطلب عبر واتساب</a><button class="btn" type="button" id="addBtn">أضف للسلة</button></div>';
  }else{
    body+='<p class="hint">هذه الخدمة (معدة + عامل) تُسعَّر حسب الموقع والمدة. اسألنا عبر واتساب للحصول على عرض سعر.</p><div class="form-g">'+whoHtml().replace(/<p class="hint">.*?<\/p>/,'')+'</div>'+
      '<div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">اسأل عن السعر عبر واتساب</a></div>';
  }
  body+='</div></div>';
  dlg.innerHTML=body;
  var upd=function(){
    var op=$('#fOp',dlg); S.curOp=op?op.checked:false;
    if(priced){
      var err=dateErr(); $('#dErr',dlg).textContent=err;
      var c=calc([{item:it,op:S.curOp}]); $('#sum',dlg).innerHTML=sumHtml(c,1);
      var w=$('#waBtn',dlg); if(err){w.removeAttribute('href');w.setAttribute('aria-disabled','true');w.style.opacity=.5;w.style.pointerEvents='none';}
      else{w.href=waLink(msgOrder([{item:it,op:S.curOp}]));w.removeAttribute('aria-disabled');w.style.opacity='';w.style.pointerEvents='';}
    }else{ $('#waBtn',dlg).href=waLink(msgInquiry(it)); }
  };
  if(priced){
    bindShared(dlg,upd); $('#fOp',dlg).addEventListener('change',upd);
    $('#addBtn',dlg).addEventListener('click',function(){addToCart(it.id,S.curOp);});
  }else{
    $('#fName',dlg).addEventListener('input',function(e){S.name=e.target.value;upd();});
    $('#fLoc',dlg).addEventListener('input',function(e){S.loc=e.target.value;upd();});
  }
  upd();
  if(!dlg.open) dlg.showModal();
  try{history.replaceState(null,'','#item-'+id);}catch(e){}
}
dlg.addEventListener('click',function(e){if(e.target===dlg||e.target.closest('[data-close]'))dlg.close();});
dlg.addEventListener('close',function(){try{history.replaceState(null,'',location.pathname+location.search);}catch(e){}});

/* ---- cart dialog ---- */
function openCart(){
  var h='<button class="dlg-x" type="button" aria-label="إغلاق" data-close>×</button><div class="cart-in"><h2 class="cart-h" id="cartTitle">سلة الطلب</h2>';
  h+='<div id="cartBody"></div></div>';
  cdlg.innerHTML=h; renderCartBody(true);
  if(!cdlg.open) cdlg.showModal();
}
function renderCartBody(full){
  var b=$('#cartBody',cdlg);
  if(!S.cart.length){b.innerHTML='<p class="hint">السلة فارغة. أضف معدات من القائمة ثم أرسل الطلب عبر واتساب.</p><div class="d-act"><button class="btn btn-primary" type="button" data-close>تصفّح المعدات</button></div>';return;}
  if(full||!$('#cartList',cdlg)){
    b.innerHTML='<ul class="cart-list" id="cartList"></ul><div class="form-g">'+datesHtml()+
      '<label class="chk"><input type="checkbox" id="fDel"'+(S.delivery?' checked':'')+'> توصيل للموقع (+'+DELIVERY+' ر.س للطلب)</label>'+whoHtml()+'</div>'+
      '<div class="sum" id="sum" aria-live="polite"></div><div class="d-act"><a class="btn btn-wa" id="waBtn" target="_blank" rel="noopener">اطلب عبر واتساب</a><button class="btn btn-ghost" type="button" id="clearBtn">تفريغ السلة</button></div>';
    bindShared(b,updCart);
    $('#clearBtn',b).addEventListener('click',function(){S.cart=[];saveCart();renderCartBody(true);});
    $('#cartList',b).addEventListener('click',function(e){
      var r=e.target.closest('[data-rm]'); if(r){S.cart=S.cart.filter(function(c){return c.id!==+r.dataset.rm;});saveCart();renderCartBody(true);}
    });
    $('#cartList',b).addEventListener('change',function(e){
      var o=e.target.closest('[data-op]'); if(o){var c=S.cart.filter(function(x){return x.id===+o.dataset.op;})[0];if(c){c.op=o.checked;saveCart();updCart();}}
    });
  }
  var li='';
  S.cart.forEach(function(c){var it=BYID[c.id];
    li+='<li><div>'+imgHtml(it,true)+'</div><div><b>'+esc(it.name)+'</b><small>'+fmt(it.price)+' ر.س/يوم</small><label class="chk"><input type="checkbox" data-op="'+it.id+'"'+(c.op?' checked':'')+'> مع مشغّل</label></div><button class="rm" type="button" data-rm="'+it.id+'" aria-label="إزالة '+esc(it.name)+'">×</button></li>';});
  $('#cartList',b).innerHTML=li; updCart();
}
function updCart(){
  var b=$('#cartBody',cdlg); if(!$('#sum',b)) return;
  var list=S.cart.map(function(c){return {item:BYID[c.id],op:c.op};});
  var err=dateErr(); $('#dErr',b).textContent=err;
  $('#sum',b).innerHTML=sumHtml(calc(list),list.length);
  var w=$('#waBtn',b);
  if(err){w.removeAttribute('href');w.style.opacity=.5;w.style.pointerEvents='none';}
  else{w.href=waLink(msgOrder(list));w.style.opacity='';w.style.pointerEvents='';}
}
cdlg.addEventListener('click',function(e){if(e.target===cdlg||e.target.closest('[data-close]'))cdlg.close();});
$('#openCart').addEventListener('click',openCart);
$('#openCart2').addEventListener('click',openCart);

/* ---- init ---- */
renderChips(); renderGrid(); updBadge();
if(/^#item-(\d+)$/.test(location.hash)){openItem(+RegExp.$1);}
window.__rw={calc:calc,days:days,S:S};
})();
