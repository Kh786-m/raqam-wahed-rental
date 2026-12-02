from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    pg=b.new_page(viewport={"width":1366,"height":900},locale="ar-SA")
    pg.goto("https://prudent-prime-gear-rent.base44.app",wait_until="networkidle",timeout=60000)
    pg.wait_for_timeout(2000)
    for y in range(0,40000,700):
        pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(120)
    pg.wait_for_timeout(2500)
    items=pg.evaluate("""()=>[...document.querySelectorAll('h3')].map(h=>{
      const card=h.closest('div.rounded-2xl'); if(!card) return null;
      const img=card.querySelector('img');
      const t=card.innerText.split('\\n').map(s=>s.trim()).filter(Boolean);
      const wa=card.querySelector('a[href*="wa.me"]'); const tel=card.querySelector('a[href^="tel:"]');
      return {name:h.innerText.trim(),cat:h.parentElement.querySelector('span')?.innerText.trim(),
        lines:t, img:img?img.src:null, loaded:img?img.complete&&img.naturalWidth>0:null, nw:img?img.naturalWidth:null,
        tel:tel?tel.getAttribute('href'):null}}).filter(Boolean)""")
    json.dump(items,open('raw_items.json','w'),ensure_ascii=False,indent=1)
    print(len(items), sum(1 for i in items if i['img']), sum(1 for i in items if i['loaded']))
    from collections import Counter
    print(Counter(i['cat'] for i in items))
    print(Counter(i['tel'] for i in items))
    # odd lines
    for i in items:
        if i['lines'][2:3]!=['السعر اليومي'] : print(i['lines'])
    b.close()
