# French Solfège (*Solfège des solfèges*) — Verified Public Domain Sources

> **Verification Date**: 2026-12-06
> **Policy**: Only URLs directly verified via HTTP 200 in this session are marked ✅ Verified. Interactive/bot-checked or unverified direct-binary URLs are explicitly marked.

---

## 1. Archive.org (Direct Metadata & Item Pages Verified ✅)

All items below were verified via `https://archive.org/advancedsearch.php` (HTTP 200), `https://archive.org/metadata/<id>/files` (HTTP 200), and `https://archive.org/details/<id>` (HTTP 200).
Direct download URLs follow Archive.org's standard pattern `https://archive.org/download/<identifier>/<filename>` (exact filenames verified in `/metadata/<id>/files`; direct binary download itself is marked ❓ unverified via HEAD in this session).

### Volume 1 (1A–1E & Early Editions)
| Volume / Edition | Creator / Editor | Item Page (✅ HTTP 200) | Verified Filename in Metadata | Direct Download Pattern (❓ Binary HEAD Unverified) |
| :--- | :--- | :--- | :--- | :--- |
| **Vol. 1 (IMSLP Scan, G. Schirmer 1891, English)** | Adolphe Danhauser (ed.), J. H. Cornell (trans.) | https://archive.org/details/imslp-des-solfges-vol-1-danhauser-adolphe | `PMLP49935-dannhauser1.pdf` (3.40 MB) | `https://archive.org/download/imslp-des-solfges-vol-1-danhauser-adolphe/PMLP49935-dannhauser1.pdf` |
| **Vol. 1A (Henry Lemoine, 1910, French)** | Henry Lemoine; G. Carulli | https://archive.org/details/solfege-des-solfeges-volume-1-a | `Solfège des solfèges, volume 1 A.pdf` (23.13 MB) | `https://archive.org/download/solfege-des-solfeges-volume-1-a/Solf%C3%A8ge%20des%20solf%C3%A8ges%2C%20volume%201%20A.pdf` |
| **Vol. 1 (Danhauser, 1910)** | Adolphe Danhauser (1835–1896) | https://archive.org/details/solfgedessolfges01danh (❓ detail page not separately fetched; ✅ in search + metadata API) | `solfgedessolfges01danh.pdf` (5.56 MB) | `https://archive.org/download/solfgedessolfges01danh/solfgedessolfges01danh.pdf` |
| **Solfège des solfèges (Lemoine, 1910)** | Henry Lemoine (1786–1854) | https://archive.org/details/solfegedessolfeg00lemo | `solfegedessolfeg00lemo.pdf` (8.20 MB) | `https://archive.org/download/solfegedessolfeg00lemo/solfegedessolfeg00lemo.pdf` |

### Volumes 2 & 3 (IMSLP Scans Mirrored on Archive.org)
| Volume / Edition | Creator / Editor | Metadata API (✅ HTTP 200) | Verified Filename in Metadata | Direct Download Pattern (❓ Binary HEAD Unverified) |
| :--- | :--- | :--- | :--- | :--- |
| **Vol. 2 (IMSLP Scan)** | Adolphe Danhauser (ed.) | https://archive.org/metadata/imslp-des-solfges-vol-2-danhauser-adolphe/files | `PMLP49937-dannhauser2.pdf` (4.24 MB) | `https://archive.org/download/imslp-des-solfges-vol-2-danhauser-adolphe/PMLP49937-dannhauser2.pdf` |
| **Vol. 3 (IMSLP Scan)** | Adolphe Danhauser (ed.) | https://archive.org/metadata/imslp-des-solfges-vol-3-danhauser-adolphe/files | `PMLP49939-dannhauser3.pdf` (3.68 MB) | `https://archive.org/download/imslp-des-solfges-vol-3-danhauser-adolphe/PMLP49939-dannhauser3.pdf` |

