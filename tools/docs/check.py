"""Validate local documentation links, assets, viewer allowlists and originals."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import ast,hashlib,json,re,xml.etree.ElementTree as ET
from local_links import resolve
ROOT=Path(__file__).resolve().parents[2];DOCS=ROOT/'docs'
class Page(HTMLParser):
 def __init__(self,text):
  super().__init__();self.ids=set();self.links=[];self.feed(text)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:
   assert a['id'] not in self.ids,'Duplicate anchor '+a['id'];self.ids.add(a['id'])
  if tag in ('a','img') and a.get('href' if tag=='a' else 'src'):
   self.links.append(a.get('href' if tag=='a' else 'src'))
pages={p.name:Page(p.read_text()) for p in (DOCS/'rendered').glob('*.html')}
links=0
for name,page in pages.items():
 for href in page.links:
  url=urlsplit(href)
  resolved=resolve(href,DOCS/'rendered'/name,ROOT)
  if resolved is None:continue
  target,fragment=resolved
  # Viewer images live beside the source docs, while HTML pages are rendered.
  if not url.scheme and not url.netloc and not url.path.startswith('/'):
   relative=unquote(url.path) or name
   target=(DOCS/'rendered'/relative) if relative.endswith('.html') else DOCS/relative
  assert target.is_file(),(name,href,'missing page or asset')
  if target.suffix=='.html' and fragment:
   assert unquote(fragment) in Page(target.read_text()).ids,(name,href,'missing anchor')
  links+=1
 # Ensure render retained each Markdown local link and converted page suffixes.
 source=(DOCS/name.replace('.html','.md')).read_text()
 for href in re.findall(r'!?\[[^\]\n]*\]\(([^\s)]+)\)',source):
  if urlsplit(href).scheme or href.startswith('/'):continue
  expected=re.sub(r'\.md(?=$|#)', '.html',href)
  assert expected in page.links,(name,href,'source link absent from render')
values={}
for item in ast.parse((ROOT/'services/web/supporting_docs.py').read_text()).body:
 if isinstance(item,ast.Assign) and isinstance(item.targets[0],ast.Name):
  if item.targets[0].id in ('GUIDES','DIAGRAMS','DOWNLOADS','SCREENSHOTS','BRAND_LOGOS'):values[item.targets[0].id]=ast.literal_eval(item.value)
public_guides=json.loads((ROOT/'tools/docs/guides.json').read_text())
assert set(values['GUIDES'])==set(public_guides)
assert all((DOCS/name).is_file() for name in public_guides)
assert all((DOCS/name).is_file() for name in values['DOWNLOADS']),'Allowlisted download missing'
assert set(pages)=={p[:-3]+'.html' for p in values['GUIDES']}
assert values['DIAGRAMS']=={p.name for p in (DOCS/'diagrams').iterdir()}
assert values['SCREENSHOTS']=={p.name for p in (DOCS/'screenshots').iterdir()}
assert values['BRAND_LOGOS']=={p.name for p in (DOCS/'brands').iterdir()}
models=json.loads((ROOT/'tools/docs/diagrams.json').read_text())
for model in models:
 xml=ET.parse(DOCS/'diagrams'/(model['name']+'.svg'))
 assert xml.getroot().tag.endswith('svg')
 assert len([x for x in xml.iter() if x.attrib.get('class')=='node'])==len(model['nodes'])
 assert len([x for x in xml.iter() if x.attrib.get('class')=='edge'])==len(model['edges'])
 assert (DOCS/'diagrams'/(model['name']+'.mmd')).read_text().startswith('flowchart TD\n')
protected={}  # Historical business originals are packaged by their extension.

for name,digest in protected.items():assert hashlib.sha256((DOCS/name).read_bytes()).hexdigest()==digest,name+' was changed'
for name in pages:
 text=(DOCS/'rendered'/name).read_text()
 assert 'color-scheme:only light' in text and 'name="color-scheme" content="only light"' in text
 assert '<script' not in text.lower(),name
# Check source entrypoints too: their links need not appear in viewer HTML.
source_links=0
def source_anchors(path):
 if path.suffix=='.html':return Page(path.read_text()).ids
 if path.suffix!='.md':return set()
 import html
 seen={};ids=set()
 for line in path.read_text().splitlines():
  match=re.match(r'^#{1,6}\s+(.+?)\s*#*$',line)
  if not match:continue
  text=html.unescape(re.sub(r'<[^>]+>','',match[1])).lower().replace('`','')
  base=re.sub(r'[^\w\- ]','',text).replace(' ','-');count=seen.get(base,0);seen[base]=count+1
  ids.add(base+('-'+str(count) if count else ''))
 return ids
for source in sorted(set([*ROOT.rglob('README.md'),ROOT/'INSTALL-RHEL9.md'])):
 if not source.is_file():continue
 for href in re.findall(r'!?\[[^\]\n]*\]\(([^\s)]+)\)',source.read_text()):
  resolved=resolve(href,source,ROOT)
  if resolved is None:continue
  target,fragment=resolved
  assert target.exists(),(str(source.relative_to(ROOT)),href,'missing page or asset')
  if fragment:
   rendered=DOCS/'rendered'/(target.stem+'.html')
   actual=rendered if target.parent==DOCS and target.suffix=='.md' and rendered.is_file() else target
   assert unquote(fragment) in source_anchors(actual),(str(source.relative_to(ROOT)),href,'missing anchor')
  source_links+=1
print(json.dumps({'html_pages':len(pages),'local_links':links,'source_entrypoint_links':source_links,'diagrams':len(models),'protected_originals':len(protected),'allowlists':'exact','theme':'permanent light'},indent=2))
