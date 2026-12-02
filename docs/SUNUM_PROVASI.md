# Sunum provası

Üç ekip üyesi için 33 dakika sunum ve 4 dakika soru-cevap planı (toplam 37 dakika). İsimleri gerçek görev dağılımına göre atayın.

| Süre | Konuşmacı | İçerik ve kanıt |
|---|---|---|
| 00–11 | Üye 1 | Sorun, öğrenci ve moderatör rollerinin ihtiyaçları, kapsam (v1 dahil/hariç), artımlı plan ve V3 takvimiyle karşılaştırma. Canlı demoda interaktif karşılama sayfasını (`/`), Koyu/Açık mod geçişini gösterip yeni bir `@mail2.gantep.edu.tr` öğrenci hesabı açın ve giriş yapın. |
| 11–22 | Üye 2 | Dört UML modeli, 3 katmanlı monolit, Repository ve `FileStorage` Strategy desenleri. Kodda `notes.py` ve `storage.py` üzerinden dosya imzası (magic bytes), 10 MB sınırı ve rollback telafisini gösterin. Sürükle-bırak ekranından CS101 için PDF veya PNG yükleyip `/` kısayolu + ders çipleriyle arayın, sayfa içi önizlemeyi (`<img>`/`<iframe>`) ve indirmeyi gösterin. |
| 22–33 | Üye 3 | `quality.py` ve `database.py` üzerinden `BEGIN IMMEDIATE` işlemiyle üçüncü açık raporun notu nasıl gizlediğini (BR3) ve moderatör kararının neden tek işlemde kaydedildiğini açıklayın. 5 yıldız puanlama (BR1/BR2), modal rapor + `409 Conflict` toast, moderatör paneli (`3+` rozeti) ve **41 passed** `pytest` çıktısını gösterin; sınırlamaları ve bulut depolama (Strategy) evrimini anlatın. |
| 33–37 | Tüm ekip | Soru-cevap. Her üye kendi katkısını ve bir tasarım kararını açıklamaya hazır olsun. |

## Demo hazırlığı

1. `README.md` adımlarıyla uygulamayı yerelde başlatın (`init-db` ve geçici veritabanında `seed-demo`). Kayıt demosu için yeni bir kurgu öğrenci adresi ve moderasyon eşiği için üç ayrı kurgu raporlayıcı hesabı hazırlayın.
2. **Ana sayfa & Keşfet:** `/` sayfasında canlı istatistikleri, hero aramasını ve Koyu/Açık tema geçişini gösterin. Giriş yapıp `/notes` ekranında ders kodu filtre çiplerini ve `/` klavye kısayolunu kullanın.
3. **Yükleme & Önizleme:** `/notes/new` ekranında önce hatalı/desteklenmeyen bir dosya ile istemci ön kontrolünü, ardından geçerli bir PDF veya PNG dosyasını yükleyip detay sayfasındaki gömülü önizlemeyi (`<iframe>` / `<img>`) ve indirmeyi gösterin. Kendi notunuzda BR2 uyarısını ve `/notes/mine` ("My notes") sayfasını kısaca gösterin.
4. **Puanlama & Şikâyet Eşiği (BR1–BR5):** İkinci bir hesapla nota 5 yıldız üzerinden puan verip güncelleyin (BR1). Aynı hesapla modal üzerinden önce bir rapor gönderin, ardından tekrar rapor göndermeyi deneyip `409 Conflict` toast uyarısını (BR5) gösterin. Üç farklı hesaptan toplam 3 açık rapor göndererek 2. rapordan sonra notun görünür kaldığını, 3. rapordan sonra aramadan ve doğrudan indirmeden kaybolduğunu (BR3) doğrulayın.
5. **Moderatör Paneli (FR7 / BR6):** Moderatör hesabıyla `/moderation/reports` kuyruğunu açın; `BR3 3+ threshold` uyarısını ve gizli notun salt-metadata inceleme sayfasını (`/moderation/notes/<id>`, indirme bağlantısı olmadan) gösterin. Bir raporu reddedip (`dismiss`) kalan iki açık raporla notun tekrar görünür olduğunu, başka bir raporu kabul edip (`accept`) notun kalıcı olarak kaldırıldığını (`REMOVED`) ve kuyruğun boşaldığını gösterin.
6. **Yedek Plan:** Canlı demoda beklenmedik bir sorun çıkarsa `.\.venv\Scripts\python.exe -m pytest -v -s` çıktısını (**41 passed**, T18 arama süresi `≤ 0.037 s`) ve ilgili test kodunu (`tests/test_increment_two.py`, `tests/test_ui_ux.py`) doğrudan gösterin.

## Olası Soru-Cevap (İlk Taslak vs. Nihai Kod Farkları)

- **Neden arama (`/notes`) giriş gerektiriyor?** Kampüs içi gizlilik ve sözleşme (BR6 / `CONTRACTS.md`) gereği dosya ve arama rotaları oturum gerektirir; `/` ana sayfası ise yalnızca görünür notlara ait genel sayıları ve başlık özetlerini gösterir, tıklanınca girişe yönlendirir.
- **Neden silme işleminde kayıtlar fiziksel olarak silinmiyor (BR7)?** İlk taslaktaki fiziksel cascade silme yerine mantıksal silme (`REMOVED`) tercih edildi; böylece moderasyon denetim geçmişi ve rapor kayıtları korunurken standart dosya erişimi tamamen kapatılır.
- **Neden `201 Created` yerine `303 See Other` kullanılıyor?** Sunucu taraflı HTML formlarında Post/Redirect/Get (PRG) deseni tarayıcı yenilemesinde çift gönderimi önler; JS aktifken ise `X-Requested-With: fetch` ile aynı HTTP durum kodlarıyla (`200` veya `400`/`403`/`404`/`409`) sayfa içi toast bildirimi sağlanır.

## Teslim Öncesi Kontrol Listesi

- `docs/FINAL_REPORT.md` içindeki ekip üyesi adları, öğrenci numaraları, gerçek katkılar, eğitmen adı ve son GitHub commit hash'i doldurulmalı.
- İmkân varsa 3 sınıf arkadaşıyla NFR4 (3 dakika altı ilk yükleme) zaman ölçümü yapılıp rapora işlenmeli; yapılmazsa `Not run` olarak dürüstçe bırakılmalı.
- Güncel PDF: `output/pdf/Note_Sharing_Final_Report_2.12-14.36.pdf`. Üye bilgileri veya ekran görüntüleri eklendikten sonra yeni tarih-saat etiketiyle yeniden üretilmeli (adımlar: `docs/CLAUDE_DEGISIKLIKLERI.md`).
- Prova yapıldığında tarih, katılan üyeler ve çıkan sorunlar kaydedilmeli.
