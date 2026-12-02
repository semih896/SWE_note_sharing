# Değişiklik Raporu — UI sonrası mimari uyum düzeltmeleri

**Tarih:** 2 Aralık 2026
**Karşılaştırma tabanı:** `508184b` (CanY0nd/SWE_note_sharing, UI öncesi son sürüm, 30 Kasım) ve `d317c4a` (semih896/SWE_note_sharing, 60-30-10 UI sürümü, 2 Aralık).
**Sonuç:** 20 dosya değişti. Testlerin hepsi geçiyor: önce 36 test vardı, 2 test eklendi, toplam **38 passed**. Veritabanı şeması ve kullanıcı arayüzü değişmedi.

## 1. Neden yapıldı?

UI yenilemesi (`d317c4a`) katmanlı monolit mimarisini bozmadı. Ancak bu yenileme, Report V3 ve `FINAL_REPORT.md` içindeki tasarım iddialarıyla çelişen dört sapma bıraktı:

| # | Sapma | Rapordaki iddia |
|---|---|---|
| S1 | `Notes` ve `Reports` servisleri, ekranda gösterilen veriler için (yükleyen adı, puan ortalaması, ders çipleri, ana sayfa sayıları) doğrudan SQL yazıyordu. `get_visible` önceden `RatingRepository.average()` kullanırken UI sürümünde ham SQL'e geçmişti. | "Services depend on repository protocols rather than raw SQL" (Repository deseni) |
| S2 | `size()` metodu `FileStorage` arayüzünde tanımlı değildi; servis bu metodu `getattr` ile, arayüzü atlayarak çağırıyordu. | Strategy deseni: depolama yalnızca arayüz üzerinden kullanılır |
| S3 | `landing_overview` ve `list_visible_courses`, `NoteService` sözleşmesinde yoktu; route'lar bunları `hasattr()` kontrolüyle çağırıyordu. | Ek A: ortak servis sözleşmeleri |
| S4 | Giriş yapmamış ziyaretçi ana sayfada not başlıklarını ve ders kodlarını görüyordu. FR3 ise yalnızca "kimliği doğrulanmış kullanıcı" diyordu. Ayrıca UML diyagramları JSON/fetch yolunu ve tarayıcıdaki ön kontrolü göstermiyordu. | FR3, use case, sequence, activity ve mimari diyagramları |

## 2. Kod değişiklikleri

### 2.1 Arayüzler (`note_sharing/contracts.py`, `note_sharing/storage.py`)
- `NoteService` arayüzüne `list_visible_courses(actor)` ve `landing_overview(limit)` eklendi (S3).
- `UserRepository` arayüzüne `find_emails(session, user_ids)` eklendi (S1).
- `NoteRepository` arayüzüne `list_visible_courses(session)`, `visible_counts(session)` ve `recent_visible(session, limit)` eklendi (S1).
- `RatingRepository` arayüzüne `stats(session, note_ids)` ve `find_score(session, user_id, note_id)` eklendi (S1).
- `FileStorage` arayüzüne `size(key)` eklendi (S2).

### 2.2 Repository uygulamaları
- `auth.py`: `SqlUserRepository.find_emails` eklendi. Kullanıcı e-postalarını tek sorguda toplu çeker.
- `notes.py`: `SqlNoteRepository` sınıfına `list_visible_courses`, `visible_counts` (üç sayaç tek sorguda) ve `recent_visible` eklendi.
- `quality.py`: `SqlRatingRepository` sınıfına `stats` (not başına ortalama ve oy sayısı, tek sorgu) ve `find_score` eklendi.

### 2.3 Servisler
- `Notes` artık `UserRepository` da alıyor. Rapor tipi `OpenReportCloser` yerine `ReportRepository` oldu.
- `_batch_metadata`, `get_visible`, `list_visible_courses` ve `landing_overview` içindeki tüm `select(...)` çağrıları kaldırıldı; bu metotlar artık yalnızca repository metotlarını çağırıyor.
- `get_visible` içinde "bu notu raporladın mı?" bilgisi artık mevcut `ReportRepository.find_by_pair` metoduyla okunuyor.
- `_file_size` / `getattr` yardımcısı kaldırıldı; dosya boyutu doğrudan `self.storage.size(...)` ile alınıyor.
- Ana sayfa artık her öne çıkan not için dosya sistemine boyut sorgusu (`stat`) göndermiyor (`include_size=False`). Şablon bu bilgiyi zaten göstermiyordu.
- `Reports` artık `UserRepository` alıyor. `inspect_hidden` içindeki doğrudan `User` sorgusu kaldırıldı.
- Sonuç olarak uygulama içinde SQL yazan tek yer `Sql*Repository` sınıfları. Tek istisna, yönetici amaçlı `cli.py seed-demo` komutu.

