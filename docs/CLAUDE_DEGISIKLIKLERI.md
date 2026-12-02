# Claude (Anthropic) ile yapılan değişiklikler — 2 Aralık 2026

Bu belge, 2 Aralık 2026'da Claude Code oturumunda yapılan tüm değişiklikleri özetler. Amaç; UI/UX yeniden tasarımından sonra mimari ve UML'nin rehber (Guidelines) ve V3 raporuyla uyumunu kontrol etmek, bulunan sapmaları düzeltmek ve final PDF'i yeniden üretmektir.

## 1. Yaptıklarımızın yeri

| Yer | İçerik |
| --- | --- |
| `claude/fr3-repository-fixes-2.12-13` branch'i (`2555e76`) | İlk düzeltme turunun bağımsız sürümü. Arkadaşın `a843d83` push'undan **önce** yapıldı. Aynı mimari sorunları kendi yöntemiyle çözer (bkz. `docs/DEGISIKLIK_RAPORU.md` o branch'te). Karşılaştırma ve kayıt için saklanıyor; main'e merge edilmedi. |
| `main` — `bc87c6d` | Arkadaşın `a843d83` sürümü temel alındı; branch'teki yalnızca bize özgü parçalar üzerine taşındı (aşağıda §2). |
| `main` — bu commit | UML okunabilirlik düzeltmeleri, rapor metni tutarsızlıkları, eski rapor tasarımında yeni PDF ve bu belge (aşağıda §3). |

Arkadaşın kod değişiklikleri (repository metotları, `FileStorage.size`, `hasattr` temizliği, 40 test) olduğu gibi korundu; üzerine yazılmadı.

## 2. Main'e taşınan parçalar (`bc87c6d`)

- **FR3 netleştirmesi** (`REQUIREMENTS.md`, `docs/FINAL_REPORT.md`): Ders içeriği (açıklama, önizleme, dosya, arama sonuçları) giriş gerektirir; ziyaretçi ana sayfada yalnızca toplam sayıları ve son görünür notların özetini (başlık, ders kodu, dosya türü, puan, tarih) görebilir. Böylece ana sayfanın ders adlarını göstermesi FR3 ihlali olmaktan çıktı.
- **Yeni test** `tests/test_ui_ux.py::test_visitor_sees_summaries_but_not_course_content`: Ziyaretçi ana sayfada başlık ve ders kodunu görür, açıklamayı görmez; `/notes`, arama, detay, `/view`, `/download` hepsi `/login`'e yönlendirir. Toplam **41 test geçti**.
- **Activity diyagramı** (`activity.puml/.dot/.svg`): Tarayıcıdaki ön kontrol döngüsü (zorunlu alan, tür, ≤ 10 MB) ve "ön kontrol yalnızca yardımcıdır, sunucu her şeyi tekrar kontrol eder" notu eklendi.
- **`CONTRACTS.md`**: Arkadaşın eklediği repository metotları (`find_emails_by_ids`, `list_visible_courses`, `visible_stats`, `list_recent_visible`, `summary`, `summaries`, `find_user_score`, `has_report`) ve `FileStorage.size` sözleşmeye işlendi.
- **Rapor**: Activity açıklaması, test tablosuna FR3 ziyaretçi satırı, AI beyanına Claude eklendi; README, PROJECT_STATUS, TRACEABILITY, SUNUM_PROVASI ve FINAL_REPORT'ta test sayısı 40 → 41.

## 3. Bu commit'teki değişiklikler

### UML okunabilirliği (içerik değişmedi)
- **Use case** (`usecase.puml` → `rendered/usecase.svg`): Kesişen uzun çizgiler kaldırıldı. Extend okları temel kullanım durumundan yazılarak (`P <.. H`, `M <.. AC/DI`) temel durumlar aktörün yanına alındı; açıklama notu Student'ın altına taşındı. Aktörler, kullanım durumları ve ilişkiler aynı.
- **Class** (`class.puml` → `rendered/class.svg`): Rating ve User tarafındaki üst üste binen çokluk etiketleri (`0..*0..*`, `1`) ayrıldı; ilişkilere yön okları ve adlar eklendi (owns, gives, files, receives); düğüm aralıkları büyütüldü. Sınıflar, alanlar ve çokluklar aynı. (Eski `class.svg` mevcut `class.puml`'den değil, daha eski bir kaynaktan üretilmişti; şimdi kaynakla eşleşiyor.)
- Activity, sequence ve architecture diyagramları kodla karşılaştırıldı ve doğru bulundu; değiştirilmedi.

### Rapor metni (`docs/FINAL_REPORT.md`)
- Sequence açıklaması: fetch istekleri yalnızca `200`/`409` değil, aynı durum kodlarıyla JSON alır (`200` veya `400`/`403`/`404`/`409`) — kodla (`quality.py`) uyumlu hâle getirildi.
- Mimari metni: Gerçek sınıflar (`AccountService`, `Notes`, `Ratings`, `Reports`) ile Figure 5'teki protokol adları (`AuthService`, `NoteService`, `RatingService`, `ReportService`) arasındaki eşleşme açıkça yazıldı.
- PDF'e de basılan "ekran görüntüsü ekleyin" talimat cümlesi kaldırıldı; başlık "Collaboration and version control" oldu. Ekran görüntüleri Bölüm 9'daki bekleyen işler listesinde duruyor.
- `docs/SUNUM_PROVASI.md`'deki aynı `200`/`409` ifadesi düzeltildi ve PDF maddesi güncellendi.

### Final PDF
- Yeni rapor: `output/pdf/Note_Sharing_Final_Report_2.12-14.36.pdf` (18 sayfa, 5 diyagram). Eski 9 sayfalık rapordaki tasarım kullanıldı: üstte "SOFTWARE ENGINEERING / SEMESTER TEAM PROJECT" başlığı ve teal çizgi, altta rapor sürümü ve sayfa numarası, teal tablo başlıkları ve şekil başlıkları, her diyagram kendi sayfasında tam genişlikte.
- Önceki PDF'ler arşiv olarak `output/pdf/` içinde korunuyor; teslim edilecek güncel sürüm 2.12-14.36'dır:

| Dosya | İçerik |
| --- | --- |
| `Note_Sharing_Final_Report.pdf` | İlk rapor (73eee80, 9 sayfa); UI yeniden tasarımından önceki içerik. Yeni PDF'in tasarımı buradan alındı. |
| `Note_Sharing_Final_Report_2.12-13.pdf` | Branch'teki ilk düzeltme turunun raporu (13 sayfa, sade tasarım). |
| `Note_Sharing_Final_Report_2.12-14.pdf` | Arkadaşın sürümüyle birleştirme sonrası rapor (18 sayfa, sade tasarım). |
| `Note_Sharing_Final_Report_2.12-14.36.pdf` | **Güncel final rapor** (18 sayfa, ilk raporun tasarımı, düzeltilmiş UML). |

### PDF'i yeniden üretme (`tools/build_report_html.py`)
Rapor değişince (üye adları, ekran görüntüleri vb.) aynı tasarımla yeni PDF:

```powershell
pip install markdown-it-py
python tools/build_report_html.py docs/FINAL_REPORT.md report.html "2.12-15" "2 December 2026, 15:00"
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --no-pdf-header-footer "--print-to-pdf=$PWD\output\pdf\Note_Sharing_Final_Report_2.12-15.pdf" "file:///$($PWD -replace '\\','/')/report.html"
```

UML değişirse SVG'leri PlantUML ile yeniden üretin: `java -jar plantuml.jar -tsvg -o rendered docs/uml/<ad>.puml`.

## 4. Doğrulama

| Tarih / ortam | Komut | Sonuç |
| --- | --- | --- |
| 2 Aralık 2026, Windows 11, Python 3.14.3 | `python -m pytest -q` | 41 passed |
| PlantUML 1.2026.10 | 5 diyagram render edildi, PNG olarak görsel kontrol | Kesişme ve çakışan etiket yok |
| Edge 158 headless | PDF üretimi + `pypdf` metin kontrolü | 18 sayfa; 5 şekil başlığı, 41 test, FR3 satırı, Claude beyanı mevcut; talimat cümlesi yok |

## 5. Açık kalanlar (ekibin yapması gerekenler)
- Rapordaki üye adları, öğrenci numaraları, bireysel katkılar ve hoca adı.
- Canlı siteden 2–3 ekran görüntüsü (Bölüm 9'da listeli).
- NFR4 gönüllü süre denemesi (şu an dürüstçe `Not run`).
- Bunlardan sonra PDF'in yeni tarih-saat etiketiyle yeniden üretilmesi.
