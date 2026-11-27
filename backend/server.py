"""Standalone local preview and reusable Dijital Okul router."""
import json
import os
import secrets
import sqlite3
from pathlib import Path
from fastapi import FastAPI,APIRouter,Depends,HTTPException,Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from . import atlas

def make_router(identity,connect,classes,demo=False,independent=False):
 router=APIRouter(prefix='/api/atlas')
 async def connection():
  c=connect()
  try:yield c
  finally:c.close()
 async def form(request):
  f=await request.form()
  expected=getattr(request.state,'csrf','')
  if not expected or not secrets.compare_digest(str(f.get('csrf','')),expected):raise HTTPException(400,'Oturum doğrulaması başarısız; sayfayı yenileyin.')
  return f
 def checked(c,id,k):
  try:return atlas.load(c,id,k['id'])
  except KeyError:raise HTTPException(404,'Oturum bulunamadı.')
 @router.get('/context')
 async def context(request:Request,k=Depends(identity),c=Depends(connection)):
  return {'teacher':k['ad_soyad'],'classes':classes(c,k),'csrf':request.state.csrf,'demo':demo,'independent':independent}
 @router.get('/wiki/{feature_id}')
 async def wiki(feature_id:str,k=Depends(identity)):
  if not any(f['properties']['id']==feature_id for f in atlas.CATALOG):raise HTTPException(404,'Harita nesnesi bulunamadı.')
  lessons=atlas.ROOT/'public/data/mountain-lessons.json'
  lesson=json.loads(lessons.read_text()).get(feature_id) if lessons.is_file() else None
  path=Path(os.environ.get('ATLAS_WIKI_DB',str(atlas.ROOT/'var/wiki.db')))
  if not path.is_file():return {'status':'missing','lesson':lesson}
  with sqlite3.connect(f'{path.resolve().as_uri()}?mode=ro',uri=True) as db:
   try:row=db.execute("SELECT summary,body,sources,updated FROM articles WHERE feature_id=? AND status='published'",(feature_id,)).fetchone()
   except sqlite3.OperationalError:raise HTTPException(503,'Wiki veritabanı okunamadı.')
  return {'status':'published','summary':row[0],'body':row[1],'sources':json.loads(row[2]),'updated':row[3],'lesson':lesson} if row else {'status':'missing','lesson':lesson}
 @router.post('/sessions')
 async def start(request:Request,k=Depends(identity),c=Depends(connection)):
  f=await form(request)
  try:
   config=json.loads(str(f.get('config','{}')));class_name=str(f.get('className',''))
   if class_name not in classes(c,k):raise HTTPException(404,'Sınıf yetkisi bulunamadı.')
   return atlas.start(c,k['id'],class_name,config)
  except (ValueError,TypeError) as e:raise HTTPException(400,str(e))
 @router.get('/sessions')
 async def history(k=Depends(identity),c=Depends(connection)):
  return [dict(zip(('id','className','created','finished','score'),r)) for r in c.execute('SELECT id,class_name,created,finished,score FROM atlas_session WHERE teacher_id=? ORDER BY created DESC LIMIT 30',(k['id'],))]
 @router.get('/sessions/{id}')
 async def get(id:str,k=Depends(identity),c=Depends(connection)):return atlas.public(checked(c,id,k))
 @router.post('/sessions/{id}/action')
 async def action(id:str,request:Request,k=Depends(identity),c=Depends(connection)):
  f=await form(request);checked(c,id,k)
  try:return atlas.act(c,id,k['id'],str(f.get('action')),int(str(f.get('revision','-1'))),f.get('selected'))
  except (ValueError,TypeError) as e:raise HTTPException(400,str(e))
 return router

def standalone():
 independent=os.environ.get('ATLAS_STANDALONE')=='1'
 app=FastAPI(title='Farabi Atlas' if independent else 'Farabi Atlas — yerel geliştirme')
 db=Path(os.environ.get('ATLAS_DB',str(atlas.ROOT/'var/preview.db')));db.parent.mkdir(parents=True,exist_ok=True)
 def connect():return sqlite3.connect(db,timeout=10)
 with connect() as c:atlas.initialize(c)
 token=secrets.token_urlsafe(32)
 def identity(request:Request):
  request.state.csrf=token
  return {'id':1,'ad_soyad':'Tahta modu' if independent else 'Yerel geliştirme','rol':'ogretmen'}
 app.include_router(make_router(identity,connect,lambda c,k:['Sınıf etkinliği' if independent else 'Demo sınıfı'],demo=not independent,independent=independent))
 app.mount('/kure',StaticFiles(directory=str(atlas.ROOT/'dist'),html=True),name='atlas')
 @app.get('/')
 def root():return RedirectResponse('/kure/')
 return app
