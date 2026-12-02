(function(){
  'use strict';
  function rootUrl(){
    var attr=document.body && document.body.dataset.root;
    if(attr){
      try{ var u=new URL(attr, location.href); if(!/\/$/.test(u.pathname)) u.pathname+='/'; return u.href; }catch(e){}
    }
    var p=location.pathname;
    p=p.replace(/\/en(?=\/|$)/,'');
    p=p.replace(/\/item\/[^/]+$/,'/');
    if(!/\/$/.test(p)) p=p.replace(/\/[^/]*$/,'/');
    return location.origin+p;
  }
  if('serviceWorker' in navigator){
    window.addEventListener('load', function(){
      var root=rootUrl();
      navigator.serviceWorker.register(root+'sw.js', {scope: root})
        .catch(function(err){ console.warn('SW register failed', err); });
    });
  }

  function isStandalone(){
    return window.matchMedia('(display-mode: standalone)').matches
      || window.navigator.standalone === true;
  }
  var dismissed=false;
  try{ dismissed=localStorage.getItem('rw_no_install')==='1'; }catch(e){}

  var deferred=null;
  window.addEventListener('beforeinstallprompt', function(e){
    e.preventDefault();
    deferred=e;
    if(!dismissed && !isStandalone()) showHint('install');
  });

  function isiOS(){ return /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream; }
  if(!dismissed && !isStandalone() && isiOS()){
    window.addEventListener('load', function(){ showHint('ios'); });
  }

  function showHint(kind){
    if(document.getElementById('installHint')) return;
    var bar=document.createElement('div');
    bar.id='installHint';
    bar.className='install-hint';
    bar.setAttribute('role','dialog');
    bar.setAttribute('aria-label','تثبيت التطبيق');
    var msg= kind==='ios'
      ? 'ثبّت التطبيق على جوالك من Safari: مشاركة ثم «إضافة إلى الشاشة الرئيسية».'
      : 'ثبّت تطبيق «رقم واحد» على جهازك لفتحه بسرعة دون الحاجة للمتصفح.';
    bar.innerHTML='<p>'+msg+'</p><div class="install-act">'
      +(kind==='install'?'<button type="button" class="btn btn-primary" id="installBtn">ثبّت التطبيق</button>':'')
      +'<button type="button" class="btn btn-ghost" id="installDismiss">لاحقاً</button></div>';
    document.body.appendChild(bar);
    document.getElementById('installDismiss').addEventListener('click', function(){
      bar.remove();
      try{ localStorage.setItem('rw_no_install','1'); }catch(e){}
    });
    var ib=document.getElementById('installBtn');
    if(ib) ib.addEventListener('click', function(){
      if(!deferred) return;
      deferred.prompt();
      deferred.userChoice.finally(function(){ deferred=null; bar.remove(); });
    });
  }
})();
