# Değişiklik Özeti — Son GitHub Push Sonrası (2 Aralık 2026)

- **Baz commit (GitHub'daki mevcut sürüm):** `d317c4a` (`2 Aralık 2026, 11:21`) — *"Add Note Sharing App with 60-30-10 UI, Python 3.10 compat, WSGI and 36 passing tests"*
- **Kapsam:** `d317c4a` push'undan sonraki ~2 saat içinde yapılan tüm mimari iyileştirmeler, UML senkronizasyonu, yeni otomatik testler ve rapor tamamlamaları.
- **Özet istatistik:** `21 dosya değiştirildi` (`+494 / -184 satır`), test sayısı **36 → 40 passed**.

---

## 1. Mimari & Tasarım Deseni Düzeltmeleri (7 Python Dosyası)

Kod incelemesinde tespit edilen 3 katmanlı mimari sapmaları tamamen giderildi; **veritabanı şeması (`models.py`), iş kuralları (BR1–BR8) ve HTTP rotaları değişmeden korundu.**

| Dosya | Yapılan Değişiklik | Neden Yapıldı? |
| --- | --- | --- |
| `note_sharing/notes.py` | `_batch_metadata`, `get_visible`, `list_visible_courses` ve `landing_overview` içindeki tüm doğrudan SQL sorguları kaldırılıp `SqlNoteRepository` (`list_visible_courses`, `visible_stats`, `list_recent_visible`), `UserRepository`, `RatingRepository` ve `OpenReportCloser` üzerinden çağrılacak şekilde taşındı. `Notes.__init__` içine `users: UserRepository` enjekte edildi. `getattr(self.storage, "size", ...)` kaldırılıp doğrudan `self.storage.size(...)` kullanıldı. | Repository desenini %100 saf hâle getirmek (servis katmanında sıfır SQL) ve Strategy arayüzüne tam uymak. |
| `note_sharing/quality.py` | `SqlRatingRepository`'ye `summary`, `summaries`, `find_user_score`; `SqlReportRepository`'ye `has_report` metotları eklendi. `Reports.__init__` içine `users: UserRepository \| None` enjekte edildi ve `inspect_hidden` içindeki doğrudan `select(User.email)` sorgusu `self.users.find_by_id(...)` ile değiştirildi. | `Ratings` ve `Reports` servislerini doğrudan SQL sorgusundan tamamen arındırmak. |
| `note_sharing/auth.py` | `SqlUserRepository.find_emails_by_ids(session, user_ids)` metodu eklendi. | Liste kartlarındaki sahip etiketlerini N+1 sorgu olmadan repository üzerinden toplu çekmek. |
| `note_sharing/storage.py` | `FileStorage` protokolüne `size(self, key: str) -> int \| None` imzası eklendi. | `LocalFileStorage` ile `FileStorage` Strategy arayüzünü (ve rapordaki gelecek `CloudFileStorage` sözleşmesini) eşitlemek. |
| `note_sharing/contracts.py` | `NoteService` protokolüne `list_visible_courses` ve `landing_overview`; `UserRepository`, `NoteRepository`, `RatingRepository` ve `OpenReportCloser` protokollerine yeni repository metotları eklendi. | Kod ile `CONTRACTS.md` arasındaki sözleşme kopukluğunu gidermek. |
| `note_sharing/__init__.py` | `SqlUserRepository()` örneği `AccountService`, `Notes` ve `Reports` servislerine enjekte edildi. `index()` içindeki `hasattr(service, "landing_overview")` kontrolü kaldırıldı. | Temiz bağımlılık enjeksiyonu ve sözleşmeye doğrudan çağrı. |
| `note_sharing/discovery.py` | `list_notes()` içindeki `hasattr(service, "list_visible_courses")` kontrolü kaldırılıp doğrudan `service.list_visible_courses(g.actor)` çağrıldı. | `NoteService` sözleşmesine tam uyum. |

---

## 2. UML Kaynakları ve Render Edilmiş SVG Diyagramları (8 Dosya)

Arayüz yenilemesiyle gelen `app.js` JSON kanalı, `FileStorage.size` ve `Visitor` ana sayfa özeti tüm ilgili UML kaynaklarına işlendi ve SVG çıktıları PlantUML (Kroki) ile yeniden üretildi:

- `docs/uml/architecture.puml`, `docs/uml/architecture.dot` → `docs/uml/rendered/architecture.svg`
  - `Visitor` aktörü, `Browser (HTML / Bootstrap + app.js)` → `HTML forms / fetch JSON` iletişim kanalı ve `FileStorage (save / open / delete / size)` eklendi.
- `docs/uml/sequence.puml` → `docs/uml/rendered/sequence.svg`
  - `POST /notes/{id}/reports` için hem standart HTML form (`303` redirect / HTML error) hem de `X-Requested-With: fetch` (`200` / `409` JSON toast) alternatif dalları eklendi.
- `docs/uml/usecase.puml`, `docs/uml/usecase.dot` → `docs/uml/rendered/usecase.svg`
  - `Visitor` ve `Student` için `View landing overview` eklendi; ana sayfanın yalnızca genel sayıları ve görünür not başlıklarını gösterdiği, arama/detay/dosya erişiminin oturum gerektirdiği notla netleştirildi.

---

## 3. Yeni Otomatik Testler (1 Dosya — 36 → 40 Test)

`tests/test_ui_ux.py` dosyasına 4 yeni test eklendi:

1. `test_rating_service_unit_with_fake_repositories`: HTTP ve SQLite olmadan saf **in-memory fake repository** ile `Ratings.rate` (BR1 upsert, BR2 sahip engeli, geçersiz puan) birim testi.
2. `test_report_service_unit_with_fake_repositories`: Saf **in-memory fake repository** ile `Reports.create_report` (BR3 3 açık raporda otomatik gizleme, BR5 çift rapor ve sahip engeli) birim testi.
3. `test_increment_one_routes_reject_missing_and_invalid_csrf`: Increment 1 POST rotalarının (`/register`, `/login`, `/logout`, `/notes/new`) eksik ve geçersiz CSRF token ile `400` döndüğünü doğrulayan tam T28 matrisi.
4. `test_local_storage_cleans_partial_file_on_midstream_error`: Yazma ortasında `OSError` fırlatan akışla `LocalFileStorage.save` çağrıldığında `uploads/` altında hiç yarım dosya kalmadığını doğrulayan T21 testi.

---

## 4. Rapor ve Proje Dokümantasyonu Güncellemeleri (5 Dosya)

- **`docs/FINAL_REPORT.md`:** Mevcut hiçbir bölüm çıkarılmadan hocanın 100 puanlık rubriğine göre eksikler tamamlandı:
  - Kapakta güncel GitHub (`semih896/SWE_note_sharing`) ve canlı PythonAnywhere (`semihvrl.pythonanywhere.com`) adresleri.
  - Bölüm 1: Objectives, In-scope / Out-of-scope tablosu, Assumptions & constraints.
  - Bölüm 2: Stakeholders & roles tablosu, Given/When/Then US1 & US2, Alternate & exceptional flows.
  - Bölüm 3: Waterfall/Scrum neden reddedildi, Work breakdown (WP1–WP6 + sunum süreleri) tablosu, Original vs. actual tablosu, ayrı **Type / Potential impact / Mitigation** sütunlu 5 maddelik Risk tablosu.
  - Bölüm 4: Model-kod tutarlılık notu ve güncel UML açıklamaları.
  - Bölüm 5: Mimari gerekçesi, reddedilen alternatifler, Repository ve Strategy (`FileStorage.size` dahil) için yapılandırılmış **Problem / Responsibility sketch / Benefit / Trade-off** bölümleri.
  - Bölüm 6: Teknolojiler ve gerekçeleri tablosu, PythonAnywhere WSGI / işbirliği anlatımı ve canlı ekran görüntüsü notu.
  - Bölüm 7: 4 seviyeli test stratejisi (Unit / Integration / System / Performance), **40 passed** sonuç tablosu ve yakalanan gerçek hatalar (`moderation.html` kopya regresyonu + Python 3.10 `StrEnum`).
  - Bölüm 8: Quality attributes tablosu (`Security`, `Maintainability`), Cloud Object Storage için 4'lü etki tablosu (**Requirements / Components / Data / Tests**), teknik borç ve sınırlamalar.
  - Bölüm 9: 4 maddelik **Lessons learned**, üye katkı tablosu ve güncel AI beyanı.
- **`TRACEABILITY.md`, `PROJECT_STATUS.md`, `README.md`, `docs/SUNUM_PROVASI.md`:** 40/40 test sonucu, saf unit testler, tam T28 CSRF matrisi, T21 yarım-yazma temizliği ve PythonAnywhere canlı dağıtım bilgileriyle senkronize edildi.

---

## 5. Doğrulama Sonuçları

- **Otomatik test paketi:** `.\.venv\Scripts\python.exe -m pytest -v -s` → **40 passed** (`0 failed`)
- **AST Mimari Denetimi:** `AccountService`, `Notes`, `Ratings`, `Reports` servis sınıflarında **0 doğrudan SQL çağrısı**, **0 `getattr`**, `__init__.py` ve `discovery.py` içinde **0 `hasattr`**.
- **UML SVG Doğrulaması:** `architecture.svg`, `sequence.svg`, `usecase.svg` PlantUML ile yeniden render edildi ve `<svg` geçerliliği doğrulandı.

---

## 6. GitHub ve PythonAnywhere Güncelleme Komutları

**Bilgisayarda (PowerShell):**
```powershell
git add .
git commit -m "Purify Repository/Strategy layers, sync UML SVGs, expand tests to 40, complete FINAL_REPORT"
git push
```

**PythonAnywhere Bash konsolunda:**
```bash
cd ~/SWE_note_sharing
git pull
source .venv/bin/activate
python -m pytest -q
```
Ardından **Web** sekmesinden yeşil **Reload** butonuna basın.
