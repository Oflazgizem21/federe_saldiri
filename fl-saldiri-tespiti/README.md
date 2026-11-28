# Şifreli İletişim Kullanan Federe Öğrenme Tabanlı Saldırı Tespiti (BGT Ödevi)

CICIoT2023 (ortak örneklem) üzerinde **MLP + FedAvg**, **TLS 1.3**, **SuperNode kimlik doğrulama**,
**etiket çevirme zehirlemesi** ve **savunma** deneyleri. Flower **1.44.0** (sürüm sabit).

> Bu klasör bir **başlangıç iskeletidir**. Tehdit modeli, rapor, yorumlar, savunma gerekçesi ve
> sözlü savunmada açıklayacağınız her şey size aittir. Yapay zekâ yardımı kullandıysanız föy gereği
> raporda hangi bileşenlerde kullanıldığını yazın.

## 1. Klasör yapısı

```
ortak_veri/        hocanın paketi (DEĞİŞTİRMEYİN; SHA256SUMS ile doğrulanır)
bgt_fl/            config, data (bölüştürme + zehirleme), model, client_app, server_app
scripts/           deney, TLS, kimlik doğrulama ve toplama betikleri
results/           her koşu: results/<deney>_seed<tohum>/{sonuc.json, model.pt}
logs/auth/         kimlik doğrulama ve sertifika testlerinin günlükleri (teslim kanıtı)
certs/, keys/      üretilen sertifika/anahtarlar (ÖZEL ANAHTARLAR TESLİM EDİLMEZ)
pcap/              Wireshark/tshark kayıtları (kendiniz üretirsiniz)
```

