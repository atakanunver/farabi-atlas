"""Atlas wiki: kaynak getir, Ollama ile yaz, AGY ile denetle ve kaydet."""
import argparse
import datetime as dt
import json
import logging
import os
from pathlib import Path
import sqlite3
import ssl
import subprocess
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get('ATLAS_WIKI_DB', ROOT / 'var/wiki.db'))
CATALOG = ROOT / 'public/data/catalog.json'
HEADERS = {'User-Agent': 'FarabiAtlas/1.0 (educational geography atlas)'}
# Kablolu MEB hattı SSL-inceleme yapıyor; MEB CA'sında AKI yok, Python katı X509 kipinde reddediyor
# (2026-11-11'den beri 4G proxy'si yok): sistem CA (MEB CA kurulu) + katı kip kapalı, zincir doğrulanır.
SSL_BAGLAM = ssl.create_default_context(cafile='/etc/ssl/certs/ca-certificates.crt')
SSL_BAGLAM.verify_flags &= ~ssl.VERIFY_X509_STRICT

def init(db):
 db.execute('CREATE TABLE IF NOT EXISTS articles (feature_id TEXT PRIMARY KEY, status TEXT NOT NULL, summary TEXT, body TEXT, sources TEXT, updated TEXT NOT NULL, error TEXT)')
 db.commit()

def request(url, data=None, timeout=60):
 headers = dict(HEADERS)
 if data is not None: headers['Content-Type'] = 'application/json'
 req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=headers)
 with urllib.request.urlopen(req, timeout=timeout, context=SSL_BAGLAM) as response: return json.load(response)

def generate(feature):
 p = feature['properties']
 query = p['name_tr'] + (' (il)' if p['type']=='province' else '')
 title = urllib.parse.quote(query.replace(' ', '_'), safe='')
 source = request('https://tr.wikipedia.org/api/rest_v1/page/summary/' + title)
 text = source.get('extract', '')
 url = source.get('content_urls', {}).get('desktop', {}).get('page', '')
 if source.get('type') != 'standard' or not url.startswith('https://tr.wikipedia.org/'):
  raise ValueError('Kaynak eksik veya anlam ayrımı var')
 # Giriş özeti kısa olan maddelerde de sayfanın metnini kullan; model yalnız bu metne dayanır.
 params=urllib.parse.urlencode({'action':'query','prop':'extracts','explaintext':1,'exchars':12000,'redirects':1,'format':'json','titles':source.get('title',query)})
 page=request('https://tr.wikipedia.org/w/api.php?'+params)
 pages=page.get('query',{}).get('pages',{})
 text=next(iter(pages.values()),{}).get('extract','')
 if len(text)<100:raise ValueError('Kaynak metni yetersiz')
 prompt = ('Yalnız verilen kaynak metne dayanarak lise için Türkçe kısa özet ve ayrıntı yaz. '
           'Her cümle kaynakta açıkça bulunmalı; çıkarım, yorum veya kaynakta geçmeyen tek bir bilgi ekleme. '
           'Belirsizsen kısa yaz. JSON: {"summary":"...","body":"..."}.\n'
           f"Nesne: {p['name_tr']} tür: {p['type']} koordinat: {p['center']}\nKaynak: {text}")
 result = request('http://127.0.0.1:11434/api/generate', {'model':'farabi','prompt':prompt,'stream':False,'think':False,'format':'json'}, 300)
 article = json.loads(result['response'])
 if not all(isinstance(article.get(k), str) and article[k].strip() for k in ('summary','body')): raise ValueError('Geçersiz Ollama çıktısı')
 review = ('Coğrafya maddesini kaynakla karşılaştır. Nesne adı, türü ve konumu uyuşmalı; '
           'kaynakta desteklenmeyen herhangi bir iddia varsa reddet. Sadece JSON döndür: '
           '{"approved":true veya false,"reason":"gerekçe"}. Araç kullanma.\n'
           f'Nesne: {json.dumps(p, ensure_ascii=False)}\nKaynak: {text}\nMadde: {json.dumps(article, ensure_ascii=False)}')
 schema = '{"type":"object","required":["approved","reason"],"properties":{"approved":{"type":"boolean"},"reason":{"type":"string"}}}'
 proc = subprocess.run(['/home/ata/.local/bin/agy','-p',review,'--output-format','json','--json-schema',schema,'--mode','plan','--print-timeout','300s'],cwd='/tmp',capture_output=True,text=True,timeout=330,check=True)
 response = json.loads(proc.stdout)
 decision = response.get('structured_output') or json.loads(response.get('response',''))
 if decision.get('approved') is not True: raise ValueError('AGY reddetti: '+str(decision.get('reason',''))[:300])
 return article, [{'title':source.get('title', p['name_tr'])+' — Vikipedi', 'url':url}]

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=10);parser.add_argument('--id',action='append');parser.add_argument('--retry',action='store_true');parser.add_argument('--anytime',action='store_true');args=parser.parse_args()
 logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
 DB.parent.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(DB,timeout=10) as db:
  init(db)
  features=json.loads(CATALOG.read_text())['features'];processed=0
  if args.retry:
   known={r[0] for r in db.execute('SELECT feature_id FROM articles')}
   features.sort(key=lambda f:f['properties']['id'] in known)
  for feature in features:
   p=feature['properties'];fid=p['id']
   if args.id and fid not in args.id: continue
   row=db.execute('SELECT status FROM articles WHERE feature_id=?',(fid,)).fetchone()
   if row and (row[0]=='published' or not args.retry): continue
   hour=dt.datetime.now(ZoneInfo('Europe/Istanbul')).hour
   if not args.anytime and 8<=hour<17: logging.info('Ders saati: üretim durdu');break
   try:
    article,sources=generate(feature);status='published';error=None
    summary,body=article['summary'],article['body'];logging.info('%s yayımlandı',fid)
   except Exception as e:
    status='failed';error=str(e)[:500];summary=body=None;sources=[];logging.error('%s: %s',fid,error)
   db.execute('INSERT OR REPLACE INTO articles VALUES (?,?,?,?,?,?,?)',(fid,status,summary,body,json.dumps(sources,ensure_ascii=False),dt.datetime.now(dt.timezone.utc).isoformat(),error));db.commit()
   processed+=1
   if processed>=args.limit:break
   time.sleep(2)

if __name__=='__main__': main()
