import pathlib,json,re,warnings,hashlib
from bs4 import BeautifulSoup,XMLParsedAsHTMLWarning
from pypdf import PdfReader
import pandas as pd
warnings.filterwarnings('ignore',category=XMLParsedAsHTMLWarning)
P=pathlib.Path(__file__).resolve().parent;manifest=json.loads((P/'document_manifest.json').read_text());facts=[];statements=[];corpus=[]
def num(txt):
 txt=txt.strip().replace(',','').replace('$','').replace('\xa0','').replace(' ','');neg=txt.startswith('(')
 txt=txt.strip('()').replace('—','0').replace('–','0')
 if txt in ['','-']:return 0.
 v=float(txt);return -v if neg else v
for j in manifest:
 if j['status']!='downloaded':continue
 path=pathlib.Path(j['local_path']);stem=path.stem
 try:
  if path.suffix=='.pdf':
   reader=PdfReader(path);texts=[]
   for i,page in enumerate(reader.pages):
    text=page.extract_text() or '';texts.append(text);corpus.append({'ticker':j['ticker'],'document':stem,'locator':f'page_{i+1}','source_url':j['url'],'source_type':j.get('source_type','issuer_or_document_manifest'),'text':text})
   (P/'evidence'/f'{stem}.txt').write_text('\n\n'.join(texts));continue
  soup=BeautifulSoup(path.read_bytes(),'lxml');contexts={}
  for cx in soup.find_all(lambda t:t.name and t.name.lower().endswith('context')):
   dim=cx.find(lambda t:t.name and ('explicitmember' in t.name.lower() or 'typedmember' in t.name.lower()))
   find=lambda suffix:cx.find(lambda t:t.name and t.name.lower().endswith(suffix))
   end=find('enddate');instant=find('instant');start=find('startdate')
   contexts[cx.get('id')]={'start':start.get_text() if start else '', 'end':end.get_text() if end else instant.get_text() if instant else '', 'dimensional':dim is not None}
  for x in soup.find_all(lambda t:t.name and 'nonfraction' in t.name.lower()):
   cx=contexts.get(x.get('contextref'),{})
   if not cx or cx['dimensional'] or 'usd' not in x.get('unitref','').lower():continue
   try:v=num(x.get_text())*(10**int(x.get('scale','0')));v=-abs(v) if x.get('sign')=='-' else v
   except Exception:continue
   facts.append({'ticker':j['ticker'],'accession':j.get('accession',''),'filed':j['filed'],'tag':x.get('name'),'value':v,'id':x.get('id',''),'context':x.get('contextref'),'decimals':x.get('decimals',''),'scale':x.get('scale','0'),**cx,'source_url':j['url']})
  # Locate the consolidated statement, preserving visible expense polarity independent of concept balance conventions.
  for tb in (soup.find_all('table') if j['ticker']=='KLAC' else []):
   text=tb.get_text(' ',strip=True)
   if 'Research and development' not in text or 'Selling' not in text or 'Income before income taxes' not in text:continue
   rows=[]
   for tr in tb.find_all('tr'):
    xs=tr.find_all(lambda t:t.name and 'nonfraction' in t.name.lower());nums=[]
    for x in xs:
     cx=contexts.get(x.get('contextref'),{})
     if cx.get('dimensional') or not cx:continue
     label=tr.get_text(' ',strip=True)
     try:
      v=abs(num(x.get_text()))*(10**int(x.get('scale','0')))
      # Identify parenthetical negatives from nearest cell; other expense (income) has visible polarity.
      cell=x.find_parent('td');display=cell.get_text(' ',strip=True) if cell else x.get_text()
      if '(' in display and ')' in display:v=-v
     except Exception:continue
     rows.append({'tag':x.get('name'),'start':cx.get('start'),'end':cx.get('end'),'value_display':v,'label':label[:200],'source_url':j['url'],'id':x.get('id',''),'accession':j['accession'],'filed':j['filed']})
   statements.extend(rows);break
  # Text chunks for evidence retrieval; skip hidden XBRL resources.
  for x in soup.find_all(['script','style'])+soup.find_all(lambda t:t.name and ('hidden' in t.name.lower() or 'resources' in t.name.lower())):x.decompose()
  text=soup.get_text(' ',strip=True);(P/'evidence'/f'{stem}.txt').write_text(text)
  for k in range(0,len(text),5000):corpus.append({'ticker':j['ticker'],'document':stem,'locator':f'char_{k}_{min(k+5000,len(text))}','source_url':j['url'],'source_type':j.get('source_type','issuer_or_document_manifest'),'text':text[k:k+5000]})
 except Exception as e:print(stem,'PARSE_FAILED',str(e),flush=True)
pd.DataFrame(facts).drop_duplicates(['accession','tag','start','end','value']).to_csv(P/'issuer_ixbrl_facts.csv',index=False);pd.DataFrame(statements).to_csv(P/'kla_income_statement_cells.csv',index=False)
with (P/'narrative_chunks.jsonl').open('w') as out:
 for row in corpus:out.write(json.dumps(row,ensure_ascii=False)+'\n')
print('facts',len(facts),'statement cells',len(statements),'corpus chunks',len(corpus),flush=True)