## 2. Kurulum

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd ortak_veri && sha256sum -c SHA256SUMS.txt && cd ..      # veri bütünlüğü
python ortak_veri/veri_yukle.py                            # input_dim = 39 görmelisiniz
```

Gereksinimler: Python ≥ 3.10, `openssl`. Betikler bash ister (Windows'ta WSL veya Git Bash).

## 3. Çalıştırma sırası

| Adım | Komut |
|---|---|
| Bölüştürme tabloları | `python scripts/partition_ozet.py --seed 42` |
| **E1** merkezi | `python scripts/e1_merkezi.py --seed 42` |
| Sertifika / anahtar | `bash scripts/sertifika_uret.sh` ve `python scripts/anahtar_uret.py` |
| **E2** (şifresiz, izole) | `scripts/lab_baslat.sh insecure` → `scripts/deney_calistir.sh lab-insecure E2 42 iid fedavg 0.0` → `scripts/lab_durdur.sh` |
| TLS yığını | `scripts/lab_baslat.sh tls` (SuperLink + 4 yetkili SuperNode) |
| **E3** | `scripts/deney_calistir.sh lab-tls E3 42 iid fedavg 0.0` |
| **E4** | `scripts/deney_calistir.sh lab-tls E4 42 noniid fedavg 0.0` |
| **E5** (30/60/100) | `scripts/deney_calistir.sh lab-tls E5_p30 42 iid fedavg 0.3` (0.6, 1.0 için tekrarlayın) |
| **E6** | `scripts/deney_calistir.sh lab-tls E6_p30 42 iid fedmedian 0.3` |
| E3–E6 hepsi, 3 tohum | `scripts/tum_deneyler.sh` (24 koşu, ~5 dk/koşu; yarıda kalırsa kaldığı yerden devam eder) |
| Kimlik doğrulama testleri | `scripts/negatif_testler.sh` (4 pozitif + 3 negatif; sonunda yığını yeniden başlatın) |
| Yanlış sertifika testi | `scripts/yanlis_sertifika_testi.sh` |
| Tablo / grafik | `python scripts/topla_sonuclar.py`, `python scripts/egri_ciz.py E3 E5_p30 E6_p30 --seed 42` |
| Kapat | `scripts/lab_durdur.sh` |

Not: negatif test (iii) İstemci 4'ün yetkisini kaldırır; ondan sonra deney çalıştırmadan önce
`scripts/lab_durdur.sh && scripts/lab_baslat.sh tls` ile yığını sıfırlayın.

## 4. Deney matrisi (föy ile eşleşme)

| Deney | Veri | İletişim | Kötü niyetli | Toplulaştırma | `deney_calistir.sh` parametreleri |
|---|---|---|---|---|---|
| E1 | Merkezi | yerel | yok | — | `e1_merkezi.py` |
| E2 | IID | şifresiz | yok | FedAvg | `lab-insecure E2 … iid fedavg 0.0` |
| E3 | IID | TLS | yok | FedAvg | `lab-tls E3 … iid fedavg 0.0` |
| E4 | Non-IID | TLS | yok | FedAvg | `lab-tls E4 … noniid fedavg 0.0` |
| E5 | IID | TLS | İstemci 1, %30/60/100 | FedAvg | `… iid fedavg 0.3 / 0.6 / 1.0` |
| E6 | IID | TLS | E5 ile aynı | savunma | `… iid fedmedian 0.3 / 0.6 / 1.0` |

## 5. Tasarım kararları (savunmada açıklayabilmelisiniz)

- **Bölüştürme yalnızca `seed`'e bağlıdır**; temiz, zehirli ve savunmalı koşular aynı bölüşümü kullanır.
  Çevrilecek kayıtlar ayrı bir rastgele akışla (`seed+1000`) seçilir.
- **Val/test yalnızca sunucuda**: tur bazlı eğriler `val` ile, `test` yalnızca son turdan sonra bir kez hesaplanır.
  İstemci tarafı değerlendirme kapalıdır (`fraction_evaluate=0`).
- **Ölçekleme parametreleri** `ortak_yapilandirma.json`'dan okunur; yeniden hesaplanmaz.
- **Zehirleme** yalnızca `partition-id=0` (İstemci 1) için ve yalnızca eğitim etiketlerine uygulanır.
- İstemci süreci `--node-config "partition-id=N"` ile kimliğini alır; ham veri sunucuya gitmez, yalnızca ağırlıklar,
  eğitim kaybı ve örnek sayısı gider. (Laboratuvarda tüm istemciler aynı `train.csv` dosyasına erişebilir; gerçek
  kurulumda her kurum yalnızca kendi verisine sahip olurdu. Bunu tehdit modelinde belirtin.)
- **Savunma seçenekleri**: `fedmedian` (koordinat bazlı medyan) ve `fedtrimmedavg` (β=0,25: 4 istemcide her uçtan 1 istemci atılır).
  Güncelleme normu sınırlaması gibi kendi yönteminiz için `bgt_fl/server_app.py` içindeki `TODO(E6)` noktasına bakın.

## 6. Flower 1.44.0 notları

- SuperLink tek bir HTTP(S) API sunar (varsayılan port 8000). TLS **varsayılan açıktır**; şifresiz mod için `--insecure` gerekir.
- Bağlantılar proje içindeki `.flwr_home/config.toml` dosyasında tutulur (`scripts/ortam.sh` üretir; `~/.flwr` değişmez).
- Yetkili istemci kaydı: `flwr supernode register <açık_anahtar>`; yetki kaldırma: `flwr supernode unregister <node_id>`.
- Açık anahtar özel anahtardan türetilir. Bu yüzden "yanlış özel anahtar" denemesi SuperLink'e **kayıtsız bir anahtar** gibi görünür.
- Uygulama paketine (FAB) yalnızca `bgt_fl/**/*.py` girer (`fab-include`). Veri ve anahtarlar pakete girmez;
  bu yüzden süreçleri başlatmadan önce `BGT_PROJE` ayarlanmalıdır (betikler bunu kendisi yapar).
- `flwr list` durumu koşu bittikten sonra dakikalarca "running" kalabilir; betikler bitişi `sonuc.json`'dan anlar.

## 7. Paket yakalama (kendiniz yapın)

Şifresiz (E2, port 8000) ve TLS (E3, port 8443) için ayrı kayıt alın; yalnızca kendi laboratuvar trafiğinizi yakalayın:

```bash
# Linux/WSL, loopback arayüzü
sudo tshark -i lo -f "tcp port 8000" -w pcap/e2_sifresiz.pcapng      # E2 koşarken
sudo tshark -i lo -f "tcp port 8443" -w pcap/e3_tls.pcapng           # E3 koşarken
tshark -r pcap/e3_tls.pcapng -Y "tls.handshake" -O tls | head -80     # el sıkışma kanıtı
```

Şifresiz kayıtta Wireshark'ta ilgili portu **Decode As → HTTP2** ile çözün. Flower 1.44 trafiğinin biçimi
(HTTP/gRPC/JSON gibi) sürüme göre değişebilir; **gördüğünüzü** raporlayın, varsaymayın. Anahtarları/sırları kanıt dosyalarına eklemeyin.

## 8. Teslim kontrol listesi

- [ ] Kaynak kod, `requirements.txt` + sürüm kilidi, bu README, seed ve donanım/yazılım bilgisi
- [ ] 6–10 sayfa PDF rapor (mimari, tehdit modeli, veri bölünmesi, deney düzeni, ölçütler, grafikler, ağ analizi, tartışma, kaynakça)
- [ ] E1–E6 sonuçları; E3–E6 için 3 tohum ortalama ± std (`results/ozet.md`)
- [ ] ≥ 2 açıklamalı .pcap(ng) (şifresiz + TLS), TLS sertifika testi, `logs/auth/` günlükleri (4 olumlu / 3 olumsuz)
- [ ] **Özel anahtarlar, belirteçler, parolalar teslim dosyasında YOK** (`keys/*.key`, `certs/*.key`)
- [ ] Yapay zekâ araçlarının hangi bileşenlerde kullanıldığı raporda açıklandı

## 9. Rapor için analiz soruları (cevaplar sizin)

(i) TLS hangi tehdide karşı korur? (ii) İstemci kimlik doğrulaması neyi engeller? (iii) Yetkili istemci neden zehirleme yapabilir?
(iv) Non-IID'in etkisi? (v) Savunmanın faydası ve sınırları? Ayrıca: ölçekleme parametrelerinin ham veri paylaşmadan elde
edilmesi ve veri sızıntısı; etki anlamlı değilse nedeni.
