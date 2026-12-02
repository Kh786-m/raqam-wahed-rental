import json,re,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from descriptions import DESC
from en_items import EN, CAT_EN
raw=[i for i in json.load(open('tools/raw_items.json')) if i['cat']]
dl=json.load(open('tools/dl.json'))
CAT={
 'hadm':'معدات الهدم والتكسير','floor':'جلي وتلميع الأرضيات','gen':'مولدات الكهرباء','power':'الطاقة والإضاءة',
 'air':'الضغط والهواء','road':'الدك والرصف والإسفلت','pump':'المضخات والسباكة','weld':'اللحام والحديد والقص',
 'build':'معدات إنشائية ورفع','misc':'عدد وأدوات متنوعة','crew':'معدة + عامل'}
amap={}
def put(key,idx):
    for i in idx: amap[i]=key
put('hadm',range(1,16)); put('floor',range(16,23))
put('gen',list(range(23,34))+[35]); put('power',[34,36,96])
put('air',range(37,44)); put('road',[44,45,46,47,48,49,52,53])
put('pump',[55,56,57,60,61,63,64,69,72,74,75,80,87])
put('weld',[62,76,77,78,79,81,82,88,89,93])
put('build',[50,51,54,59,65,66,67,70,71,83,84,85,94,95])
put('misc',[58,68,73,86,90,91,92]); put('crew',range(97,103))
skip={0}  # duplicate "ماكينة جلي سيراميك" under demolition (100 SAR); Khaled confirmed the floors item at 60 SAR
NAME_FIX={'ماكنسة شفط':'مكنسة شفط','ماكينة تسينن':'ماكينة تسنين'}
IMG_OVERRIDE={5:46}   # منشار خرسانة أرضي had a floor-polisher photo; reuse the floor-saw photo
items=[];imgmap={};
import os
os.makedirs('assets/img',exist_ok=True)
for n,i in enumerate(raw):
    if n in skip: continue
    assert n in amap,(n,i['name'])
    price=None if 'حسب الطلب' in i['lines'][3] else int(re.sub(r'\D','',i['lines'][3]))
    src_idx=IMG_OVERRIDE.get(n,n)
    u=raw[src_idx]['img']; h=dl[u][0]
    img=None
    if h not in imgmap:
        try:
            im=Image.open('img-src/'+h).convert('RGB')
            if im.size[0]>20:
                im.thumbnail((640,640)); fn=f'{h}.webp'; im.save('assets/img/'+fn,'WEBP',quality=80,method=6); imgmap[h]=fn
            else: imgmap[h]=None
        except Exception: imgmap[h]=None
    img=imgmap[h]
    name=NAME_FIX.get(i['name'],i['name'])
    desc=DESC[name]; en=EN[name]
    items.append({'id':len(items)+1,'name':name,'nameEn':en['name'],'slug':en['slug'],'cat':CAT[amap[n]],'catEn':CAT_EN[CAT[amap[n]]],'price':price,'img':img,'desc':desc,'descEn':en['desc']})
order=list(CAT.values())
cats=[{'name':c,'nameEn':CAT_EN[c],'count':sum(1 for x in items if x['cat']==c)} for c in order]
print(cats)
js='window.CATALOG='+json.dumps({'categories':cats,'items':items},ensure_ascii=False,separators=(',',':'))+';'
open('assets/catalog.js','w').write(js)
print(len(items),len(cats),[ (c['name'],c['count']) for c in cats], sum(1 for x in items if not x['img']))
