# Farabi Atlas

Çevrimdışı harita ve coğrafya oyunları platformu.

<p align="center">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
</p>

<p align="center">
  <img src="docs/img/dunya.png" width="750" alt="Farabi Atlas dünya haritası, küre görünümü" />
</p>

Farabi Atlas, Türkiye ve dünya haritası üzerinde beş sınıf oyunu sunar. Okul ağında çalışır; harita API'si, CDN veya çevrimiçi font kullanmaz.

> Offline map and geography games for classrooms. Runs on the local school network without any external service.

## Öne çıkan özellikler

- **Harita:** Türkiye ve dünya haritası. SVG ve D3 ile küre görünümü; WebGL destekli cihazlarda MapLibre motoru da kullanılabilir.
- **Altı oyun modu:** Türkiye'yi Bul, Komşunu Bul, Bölge Avcısı, Dünya Coğrafya Avı, Tarih Rotası ve Dağlar.
- **Öğretmen ayarları:** Sınıf, kategori, soru sayısı (1–30), zorluk ve süre (0, 15, 30, 45, 60 saniye) seçilebilir.
- **Sunucu tarafı puanlama:** İlk denemede 100, ikinci denemede 50 puan; süre ve seri bonusları eklenir. İstemci puan göndermez.
- **Yerel kalıcılık:** Oturumlar SQLite'a yazılır, öğretmen başına son 30 oturum listelenir.
- **Doğrulama:** Tarayıcı, WebGL ve birim testleri.

## Mimari

```mermaid
flowchart LR
  subgraph Tarayici["Tarayıcı · Vite + TypeScript"]
    M["src/main.ts"] --> BA["src/game/backendAdapter.ts"]
    M --> MA["src/map/api.ts"]
    MA --> SV["src/map/svgAdapter.ts"]
    MA --> ML["src/map/maplibreAdapter.ts"]
  end

  subgraph Sunucu["Sunucu · FastAPI"]
    S["backend/server.py"] --> A["backend/atlas.py"]
  end

  D[("public/data<br/>catalog.json · questions.json")]
  DB[("var/preview.db<br/>atlas_session")]

  BA -- "/api/atlas" --> S
  A --> DB
  A -. okur .-> D
  G["scripts/build_data.py<br/>scripts/build_tiles.py"] -. üretir .-> D
  S -- "/kure (statik dist/)" --> Tarayici
```

## Hızlı başlangıç

Gereksinimler: Node.js ve Python 3.

```bash
npm ci
python3 -m venv .venv && .venv/bin/pip install -r requirements-build.txt
npm run build
ATLAS_STANDALONE=1 .venv/bin/uvicorn backend.server:standalone --factory --host 127.0.0.1 --port 8099
```

Ardından `http://127.0.0.1:8099/kure/` adresini açın. Geliştirme sırasında `npm run dev` ile Vite (port 5173) çalıştırılabilir; `/api/atlas` istekleri 8099 portuna yönlendirilir.

## Yapılandırma

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `ATLAS_STANDALONE` | — | `1` ise bağımsız mod: sınıf etkinliği ve "Tahta modu" kimliği kullanılır |
| `ATLAS_DB` | `var/preview.db` | SQLite veritabanı yolu |
| `ATLAS_WIKI_DB` | `var/wiki.db` | Opsiyonel: harita nesnesi makaleleri için salt okunur veritabanı |

Derleme yapılandırması `vite.config.ts` ve `tsconfig.json` içindedir. Python bağımlılıkları `requirements.txt` (sunucu) ve `requirements-build.txt` (veri üretimi ve testler) dosyalarında tanımlıdır.

## API uç noktaları

Tüm uç noktalar `/api/atlas` altındadır. Form gönderen istekler, `/context` yanıtındaki `csrf` belirtecini içermelidir.

| Yöntem | Yol | Açıklama |
|---|---|---|
| `GET` | `/context` | Öğretmen adı, sınıf listesi, CSRF belirteci |
| `POST` | `/sessions` | Yeni oturum başlatır. Form alanları: `config` (JSON), `className` |
| `GET` | `/sessions` | Öğretmenin son 30 oturumu |
| `GET` | `/sessions/{id}` | Oturum durumu |
| `POST` | `/sessions/{id}/action` | Oturum eylemi. Form alanları: `action`, `revision`, `selected` |
| `GET` | `/wiki/{feature_id}` | Harita nesnesi için yayımlanmış makale ve ders notu |

`action` değerleri: `pause`, `resume`, `finish`, `answer`, `skip`, `timeout`.

## Veritabanı şeması

Bağımsız modda tablo, sunucu açılırken `backend/atlas.py` içindeki `initialize()` ile oluşturulur:

```sql
CREATE TABLE IF NOT EXISTS atlas_session (
    id          TEXT PRIMARY KEY,
    teacher_id  INTEGER NOT NULL,
    class_name  TEXT NOT NULL,
    created     REAL NOT NULL,
    finished    REAL,
    score       INTEGER NOT NULL DEFAULT 0,
    state       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS atlas_teacher ON atlas_session(teacher_id, created);
```

`backend/schema.sql` dosyası okul portalı entegrasyonu içindir ve `kullanici` tablosuna yabancı anahtar verir. Bağımsız kurulumda kullanılmaz.

## Klasör yapısı

```text
farabi-atlas/
├── backend/          # FastAPI uç noktaları, oyun kuralları, SQLite
│   ├── server.py     # Uç noktalar ve bağımsız mod
│   └── atlas.py      # Oyun kuralları ve kalıcılık
├── src/              # TypeScript arayüzü
│   ├── main.ts       # Giriş noktası
│   ├── map/          # SVG ve MapLibre adaptörleri
│   └── game/         # Sunucu istemcisi
├── public/data/      # Katalog ve soru verileri
├── data/source/      # Ham kaynak veriler
├── scripts/          # Veri üretim betikleri
├── tests/            # pytest ve Playwright testleri
├── docs/             # Tanıtım sayfası ve görseller
├── package.json
├── requirements.txt
└── vite.config.ts
```

## Testler

```bash
npm test                 # pytest ile sunucu ve oyun kuralları
npm run test:browser     # Playwright ile tarayıcı akışları
node tests/webgl.mjs     # WebGL yolu
```

## Veri lisansları

- Natural Earth verileri kamu malıdır.
- Türkiye il verisi Apache-2.0 lisanslıdır.
- geoBoundaries Türkiye ADM2 verisi ODbL-1.0 lisanslıdır (2021 sınırları, 973 ilçe).

Kaynaklar `data/source/` altındadır; `public/data/manifest.json` lisansları, nesne sayılarını ve SHA-256 değerlerini içerir.

## Lisans

Lisans belirlenmedi. Tüm hakları saklıdır.

## Geliştirici ve okul

Şehit Murat Ustaoğlu Anadolu Lisesi, Bilişim Teknolojileri Öğretmenliği.
