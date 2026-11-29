# Farabi Atlas

Okul ağında çalışan çevrimdışı harita laboratuvarı ve beş sınıf oyunu. Çalışma sırasında dış harita API'si, CDN veya çevrimiçi font kullanmaz.

> Offline world and Turkey map lab with five classroom quiz games. Runs entirely on the school's local network.

## Özellikler

- **Harita:** Türkiye ve dünya haritası, SVG + D3 ile küre görünümü. WebGL destekli cihazlarda ve GPU gerektirmeyen SVG modunda çalışır.
- **Oyunlar:** Türkiye'yi Bul, Komşunu Bul, Bölge Avcısı, Dünya Coğrafya Avı ve Tarih Rotası.
- **Öğretmen kontrolü:** Sınıf, kategori, soru sayısı, süre ve zorluk öğretmen tarafından seçilir.
- **Çevrimdışı çalışma:** Sunucu ve veriler yerel ağda kalır.

## Teknoloji

- Arayüz: TypeScript, Vite
- Sunucu: Python, FastAPI, SQLite
- Veri hazırlama: Python, Shapely, MVT ve PMTiles

## Yerel geliştirme

```sh
npm ci
python3 -m venv .venv
.venv/bin/pip install -r requirements-build.txt
npm run build
.venv/bin/uvicorn backend.server:standalone --factory --host 127.0.0.1 --port 8099
```

Ardından `http://127.0.0.1:8099/kure/` adresini açın. Bu adres geliştirme önizlemesidir: açıkça işaretli bir demo sınıfı kullanır ve sonuçları `var/preview.db` dosyasına yazar. Sunucuyu ağa açmadan önce kimlik doğrulamasını yapılandırın.

Geliştirme sırasında `npm run dev` API sunucusu çalışırken kullanılabilir. Vite, `/api/atlas` isteklerini 8099 portuna yönlendirir.

## Oyunlar ve puanlama

- İlk denemede doğru cevap 100 puan, ikinci denemede 50 puan verir.
- Kalan süreye göre en fazla 50 ek puan ve seri doğrularda en fazla 50 ek puan eklenir.
- İki yanlış, süre aşımı veya pas geçişi soruyu bitirir.

Puanları istemci değil sunucu hesaplar.

## Veri ve lisanslar

- Kaynaklar `data/source/` altında, çalışma paketi `public/data/` altında bulunur. `manifest.json` lisansları, nesne sayılarını ve SHA-256 değerlerini içerir.
- Natural Earth verileri kamu malıdır.
- Türkiye il verisi Apache-2.0 lisanslıdır.
- geoBoundaries Türkiye ADM2 kaynağı ODbL-1.0 lisanslıdır (2021 sınırları, 973 ilçe).

```sh
npm run data
npm run build
```

Doğal unsurların geometrileri eğitim ölçeğinde genelleştirilmiştir. Boğaz ve kanallar hayali sınırlar yerine merkez noktalarıyla gösterilir.

## Doğrulama

```sh
npm run build
npm test
npm run test:browser
node tests/webgl.mjs
```

Tarayıcı testleri önizleme sunucusunu ve Chromium'u kullanır, dış originlere istekleri engeller. Testler beş tam oyun turu, GPU'suz küre, 1440/768/390 piksel ekranlar ve WebGL yolunu kontrol eder.

## Yol haritası

- [ ] Düşük donanımlı tahtalarda açılış ve FPS ölçümü
- [ ] Oyun ekran görüntüleri ve kısa tanıtım videosu

## Lisans

Lisans belirlenmedi. Tüm hakları saklıdır.

## Geliştirici ve okul

Şehit Murat Ustaoğlu Anadolu Lisesi, Bilişim Teknolojileri Öğretmenliği.
