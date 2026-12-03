import sys,json,re,urllib.parse
from playwright.sync_api import sync_playwright
BASE=sys.argv[1]; SHOTS=sys.argv[2] if len(sys.argv)>2 else None
res=[];fail=[]
def ok(c,m):
    (res if c else fail).append(m); print(('PASS ' if c else 'FAIL ')+m)
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,vp,mob in [('desktop',{'width':1366,'height':900},False),('mobile',{'width':390,'height':844},True)]:
        ctx=b.new_context(viewport=vp,is_mobile=mob,has_touch=mob,locale='ar-SA',device_scale_factor=2 if mob else 1)
        pg=ctx.new_page(); errs=[]; bad=[]
        pg.on('console',lambda m:errs.append(m.text) if m.type in('error','warning') else None)
        pg.on('pageerror',lambda e:errs.append(str(e)))
        def _onresp(r):
            if r.status>=400 and r.url.startswith(BASE):
                bad.append((r.status,r.url))
        pg.on('response',_onresp)
        r=pg.goto(BASE,wait_until='networkidle'); 
        ok(r.status==200,f'{name}: status 200')
        ok(pg.get_attribute('html','lang')=='ar' and pg.get_attribute('html','dir')=='rtl',f'{name}: lang=ar dir=rtl')
        n=pg.locator('.card').count()
        ok(n==102,f'{name}: 102 cards ({n})')
        ok(pg.inner_text('#statItems')=='102' and pg.inner_text('#statCats')=='11',f'{name}: hero counts {pg.inner_text("#statItems")}/{pg.inner_text("#statCats")}')
        # categories
        chips=pg.locator('.chip'); cc=chips.count(); tot=0; allok=True
        for i in range(1,cc):
            chips.nth(i).scroll_into_view_if_needed(); chips.nth(i).click(); pg.wait_for_timeout(50)
            k=pg.locator('.card').count(); lab=int(re.sub(r'\D','',chips.nth(i).locator('small').inner_text())); tot+=k
            if k!=lab: allok=False
            vis=chips.nth(i).bounding_box()
        ok(cc==12 and allok and tot==102,f'{name}: all {cc-1} categories reachable, counts sum {tot}')
        chips.nth(0).click()
        # overflow check chips (desktop wrap: all inside viewport)
        if not mob:
            ok(all(chips.nth(i).bounding_box()['x']>=0 and chips.nth(i).bounding_box()['x']+chips.nth(i).bounding_box()['width']<=vp['width'] for i in range(cc)),'desktop: all chips visible in viewport (wrapped)')
        else:
            pg.evaluate("document.getElementById('chips').scrollTo(0,0)")
            sw=pg.evaluate("[document.getElementById('chips').scrollWidth,document.getElementById('chips').clientWidth]")
            x0=pg.evaluate("document.getElementById('chips').scrollLeft")
            pg.click('#chipNext'); pg.wait_for_timeout(600); x1=pg.evaluate("document.getElementById('chips').scrollLeft")
            ok(sw[0]>sw[1] and x1!=x0,f'mobile: chips scroll with arrow ({x0}->{x1})')
        # search
        pg.fill('#q','مولد'); pg.wait_for_timeout(300); k=pg.locator('.card').count()
        ok(k==12,f'{name}: search مولد -> {k}')
        pg.fill('#q','مكنسة'); pg.wait_for_timeout(300); ok(pg.locator('.card').count()==1,f'{name}: search مكنسة (typo fix) -> 1')
        pg.fill('#q','xyzxyz'); pg.wait_for_timeout(300); ok(pg.is_visible('#empty'),f'{name}: empty state')
        pg.fill('#q',''); pg.wait_for_timeout(300)
        # item page links + calculator
        pg.fill('#q','منشار خرسانة للجدران'); pg.wait_for_timeout(700)
        hrefs=pg.eval_on_selector_all('.card a.card-img', 'els=>els.map(a=>a.getAttribute("href"))')
        ok(any((h or '').endswith('item/wall-concrete-saw.html') or (h or '').endswith('wall-concrete-saw.html') for h in hrefs), f'{name}: cards link to item pages {hrefs[:3]}')
        pg.goto(BASE.rstrip('/')+'/item/wall-concrete-saw.html', wait_until='networkidle')
        pg.wait_for_selector('#orderBox #waBtn')
        ok(pg.get_attribute('html','lang')=='ar', f'{name}: item page lang')
        ok(pg.locator('h1').inner_text().strip()=='منشار خرسانة للجدران', f'{name}: item title')
        pg.fill('#fStart','2030-01-10'); pg.fill('#fEnd','2030-01-12')
        pg.dispatch_event('#fStart','change'); pg.dispatch_event('#fEnd','change')
        pg.fill('#fName','اختبار'); pg.fill('#fLoc','تبوك - حي الاختبار')
        t=pg.inner_text('#sum'); ok('900' in t and '135' in t and '1,035' in t,f'{name}: 3 days x300 = 900 + VAT 135 = 1,035 ({t.replace(chr(10)," | ")})')
        pg.check('#fDel'); pg.check('#fOp'); t=pg.inner_text('#sum')
        ok('1,450' in t and '217.50' in t and '1,667.50' in t,f'{name}: +delivery+operator = 1,450 + VAT 217.50 = 1,667.50 ({t.replace(chr(10)," | ")})')
        href=pg.get_attribute('#waBtn','href'); ok(href.startswith('https://wa.me/966569146444?text='),f'{name}: wa link prefix')
        msg=urllib.parse.unquote(href.split('text=')[1]); print(msg)
        ok(all(s in msg for s in ['منشار خرسانة للجدران','2030-01-10','2030-01-12','3 أيام','1,450','217.50','1,667.50','اختبار','حي الاختبار']),f'{name}: message has item/dates/days/subtotal/VAT/total/name/loc')
        pg.fill('#fStart','2030-01-15'); pg.dispatch_event('#fStart','change'); t=pg.input_value('#fEnd'); ok(t=='2030-01-15',f'{name}: end auto-follows start')
        pg.click('#addBtn'); ok(pg.inner_text('#cartCount2')=='1' or pg.inner_text('#cartCount')=='1', f'{name}: cart badge 1')
        pg.click('#openCart2' if mob else '#openCart'); pg.wait_for_selector('#cartDlg[open]')
        href=pg.get_attribute('#cartDlg #waBtn','href'); ok('wa.me/966569146444' in href,f'{name}: cart wa link')
        pg.keyboard.press('Escape')
        # share fallback (Chromium headless usually has no navigator.share)
        pg.click('#shareBtn'); pg.wait_for_timeout(400)
        share_open=pg.is_visible('#shareMenu')
        ok(share_open, f'{name}: share menu fallback visible (no Web Share)')
        if share_open:
            wa=pg.get_attribute('#shareMenu a[href*="wa.me"]','href') or ''
            ok('wa.me/?text=' in wa and '966569146444' not in wa, f'{name}: share WhatsApp has no business number ({wa[:80]})')
            ok('wall-concrete-saw' in wa, f'{name}: share link includes item URL')
        pg.keyboard.press('Escape')
        # no admin/storage
        ls=pg.evaluate("[localStorage.length,Object.keys(sessionStorage)]"); ok(ls[0]==0 and 'rw_name' not in ls[1],f'{name}: no localStorage, session={ls[1]}')
        pg.goto(BASE, wait_until='networkidle')
        # price on request
        pg.fill('#q','كمبروسر مع عامل'); pg.wait_for_timeout(300)
        h=pg.get_attribute('.card a.btn-wa','href'); ok('wa.me/966569146444?text=' in h,f'{name}: on-request item inquiry link')
        pg.fill('#q','')
        # images
        pg.evaluate("window.scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(1500)
        for y in range(0,60000,900): pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(40)
        pg.wait_for_timeout(1000)
        st=pg.evaluate("[...document.querySelectorAll('.card-img img')].map(i=>i.complete&&i.naturalWidth>0)")
        ph=pg.locator('.card-img .ph').count()
        ok(all(st),f'{name}: all {len(st)} <img> loaded; {ph} placeholder(s)')
        ok(pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"),f'{name}: no horizontal overflow')
        ok(not errs,f'{name}: console clean {errs[:3]}'); ok(not bad,f'{name}: no 4xx/5xx {bad[:3]}')
        # descriptions
        pg.fill('#q','منشار خرسانة للجدران'); pg.wait_for_timeout(700)
        ok(pg.locator('.card .desc').count()>=1 and 'قص' in (pg.locator('.card .desc').first.text_content() or ''), f'{name}: card has description')
        pg.fill('#q','')
        # floating WA
        fab=pg.locator('.fab-wa')
        ok(fab.count()==1 and 'wa.me/966569146444' in (fab.get_attribute('href') or ''), f'{name}: floating WhatsApp')
        # no fake popular section
        ok(pg.locator('text=الأكثر طلباً').count()==0, f'{name}: no fake popular section')
        # nav/footer links
        for href,label in [('about.html','من نحن'),('terms.html','الشروط'),('privacy.html','سياسة الخصوصية')]:
            ok(pg.locator(f'a[href="{href}"]').count()>=1, f'{name}: link {href}')
        # placeholders remain
        ok(pg.locator('.tbd').count()==0, f'{name}: no leftover VAT/CR placeholders on home ({pg.locator(".tbd").count()})')
        ok('شارع الثلاثين' in pg.inner_text('body') and 'الفيصلية الجنوبية' in pg.inner_text('body'), f'{name}: Google address shown')
        ok(pg.locator('a[href*="place_id:ChIJkxWvKRCtqRURklfcXddbTkQ"]').count()>=1, f'{name}: Maps listing link')
        ok(pg.locator('iframe[src*="maps.google.com"]').count()>=1, f'{name}: embedded map')
        ok('4.4' in pg.inner_text('body') and '45' in pg.inner_text('body'), f'{name}: Google rating 4.4 / 45')
        ok('شركة رقم واحد للمقاولات' in pg.inner_text('body'), f'{name}: legal name shown')
        ok('1009099827' in pg.inner_text('body') and '312528871700003' in pg.inner_text('body'), f'{name}: CR and VAT numbers')
        ok('الأسعار غير شاملة ضريبة القيمة المضافة 15٪' in pg.inner_text('body'), f'{name}: prices exclude VAT 15%')
        ok(pg.locator('a[href="tel:+966545444125"]').count()>=1, f'{name}: second call number tel link ({pg.locator("a[href=\"tel:+966545444125\"]").count()})')
        ok(pg.locator('a[href="tel:+966569146444"]').count()>=1, f'{name}: WhatsApp/call tel link')
        ok('0545444125' in pg.inner_text('body') and '0569146444' in pg.inner_text('body'), f'{name}: both numbers shown')


        ok(pg.locator('a.lang-link[hreflang=en]').count()>=1, f'{name}: language toggle to EN')
        ok(pg.locator('link[hreflang=en]').count()>=1 and pg.locator('link[hreflang=ar]').count()>=1, f'{name}: hreflang tags')

        pg.goto(BASE+('#' if False else ''),wait_until='networkidle'); pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(400)
        if SHOTS:
            pg.screenshot(path=f'{SHOTS}/{name}-home.png')
            if not mob: pg.screenshot(path=f'{SHOTS}/{name}-home-full.png',full_page=True)
        ctx.close()

    # PWA + static pages (once)
    ctx=b.new_context(viewport={'width':1366,'height':900},locale='ar-SA')
    pg=ctx.new_page(); cons=[]
    pg.on('console', lambda m: cons.append(m.text) if m.type=='error' else None)
    r=pg.goto(BASE,wait_until='networkidle')
    man=pg.evaluate("""async () => {
      const href=document.querySelector('link[rel=manifest]')?.href;
      if(!href) return {ok:false,why:'no link'};
      const res=await fetch(href); const j=await res.json();
      return {ok:res.ok, href, name:j.name, short:j.short_name, dir:j.dir, lang:j.lang, display:j.display, icons:(j.icons||[]).length, start:j.start_url, theme:j.theme_color};
    }""")
    ok(man.get('ok') and man.get('dir')=='rtl' and man.get('lang')=='ar' and man.get('display')=='standalone' and man.get('icons',0)>=2,
       f"manifest ok {man}")
    sw=pg.evaluate("""async () => {
      if(!('serviceWorker' in navigator)) return {ok:false,why:'no api'};
      const deadline=Date.now()+8000;
      while(Date.now()<deadline){
        const r=await navigator.serviceWorker.getRegistration();
        if(r && (r.active || r.installing || r.waiting)) return {ok:true, scope:r.scope, state:(r.active||r.installing||r.waiting).state};
        await new Promise(res=>setTimeout(res,200));
      }
      return {ok:false,why:'timeout'};
    }""")
    ok(sw.get('ok'), f"service worker registered {sw}")
    # manifest + icon urls actually 200
    import urllib.request
    base=BASE if BASE.endswith('/') else BASE+'/'
    for path,label in [('manifest.webmanifest','manifest file'),('sw.js','sw.js'),('robots.txt','robots.txt'),('sitemap.xml','sitemap.xml'),('about.html','about'),('terms.html','terms'),('privacy.html','privacy'),('credits.html','credits'),('assets/icons/icon-192.png','icon-192')]:
        req=urllib.request.Request(base+path, method='GET')
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                code=resp.status; body=resp.read()
        except Exception as e:
            code,body=0,b''
            print('fetch err',path,e)
        ok(code==200 and len(body)>50, f'GET {label} {code} {len(body)}b')
    # pages content
    for path,needle in [('about.html','من نحن'),('terms.html','يُحدد لاحقاً'),('privacy.html','لا نخزّنه'),('credits.html','مصادر الصور')]:
        pg.goto(base+path, wait_until='networkidle')
        ok(pg.get_attribute('html','lang')=='ar' and pg.get_attribute('html','dir')=='rtl', f'{path}: lang/dir')
        ok(needle in pg.inner_text('body'), f'{path}: has {needle}')
        ok((path=='terms.html' and pg.locator('.tbd').count()>=1) or (path!='terms.html' and 'يُحدد لاحقاً' not in path), f'{path}: terms keep later-placeholders ({pg.locator(".tbd").count()})')
        ok(pg.locator('a[href="about.html"]').count()>=1 and pg.locator('a[href="privacy.html"]').count()>=1, f'{path}: footer/nav links')
        ok(pg.locator('.fab-wa').count()==1, f'{path}: fab')
        ok(not cons, f'{path}: console {cons[:2]}')
        cons.clear()
    # sitemap lists pages, robots has sitemap
    sm=urllib.request.urlopen(base+'sitemap.xml', timeout=20).read().decode()
    rb=urllib.request.urlopen(base+'robots.txt', timeout=20).read().decode()
    ok(all(u in sm for u in ['about.html','terms.html','privacy.html','raqam-wahed-rental/']), 'sitemap lists pages')
    ok('item/wall-concrete-saw.html' in sm and 'en/item/wall-concrete-saw.html' in sm and sm.count('<loc>')>=214, f'sitemap has item+en pages ({sm.count("<loc>")} locs)')
    ok('Sitemap:' in rb and 'raqam-wahed-rental/sitemap.xml' in rb, 'robots points to sitemap')
    # English site + item page
    r=pg.goto(base+'en/', wait_until='networkidle')
    ok(r.status==200, 'en/: status 200')
    ok(pg.get_attribute('html','lang')=='en' and pg.get_attribute('html','dir')=='ltr', 'en/: lang=en dir=ltr')
    ok(pg.locator('.card').count()==102, f'en/: 102 cards ({pg.locator(".card").count()})')
    ok(pg.locator('a.lang-link[hreflang=ar]').count()>=1, 'en/: toggle to Arabic')
    ok('30th Street' in pg.inner_text('body') and 'Al-Faisaliyyah' in pg.inner_text('body'), 'en/: address in English')
    pg.fill('#q','generator'); pg.wait_for_timeout(300)
    ok(pg.locator('.card').count()==12, f'en/: search generator -> {pg.locator(".card").count()}')
    pg.goto(base+'en/item/wall-concrete-saw.html', wait_until='networkidle')
    ok(pg.get_attribute('html','lang')=='en' and pg.get_attribute('html','dir')=='ltr', 'en item: lang/dir')
    ok(pg.locator('h1').inner_text().strip()=='Wall concrete saw', f'en item: title {pg.locator("h1").inner_text()}')
    pg.fill('#fStart','2030-01-10'); pg.fill('#fEnd','2030-01-12')
    pg.dispatch_event('#fStart','change'); pg.dispatch_event('#fEnd','change')
    pg.fill('#fName','Test'); pg.fill('#fLoc','Tabuk')
    t=pg.inner_text('#sum'); ok('900' in t and '135' in t and '1,035' in t, f'en item: 3 days x300 = 900 + VAT 135 = 1,035 ({t.replace(chr(10)," | ")})')
    href=pg.get_attribute('#waBtn','href'); msg=urllib.parse.unquote(href.split('text=')[1])
    print('EN MSG', msg)
    ok(all(s in msg for s in ['Wall concrete saw','2030-01-10','2030-01-12','3 days','900','135','1,035','Test','Tabuk']), 'en item: English WhatsApp message has subtotal/VAT/total')
    ok('أيام' not in msg and 'مرحبا' not in msg, 'en item: message is not Arabic')
    # SW registration from nested item path should still hit site root
    sw=pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r&&r.scope||'')")
    ok('/raqam-wahed-rental/' in (sw or '') or sw.endswith('/') , f'item page SW scope {sw}')
    ok(not cons, f'en item: console {cons[:3]}')
    if SHOTS:
        pg.screenshot(path=f'{SHOTS}/en-item.png')
        pg.goto(base+'en/', wait_until='networkidle')
        pg.screenshot(path=f'{SHOTS}/en-home.png')
        pg.goto(base+'item/wall-concrete-saw.html', wait_until='networkidle')
        pg.screenshot(path=f'{SHOTS}/ar-item.png')
    ctx.close()
    b.close()
print(len(res),'passed',len(fail),'failed'); sys.exit(1 if fail else 0)