### 2.4 Uygulama kurulumu ve route'lar
- `__init__.py`: tek bir `SqlUserRepository` örneği `AccountService`, `Notes` ve `Reports` arasında paylaşılıyor. `/` route'undaki `hasattr` kontrolü kaldırıldı.
- `discovery.py`: `/notes` route'undaki `hasattr` kontrolü kaldırıldı.

### 2.5 Testler (`tests/test_ui_ux.py`)
- `test_visitor_sees_summaries_but_not_course_content` (FR3 sınırı): Ziyaretçi ana sayfada başlığı ve ders kodunu görüyor ama not açıklamasını görmüyor. `/notes`, arama, detay, `/view` ve `/download` adresleri `/login`'e yönlendiriyor.
- `test_landing_overview_uses_injected_repositories` (Repository izolasyonu): `Notes.landing_overview` veritabanı olmadan, sahte (fake) repository'lerle çalışıyor. `size()` çağrıldığında hata veren sahte bir depolama nesnesiyle, ana sayfanın dosya sistemine dokunmadığı da doğrulanıyor.

## 3. Gereksinim değişikliği — FR3

FR3 şöyle netleştirildi: **ders içeriği** (açıklama, sayfa içi önizleme, dosya indirme ve arama sonuçları) giriş yapılmadan **görünmez**. Ziyaretçi ana sayfada yalnızca toplam sayıları ve son görünür notların özetini görür: başlık, ders kodu, dosya türü, puan ve tarih. Bu sayede ders adının girişsiz görünmesi gereksinim ihlali olmaktan çıktı.

Kodda davranış değişikliği gerekmedi: ana sayfa zaten açıklama göstermiyordu ve tüm içerik route'ları `@login_required` ile korunuyordu. Bu durum artık testle güvence altında.

Güncellenen metinler:
- `REQUIREMENTS.md`: FR3 satırı.
- `docs/FINAL_REPORT.md`: FR3 satırı ve "Design refinements" paragrafı.

## 4. UML değişiklikleri (`docs/uml/`)

| Diyagram | Değişiklik |
|---|---|
| Use case (`usecase.puml`, `usecase.dot`) | Visitor aktörüne "View landing summaries" kullanım durumu eklendi. Notta özetlerin yalnızca başlık/ders kodu/puan/tarih içerdiği, arama-detay-önizleme-indirmenin ise oturum gerektirdiği belirtildi. |
| Activity (`activity.puml`, `activity.dot`) | Öğrenci tarafına tarayıcı ön kontrolü eklendi (zorunlu alanlar, dosya türü, ≤10 MB). Ön kontrol başarısızsa satır içi uyarı gösteriliyor ve akış bir iç döngüyle forma geri dönüyor. Bu kontrolün yalnızca yardımcı olduğu, sunucunun tüm kontrolleri tekrarladığı not edildi. |
| Sequence (`sequence.puml`) | Rapor gönderme akışına `alt [fetch request] / [form post]` ayrımı eklendi. Fetch isteğinde başarı `200 JSON`, ret `403/404/409 JSON` dönüyor; form gönderiminde `303` yönlendirme veya hata sayfası dönüyor. |
| Mimari (`architecture.puml`, `architecture.dot`) | Tarayıcı iki parçaya ayrıldı: HTML sayfaları ve `app.js`. `fetch → JSON` kanalı, herkese açık landing route'u ve Visitor aktörü eklendi. Repository katmanı "SQL yazan tek katman" olarak etiketlendi. `FileStorage` arayüzü `save / open / delete / size` olarak güncellendi. |
| Class | Değişmedi. Veritabanı şeması aynı kaldı. |

