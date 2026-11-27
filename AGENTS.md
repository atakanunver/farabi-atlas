# Farabi Atlas (`tahtaatlasfarabi/`)

Okul yerel ağında çalışan Türkiye ve dünya harita laboratuvarı + 5 sınıf oyunu (Türkiye'yi Bul, Komşunu Bul, Bölge Avcısı, Dünya Coğrafya Avı, Tarih Rotası). Çalışma anında internet bağlantısı, CDN veya harici harita API'si gerektirmez.

- Servis: `farabi-atlas.service` (systemd, port 8099, `tahtaatlasfarabi/` dizini)
- Depo: Ayrı public depo (`atakanunver/farabi-atlas`, dal `main`)
- Framework: **FastAPI** (`backend/server.py`) + TypeScript + D3 SVG (SAFE mod) / MapLibre WebGL (FULL mod)
- Veritabanı: SQLite (`var/atlas.db`)
- Erişim: Doğrudan `http://farabi.local:8099/kure/` veya Dijital Okul iframe proxy'si (`/ogretmen/atlas`)

## Komutlar
```bash
npm run build                                             # frontend derleme (tsc + vite) -> dist/
npm test                                                  # .venv/bin/python -m pytest tests/test_atlas.py -q
.venv/bin/python -m pytest tests/test_atlas.py::test_catalog -q  # tek backend testi
npm run test:browser                                      # Playwright tarayıcı testi (Chromium)
npm run data                                              # data/source -> public/data derleme
npm run dev                                               # yerel Vite geliştirme sunucusu (:5173)
sudo systemctl restart farabi-atlas                       # backend değişince servisi yeniden başlatma
journalctl -u farabi-atlas.service -f                     # canlı servis logları
```

## Önemli Dosyalar ve Sorumlulukları
| Dosya / Dizin | Sorumluluk |
|---|---|
| `backend/server.py` | FastAPI uygulaması, standalone sunucu modu ve `/api/atlas/*` rotaları |
| `backend/atlas.py` | Harita oyun kuralları, soru üretimi (`make_questions`), cevap işleme ve puan hesaplama |
| `src/main.ts` | Frontend ana giriş noktası ve oyun akış kontrolü |
| `src/map/` | Harita adaptörleri: `svgAdapter.ts` (D3 orthographic küre, SAFE GPU'suz yol), `maplibreAdapter.ts` (WebGL PMTiles) |
| `src/game/backendAdapter.ts` | Backend API istemcisi ve oturum durumu yönetimi |
| `scripts/build_data.py` | Ham GeoJSON verilerini işleyip `public/data/catalog.json` ve `questions.json` üreten araç |
| `scripts/build_tiles.py` | Vektör karolarını yerel `.pmtiles` formatına derleyen araç |

## Mimari Kurallar ve Kısıtlar
1. **Çevrimdışı Çalışma Garantisi:** Sistem okul ağındaki SSL denetimi veya internet kesintilerinden etkilenmeyecek şekilde %100 yerel veri (`PMTiles` ve statik JSON) ile çalışır. Dış origin istekleri kesinlikle engellenmiştir.
2. **Hedef Cihaz Uyumu:** Akıllı tahtaların donanım sınırları (i3 işlemci, dahili GPU) nedeniyle SVG tabanlı D3 SAFE modu varsayılandır ve her zaman korunmalıdır.
3. **Puanlama Güvenliği:** Doğru cevap ve puan hesaplamaları istemcide değil, sunucu tarafında (`atlas.py`) gerçekleştirilir.
