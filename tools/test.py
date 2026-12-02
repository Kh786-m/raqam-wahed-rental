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
        pg.on('response',lambda r:bad.append((r.status,r.url)) if r.status>=400 else None)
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
        # modal calc
        pg.fill('#q','منشار خرسانة للجدران'); pg.wait_for_timeout(300)
        pg.locator('.card [data-open]').last.click(); pg.wait_for_selector('#itemDlg[open]')
        pg.fill('#fStart','2030-01-10'); pg.fill('#fEnd','2030-01-12')
        pg.dispatch_event('#fStart','change'); pg.dispatch_event('#fEnd','change')
        pg.fill('#fName','اختبار'); pg.fill('#fLoc','تبوك - حي الاختبار')
        t=pg.inner_text('#sum'); ok('900' in t,f'{name}: 3 days x300 = 900 ({t.replace(chr(10)," | ")})')
        pg.check('#fDel'); pg.check('#fOp'); t=pg.inner_text('#sum')
        ok('1,450' in t,f'{name}: +delivery+operator = 1,450')
        href=pg.get_attribute('#waBtn','href'); ok(href.startswith('https://wa.me/966569146444?text='),f'{name}: wa link prefix')
        msg=urllib.parse.unquote(href.split('text=')[1]); print(msg)
        ok(all(s in msg for s in ['منشار خرسانة للجدران','2030-01-10','2030-01-12','3 أيام','1,450','اختبار','حي الاختبار']),f'{name}: message has item/dates/days/total/name/loc')
        # bad date
        pg.fill('#fStart','2030-01-15'); pg.dispatch_event('#fStart','change'); t=pg.input_value('#fEnd'); ok(t=='2030-01-15',f'{name}: end auto-follows start')
        pg.click('#addBtn'); pg.keyboard.press('Escape'); ok(pg.inner_text('#cartCount2')=='1',f'{name}: cart badge 1')
        if SHOTS and name=='mobile':
            pass
        pg.click('#openCart2' if mob else '#openCart'); pg.wait_for_selector('#cartDlg[open]')
        href=pg.get_attribute('#cartDlg #waBtn','href'); ok('wa.me/966569146444' in href,f'{name}: cart wa link')
        pg.keyboard.press('Escape')
        # no admin/storage
        ls=pg.evaluate("[localStorage.length,Object.keys(sessionStorage)]"); ok(ls[0]==0 and 'rw_name' not in ls[1],f'{name}: no localStorage, session={ls[1]}')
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
        pg.fill('#q','منشار خرسانة للجدران'); pg.wait_for_timeout(300)
        ok(pg.locator('.card .desc').count()>=1 and 'قص' in pg.locator('.card .desc').first.inner_text(), f'{name}: card has description')
        pg.locator('.card [data-open]').first.click(); pg.wait_for_selector('#itemDlg[open]')
        ok('قص' in pg.inner_text('#itemDlg .item-desc'), f'{name}: modal description')
        pg.keyboard.press('Escape')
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
        ok(pg.locator('.tbd').count()>=4, f'{name}: placeholders present ({pg.locator(".tbd").count()})')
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
    for path,label in [('manifest.webmanifest','manifest file'),('sw.js','sw.js'),('robots.txt','robots.txt'),('sitemap.xml','sitemap.xml'),('about.html','about'),('terms.html','terms'),('privacy.html','privacy'),('assets/icons/icon-192.png','icon-192')]:
        req=urllib.request.Request(base+path, method='GET')
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                code=resp.status; body=resp.read()
        except Exception as e:
            code,body=0,b''
            print('fetch err',path,e)
        ok(code==200 and len(body)>50, f'GET {label} {code} {len(body)}b')
    # pages content
    for path,needle in [('about.html','من نحن'),('terms.html','يُحدد لاحقاً'),('privacy.html','لا نخزّنه')]:
        pg.goto(base+path, wait_until='networkidle')
        ok(pg.get_attribute('html','lang')=='ar' and pg.get_attribute('html','dir')=='rtl', f'{path}: lang/dir')
        ok(needle in pg.inner_text('body'), f'{path}: has {needle}')
        ok(pg.locator('.tbd').count()>=1 or path=='privacy.html', f'{path}: placeholders or privacy-ok ({pg.locator(".tbd").count()})')
        ok(pg.locator('a[href="about.html"]').count()>=1 and pg.locator('a[href="privacy.html"]').count()>=1, f'{path}: footer/nav links')
        ok(pg.locator('.fab-wa').count()==1, f'{path}: fab')
        ok(not cons, f'{path}: console {cons[:2]}')
        cons.clear()
    # sitemap lists pages, robots has sitemap
    sm=urllib.request.urlopen(base+'sitemap.xml', timeout=20).read().decode()
    rb=urllib.request.urlopen(base+'robots.txt', timeout=20).read().decode()
    ok(all(u in sm for u in ['about.html','terms.html','privacy.html','raqam-wahed-rental/']), 'sitemap lists pages')
    ok('Sitemap:' in rb and 'raqam-wahed-rental/sitemap.xml' in rb, 'robots points to sitemap')
    ctx.close()
    b.close()
print(len(res),'passed',len(fail),'failed'); sys.exit(1 if fail else 0)