**Render:** Değişen dört diyagramın SVG dosyaları (`usecase.svg`, `activity.svg`, `sequence.svg`, `architecture.svg`), `docs/uml/rendered/` altında yeniden üretildi:
- Araç: PlantUML 1.2026.10 (resmî GitHub sürümü, Graphviz yerleşimi), `-failfast2` modu.
- Dört kaynak da sözdizimi hatası vermeden render edildi.
- Her diyagram PNG olarak da üretilip görsel olarak kontrol edildi.
- Kontrolde activity diyagramındaki "ön kontrol başarısız" dalının kopuk kaldığı görüldü ve iç döngüyle düzeltildi.

`class.svg` dosyasına dokunulmadı, çünkü kaynağı değişmedi. `.dot` kaynakları `.puml` ile aynı içeriğe getirildi; ancak raporda kullanılmadıkları için ayrıca render edilmedi.

**PDF:** Yeni rapor `output/pdf/Note_Sharing_Final_Report_2.12-13.pdf` olarak üretildi (13 sayfa).
- Başlık "Note Sharing App — Final Report 2.12-13" oldu. Hemen altına "Report version 2.12-13 — generated 2 December 2026, 13:41" satırı eklendi.
- PDF'in içerik kaynağı güncel `FINAL_REPORT.md`. Beş diyagram SVG olarak gömüldü.
- Üretim yolu: Markdown, `markdown-it-py` ile HTML'e çevrildi; HTML, Edge headless ile PDF'e basıldı. Eski PDF'i üreten ReportLab betiği repoda olmadığı için bu yol seçildi.
- Eski `Note_Sharing_Final_Report.pdf` (30 Kasım) karşılaştırma için silinmeden bırakıldı.

PDF ile birlikte `FINAL_REPORT.md`'de iki düzeltme yapıldı:
- 9. bölümdeki "PDF'i yeniden üret" maddesi, artık yapıldığı için bekleyen işler listesinden çıkarıldı.
- Yapay zekâ kullanım beyanına bu oturumdaki Claude (Anthropic) yardımı eklendi.

## 5. Dokümantasyon güncellemeleri

- `docs/FINAL_REPORT.md`:
  - Bölüm 2: FR3 satırı güncellendi.
  - Bölüm 4: use case, activity ve sequence açıklamaları yeni diyagramlarla uyumlu hâle getirildi.
  - Bölüm 5: mimari paragrafına `app.js` ve JSON kanalı eklendi. Repository maddesi, düzeltmeyi ve eklenen yeni metotları anlatıyor. Strategy maddesine `size` eklendi.
  - Bölüm 6: "Design refinements" paragrafında FR3 netleştirmesi belirtildi.
  - Bölüm 7: iki yeni test satırı ve 38 testlik çalıştırma eklendi.
  - Bölüm 8 ve 9: Maintainability paragrafı sapmayı ve düzeltmeyi dürüstçe anlatıyor; test sayısı 38 olarak güncellendi.
- `CONTRACTS.md`: Repository sorumluluklarına yeni metotlar ve "servisler SQL yazmaz" kuralı eklendi; `size` metodunun `FileStorage` arayüzünün parçası olduğu belirtildi.
- `README.md` ve `docs/SUNUM_PROVASI.md`: test sayısı 36'dan 38'e güncellendi.

## 6. Doğrulama

- `.\.venv\Scripts\python.exe -m pytest -q` → **38 passed in 45.72 s** (Windows, Python 3.14.3, SQLAlchemy 2.1.9).
- Yerel Flask sunucusu yeniden başlatıldı ve giriş yapmadan kontrol edildi:
  - Ana sayfa yalnızca özet kartı gösteriyor (`CS101 · PNG · Demo lecture note · 2026-12-02`).
  - `/notes` adresi girişe yönlendiriyor.

## 7. Açık kalanlar

1. Değişiklikleri commit edip ekip reposuna göndermek.
2. Teslim öncesi zaten açık olan maddeler: ekip isimleri, öğrenci numaraları, üye katkıları ve NFR4 gönüllü denemesi. Bunlar girildikten sonra PDF yeni bir tarih-saat etiketiyle yeniden üretilmeli.