### Other Volumes Found in Archive.org Search (❓ Metadata Files Not Fetched)
- `isbn_3327850098306` — *Solfège des solfèges, Volume 1B* (1990) — ❓ Lending/borrow status unverified.
- `lemoinelavignaca0000albe` — *LEMOINE LAVIGNAC ALBERT - SOLFEGE DES SOLFEGES VOL.9A AVEC ACCOMPAGNEMENT* (1994) — ❓ Lending/borrow status unverified.
- `solfegedessolfeg0001vari` — *solfege des solfeges* (1910, Various) — ❓ Metadata files not fetched.

---

## 2. IMSLP (Petrucci Music Library)

- **Main Work Page (✅ HTTP 200)**: https://imslp.org/wiki/Solf%C3%A8ge_(Carulli,_Gustavo)
  - Redirect from Danhauser alias (✅ HTTP 200): https://imslp.org/wiki/Solf%C3%A8ge_des_solf%C3%A8ges_(Danhauser,_Adolphe)
- **Author Category Page (✅ HTTP 200)**: https://imslp.org/wiki/Category:Danhauser,_Adolphe
- **MediaWiki File Index API (✅ HTTP 200)**: `https://imslp.org/api.php?action=query&titles=Solf%C3%A8ge_(Carulli,_Gustavo)&prop=images&imlimit=100&format=json`

### IMSLP File Pages Listed by API (⚠️ Require Interactive Browser Bot-Check)
Direct fetches of `https://imslp.org/wiki/File:...` redirect to `https://imslp.org/friendlytest.html` (IMSLP Bot Check / Disclaimer). Download manually in a browser from the main work page above:

- **Vol. 1A–1E (Score, 1923 Lemoine)**: `File:PMLP1431500-39087009936396vol. 1a-e score.pdf`
- **Vol. 1A (Lavignac, Piano & Student, 1913/1923)**:
  - `File:PMLP1431500-lavignac - solfege des solfeges - 1a - piano - bw.pdf`
  - `File:PMLP1431500-lavignac - solfege des solfeges - 1a - student - bw.pdf`
- **Vol. 1–2 (Carulli / Lemoine / Danhauser, 1875–78)**:
  - `File:PMLP1431500-carulli lemoine danhauser solfege des solfeges vol.1.pdf`
  - `File:PMLP1431500-carulli lemoine danhauser solfege des solfeges vol.2.pdf`
- **Vol. 1–3 (G. Schirmer 1891, Danhauser/Cornell)**:
  - `File:PMLP49935-dannhauser1.pdf` (also on Archive.org above)
  - `File:PMLP49937-dannhauser2.pdf` (also on Archive.org above)
  - `File:PMLP49939-dannhauser3.pdf` (also on Archive.org above)
- **Vol. 2A–2C (Score, 1923 Lemoine)**: `File:PMLP1431500-39087009936404vol. 2a-c score.pdf`
- **Vol. 3A–3H (Score, 1923 Lemoine)**: `File:PMLP1431500-39087009936412vol. 3a-h score.pdf`
- **Vol. 3D & 3E (Lavignac, Piano & Student, scanned 2024)**:
  - `File:PMLP1431500-lavignac - solfege des solfeges - 3d - piano - bw.pdf`
  - `File:PMLP1431500-lavignac - solfege des solfeges - 3d - student - bw.pdf`
  - `File:PMLP1431500-lavignac - solfege des solfeges - 3e - piano - bw.pdf`
  - `File:PMLP1431500-lavignac - solfege des solfeges - 3e - student - bw.pdf`
- **Advanced Volumes 4–10 (Score, 1923 Lemoine)**:
  - `File:PMLP1431500-39087009936420vol. 4a-f score.pdf`
  - `File:PMLP1431500-39087009936438vol. 5a-5c score.pdf`
  - `File:PMLP1431500-39087009936438vol. 6a-6b score.pdf`
  - `File:PMLP1431500-39087009936446vol. 7a-7b score.pdf`
  - `File:PMLP1431500-39087009936446vol. 8a-8b score.pdf`
  - `File:PMLP1431500-39087009936453vol. 9a-9b score.pdf`
  - `File:PMLP1431500-39087009936453vol. 10a score.pdf`
