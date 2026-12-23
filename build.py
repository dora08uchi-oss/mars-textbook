from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from io import BytesIO
from urllib.request import urlopen
from PIL import Image
import base64,json,os,re
def attr(el,k):
 return next((v for a,v in el.attrib.items() if a.endswith('}'+k)),'')
def build(n,src):
 z=ZipFile(src)
 rel={x.get('Id'):x.get('Target') for x in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
 pics=[]
 def para(p):
  s=''
  for a in p.iter():
   tag=a.tag.split('}')[-1]
   if tag=='t':s+=a.text or ''
   if tag in ['br','tab']:s+='\n' if tag=='br' else ' '
   if tag=='blip':
    im=Image.open(BytesIO(z.read('word/'+rel[attr(a,'embed')])))
    im.thumbnail((1650,1900))
    b=BytesIO();im.save(b,'WEBP',quality=91,method=4)
    s+=' @'+str(len(pics))+' ';pics.append(base64.b64encode(b.getvalue()).decode())
  yes=any(attr(a,'val')=='green' or attr(a,'fill').lower() in ('dbf7de','00ff00') or attr(a,'val')=='05662b' for a in p.iter())
  return ('✓' if yes else '')+s.strip()
 a=[]
 for el in ET.fromstring(z.read('word/document.xml')).find('{*}body'):
  if el.tag.endswith('}p'):
   a.extend(x.strip() for x in para(el).splitlines() if x.strip())
  if el.tag.endswith('}tbl'):
   a.append([['\n'.join(filter(None,[para(p) for p in c.findall('{*}p')])) for c in row.findall('{*}tc')] for row in el.findall('{*}tr')])
 start=next(i for i,x in enumerate(a) if isinstance(x,str) and x.startswith('Инфобокс'))
 a=a[start-1:]
 print(n,len(pics),len(a),[i for i,x in enumerate(a) if isinstance(x,str) and x.startswith('✓')])
 assert len(pics)>0 and sum(str(x).startswith('Комментарий к верному') for x in a)>0
 data=json.dumps([n,a,pics],ensure_ascii=False).replace('<',r'\u003c')
 page=Path('reader.tpl').read_text(encoding='utf8').replace('ARTICLE_DATA',data)
 Path(str(n)+'.html').write_text(page,encoding='utf8',newline='\n')
ids=os.getenv('DOCS','').split()
if ids:assert len(ids)==5
first=os.getenv('FIRST_DOC','').strip()
for n in range(1 if first or not ids else 2,7):
 if ids:
  try:src=BytesIO(urlopen('https://docs.google.com/document/d/'+(first if n==1 else ids[n-2])+'/export?format=docx',timeout=40).read())
  except Exception:print('Unavailable',n);continue
 else:src=max((Path.home()/'Downloads').glob(str(n)+'. *.docx'),key=lambda p:p.stat().st_mtime)
 try:build(n,src)
 except Exception as e:
  if not ids:raise
  print('Keeping previous edition',n,type(e).__name__)
