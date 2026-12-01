#!/usr/bin/env python3
"""
Bangun ulang blok jadwal di dokter.html dari data/jadwal-dokter.csv.

Sumber : data/jadwal-dokter.csv (dihasilkan tools/extract-jadwal.py)
Aturan : HANYA baris `sumber == "praktek"` yang ditampilkan.
          (Anastesi & Radiologi ber-sumber "jam_kerja" -> otomatis dilewati,
           karena itu jam jaga, bukan jadwal praktek poli.)

Output : menulis ulang isi di antara penanda
         <!-- JADWAL:MULAI --> ... <!-- JADWAL:SELESAI --> pada dokter.html
"""
import csv
import html
import json
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "jadwal-dokter.csv"
HTML = ROOT / "dokter.html"
INDEX = ROOT / "index.html"
LAYANAN_CSV = ROOT / "data" / "layanan.csv"
GALERI_CSV = ROOT / "data" / "galeri.csv"
BERITA_CSV = ROOT / "data" / "berita.csv"
SLIDER_CSV = ROOT / "data" / "slider.csv"
PROFIL_CSV = ROOT / "data" / "profil.csv"
PENGUMUMAN_CSV = ROOT / "data" / "pengumuman.csv"
KONTAK_CSV = ROOT / "data" / "kontak.csv"
HERO_CSV = ROOT / "data" / "hero.csv"
KEGIATAN_CSV = ROOT / "data" / "kegiatan.csv"
REVIEW_CSV = ROOT / "data" / "review.csv"
GALERI_HTML = ROOT / "galeri.html"
BERITA_HTML = ROOT / "berita.html"

MARK_MULAI = "<!-- JADWAL:MULAI -->"
MARK_SELESAI = "<!-- JADWAL:SELESAI -->"
IDX_MULAI = "<!-- DOKTER:MULAI -->"
IDX_SELESAI = "<!-- DOKTER:SELESAI -->"
LAY_MULAI = "<!-- LAYANAN:MULAI -->"
LAY_SELESAI = "<!-- LAYANAN:SELESAI -->"
GAL_MULAI = "<!-- GALERI:MULAI -->"
GAL_SELESAI = "<!-- GALERI:SELESAI -->"
BER_MULAI = "<!-- BERITA:MULAI -->"
BER_SELESAI = "<!-- BERITA:SELESAI -->"
BER_HOME_MULAI = "<!-- BERITA_HOME:MULAI -->"
BER_HOME_SELESAI = "<!-- BERITA_HOME:SELESAI -->"
SLI_MULAI = "<!-- SLIDER:MULAI -->"
SLI_SELESAI = "<!-- SLIDER:SELESAI -->"
PRO_MULAI = "<!-- PROFIL:MULAI -->"
PRO_SELESAI = "<!-- PROFIL:SELESAI -->"
PEN_MULAI = "<!-- PENGUMUMAN:MULAI -->"
PEN_SELESAI = "<!-- PENGUMUMAN:SELESAI -->"
KON_MULAI = "<!-- KONTAK:MULAI -->"
KON_SELESAI = "<!-- KONTAK:SELESAI -->"
SOS_MULAI = "<!-- SOSMED:MULAI -->"
SOS_SELESAI = "<!-- SOSMED:SELESAI -->"
HER_MULAI = "<!-- HERO:MULAI -->"
HER_SELESAI = "<!-- HERO:SELESAI -->"
KEG_MULAI = "<!-- KEGIATAN:MULAI -->"
KEG_SELESAI = "<!-- KEGIATAN:SELESAI -->"
REV_MULAI = "<!-- REVIEW:MULAI -->"
REV_SELESAI = "<!-- REVIEW:SELESAI -->"

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
HARI_IDX = {h: i for i, h in enumerate(HARI)}

# Urutan tampil poli + ikon. Poli lain yang tidak terdaftar ikut di belakang.
POLI_ORDER = [
    ("Poli Anak", "👶"),
    ("Poli Bedah", "🔪"),
    ("Poli Kandungan (Obgyn)", "🤰"),
    ("Poli Penyakit Dalam", "🩺"),
    ("Poli Jantung", "❤️"),
    ("Poli Saraf", "🧠"),
    ("Poli THT-KL", "👂"),
    ("Poli Gigi Spesialis", "🦷"),
]
ICON_DEFAULT = "🏥"


# Bentuk baku gelar spesialis (agar "Sp. pd" / "Sp PD" / "Sp.perio" -> "Sp.PD" dst).
DEGREE = {
    "sp.a": "Sp.A", "sp.b": "Sp.B", "sp.og": "Sp.OG", "sp.pd": "Sp.PD",
    "sp.jp": "Sp.JP", "sp.s": "Sp.S", "sp.n": "Sp.N", "sp.tht-kl": "Sp.THT-KL",
    "sp.bm": "Sp.BM", "sp.kg": "Sp.KG", "sp.kga": "Sp.KGA", "sp.perio": "Sp.Perio",
    "sp.rad": "Sp.Rad", "m.biomed": "M.Biomed",
}


def clean_nama(s):
    """Rapikan nama: spasi/koma, awalan dr./drg., Title Case, gelar Sp. dibakukan."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    s = re.sub(r"\bdrg\b\s*\.?", "drg. ", s, flags=re.I)  # drg / drg. -> "drg. "
    s = re.sub(r"\bdr\b\s*\.?", "dr. ", s, flags=re.I)    # dr / dr. / DR -> "dr. "
    # bakukan gelar: "Sp. OG" -> "Sp.OG", "Sp S." -> "Sp.S", "M.biomed" -> "M.Biomed"
    s = re.sub(r"\bSp\.\s+([A-Za-z-]+)", lambda m: "Sp." + m.group(1).upper(), s)
    s = re.sub(r"\bSp\s+([A-Za-z])\.", r"Sp.\1", s)
    s = re.sub(r"\bM\.\s*([A-Za-z]+)", lambda m: "M." + m.group(1).capitalize(), s)
    s = re.sub(r"\s+", " ", s).strip()
    out = []
    for tok in s.split():
        low = tok.lower().strip(",.")
        if low in ("dr", "drg"):
            out.append(low + ".")
        elif low in DEGREE:
            out.append(DEGREE[low])
        elif "." in tok:
            out.append(".".join(p.capitalize() for p in tok.split(".")))
        else:
            out.append(tok.capitalize())
    r = " ".join(out)
    r = re.sub(r"([A-Za-z])\s+(Sp\.)", r"\1, \2", r)       # "...M Sp.PD" -> "...M, Sp.PD"
    r = re.sub(r"(Sp\.[A-Za-z-]+)\s+(M\.)", r"\1, \2", r)  # "Sp.S M.Biomed" -> "Sp.S, M.Biomed"
    r = re.sub(r"\s+([,.])", r"\1", r)
    r = re.sub(r",(?!\s)", ", ", r)
    return r.strip()


def format_hari(days_idx):
    """Kumpulan indeks hari -> string kompak: 'Senin – Jumat', 'Senin, Rabu'."""
    days_idx = sorted(set(days_idx))
    runs, run = [], [days_idx[0]]
    for d in days_idx[1:]:
        if d == run[-1] + 1:
            run.append(d)
        else:
            runs.append(run)
            run = [d]
    runs.append(run)
    parts = []
    for r in runs:
        if len(r) >= 3:
            parts.append(f"{HARI[r[0]]} – {HARI[r[-1]]}")
        else:
            parts.extend(HARI[i] for i in r)
    return ", ".join(parts)


def jam_str(mulai, selesai):
    return f"{mulai} – {selesai}"


def foto_url(raw, size="w400"):
    """Kolom 'Foto' -> URL gambar siap pakai (drive thumbnail / URL langsung).

    Mendukung:
      - link Google Drive:  /file/d/<ID>/view, /open?id=<ID>, /uc?id=<ID>
      - ID Drive mentah (kode panjang saja)
      - URL gambar langsung (*.jpg/png/webp/gif)
    Mengembalikan "" bila tidak dikenali (agar tampil avatar inisial).
    """
    s = str(raw or "").strip()
    if not s:
        return ""
    if re.search(r"\.(png|jpe?g|webp|gif)(\?|$)", s, re.I):
        return s
    m = (re.search(r"/d/([A-Za-z0-9_-]{10,})", s)
         or re.search(r"[?&]id=([A-Za-z0-9_-]{10,})", s))
    fid = m.group(1) if m else ""
    if not fid and re.fullmatch(r"[A-Za-z0-9_-]{20,}", s):
        fid = s
    if not fid:
        return ""
    return f"https://drive.google.com/thumbnail?id={fid}&sz={size}"


def initials(name):
    """Inisial untuk avatar bila belum ada foto (buang dr./drg. dan gelar)."""
    kept = []
    for tok in re.split(r"[\s,]+", clean_nama(name)):
        tok = tok.strip()
        if not tok:
            continue
        low = tok.lower()
        if low in ("dr", "dr.", "drg", "drg."):
            continue
        if "." in tok:  # gelar: Sp.A / M.Biomed / dsb.
            continue
        kept.append(tok)
    letters = [t[0].upper() for t in kept[:2]]
    return "".join(letters) or "DR"


def scroll_wrap(inner, cls):
    """Bungkus carousel dengan tombol geser kiri/kanan."""
    return (f'<div class="scroll-wrap">\n'
            f'  <button type="button" class="scroll-btn scroll-btn-left" aria-label="Geser kiri">‹</button>\n'
            f'  <div class="{cls}">\n{inner}\n  </div>\n'
            f'  <button type="button" class="scroll-btn scroll-btn-right" aria-label="Geser kanan">›</button>\n'
            f'</div>')


def build_blocks(rows):
    """CSV -> daftar blok HTML per poli (kartu dokter, sudah urut)."""
    # filter & kelompokkan
    by_poli = OrderedDict()
    for r in rows:
        if r["sumber"] != "praktek":
            continue
        poli = r["poli"]
        by_poli.setdefault(poli, OrderedDict())
        dok = by_poli[poli].setdefault(
            r["dokter"], {"spes": r["spesialisasi"],
                          "foto": r.get("foto", ""),
                          "slots": OrderedDict()})
        key = (r["jam_mulai"], r["jam_selesai"])
        dok["slots"].setdefault(key, []).append(HARI_IDX[r["hari"]])

    # urutkan poli
    order_map = {name: i for i, (name, _) in enumerate(POLI_ORDER)}
    polis = sorted(by_poli.keys(), key=lambda p: order_map.get(p, len(POLI_ORDER)))
    icons = dict(POLI_ORDER)

    blocks = []
    for poli in polis:
        icon = icons.get(poli, ICON_DEFAULT)
        doctors = by_poli[poli]
        cards = []
        for name, d in doctors.items():
            nama = html.escape(clean_nama(name))
            url = foto_url(d.get("foto", ""))
            if url:
                avatar = (f'<div class="doctor-avatar">'
                          f'<img src="{html.escape(url)}" alt="{nama}" loading="lazy"></div>')
            else:
                avatar = f'<div class="doctor-avatar">{html.escape(initials(name))}</div>'
            spes = (f'<div class="spec">{html.escape(d["spes"])}</div>'
                    if d["spes"] else "")
            lines = []
            for slot, days in d["slots"].items():
                lines.append(f'<div class="sched-line">'
                             f'<b>{html.escape(format_hari(days))}</b> {html.escape(jam_str(*slot))}</div>')
            schedule = '<div class="schedule">' + "".join(lines) + "</div>"
            cards.append(
                f'<div class="card doctor-card">\n'
                f'  {avatar}\n'
                f'  <h3>{nama}</h3>\n'
                f'  {spes}\n'
                f'  {schedule}\n'
                f'</div>'
            )
        grid = '<div class="doctor-grid">\n' + "\n".join(cards) + "\n</div>"
        blocks.append(f'<h2 class="poli-title">{icon} {html.escape(poli)}</h2>\n{grid}')
    return blocks


def poli_spec(poli):
    """Label spesialisasi singkat untuk kartu beranda (dari nama poli)."""
    base = re.sub(r"^Poli\s+", "", poli)
    base = re.sub(r"\s*\(.*?\)", "", base)
    if base.lower().startswith("gigi"):
        return base
    return "Spesialis " + base


def compact_schedule(slots):
    """Ringkasan jadwal singkat untuk kartu beranda."""
    all_days = set()
    times = set()
    for (m, s), days in slots.items():
        all_days.update(days)
        times.add(jam_str(m, s))
    hari = format_hari(all_days)
    if len(times) == 1:
        return (f'Jadwal: <b>{html.escape(hari)}</b><br />'
                f'{html.escape(times.pop())} WIB')
    return f'Jadwal: <b>{html.escape(hari)}</b><br />Lihat jadwal lengkap'


def build_home_cards(rows):
    """Semua dokter -> kartu untuk beranda (scroll horizontal)."""
    by_poli = OrderedDict()
    for r in rows:
        if r["sumber"] != "praktek":
            continue
        poli = r["poli"]
        by_poli.setdefault(poli, OrderedDict())
        dok = by_poli[poli].setdefault(
            r["dokter"], {"foto": r.get("foto", ""), "slots": OrderedDict()})
        key = (r["jam_mulai"], r["jam_selesai"])
        dok["slots"].setdefault(key, []).append(HARI_IDX[r["hari"]])

    order_map = {name: i for i, (name, _) in enumerate(POLI_ORDER)}
    polis = sorted(by_poli.keys(), key=lambda p: order_map.get(p, len(POLI_ORDER)))

    cards = []
    for poli in polis:
        for name, d in by_poli[poli].items():
            nama = html.escape(clean_nama(name))
            url = foto_url(d.get("foto", ""))
            avatar = (f'<div class="doctor-avatar">'
                      f'<img src="{html.escape(url)}" alt="{nama}" loading="lazy"></div>'
                      if url else f'<div class="doctor-avatar">{html.escape(initials(name))}</div>')
            spec = html.escape(poli_spec(poli))
            schedule = compact_schedule(d["slots"])
            cards.append(
                f'<div class="card doctor-card">\n'
                f'  {avatar}\n'
                f'  <h3>{nama}</h3>\n'
                f'  <div class="spec">{spec}</div>\n'
                f'  <div class="schedule">{schedule}</div>\n'
                f'</div>'
            )
    return scroll_wrap("\n".join(cards), "doctor-scroll")


def build_layanan():
    """Kartu layanan + data modal untuk beranda (dari data/layanan.csv)."""
    if not LAYANAN_CSV.exists():
        return None
    with LAYANAN_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if (r.get("layanan") or "").strip()]
    if not rows:
        return None

    cards, data = [], []
    for i, r in enumerate(rows):
        nama = (r.get("layanan") or "").strip()
        ikon = (r.get("ikon") or "").strip() or "🏥"
        deskripsi = (r.get("deskripsi") or "").strip()
        telepon = (r.get("telepon") or "").strip()
        jadwal = (r.get("jadwal") or "").strip()
        foto = foto_url(r.get("foto", ""), size="w800")

        cards.append(
            f'<div class="card service-card" data-layanan="{i}" role="button" tabindex="0">\n'
            f'  <div class="icon">{html.escape(ikon)}</div>\n'
            f'  <h3>{html.escape(nama)}</h3>\n'
            f'  <p>{html.escape(deskripsi)}</p>\n'
            f'  <span class="service-more">Lihat info &amp; jadwal →</span>\n'
            f'</div>'
        )
        data.append({
            "nama": nama,
            "ikon": ikon,
            "deskripsi": deskripsi,
            "foto": foto,
            "telepon": telepon,
            "jadwal": jadwal,
        })

    scroll = scroll_wrap("\n".join(cards), "service-scroll")
    script = ('<script>window.LAYANAN_DATA = '
              + json.dumps(data, ensure_ascii=False)
              + ';</script>')
    return scroll + "\n" + script


def build_galeri():
    """Grid foto galeri + data lightbox (dari data/galeri.csv)."""
    if not GALERI_CSV.exists():
        return None
    with GALERI_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if (r.get("judul") or "").strip()]
    if not rows:
        return None

    items, data = [], []
    for i, r in enumerate(rows):
        judul = (r.get("judul") or "").strip()
        kategori = (r.get("kategori") or "").strip()
        deskripsi = (r.get("deskripsi") or "").strip()
        tanggal = (r.get("tanggal") or "").strip()
        foto = foto_url(r.get("foto", ""), size="w800")

        if foto:
            thumb = (f'<div class="gallery-thumb">'
                     f'<img src="{html.escape(foto)}" alt="{html.escape(judul)}" loading="lazy"></div>')
        else:
            thumb = '<div class="gallery-thumb">🖼️</div>'
        cat = (f'<span class="gallery-cat">{html.escape(kategori)}</span>'
               if kategori else "")
        items.append(
            f'<div class="card gallery-item" data-galeri="{i}" role="button" tabindex="0">\n'
            f'  {thumb}\n'
            f'  <div class="gallery-cap">\n'
            f'    <h3>{html.escape(judul)}</h3>\n'
            f'    {cat}\n'
            f'  </div>\n'
            f'</div>'
        )
        data.append({
            "judul": judul, "kategori": kategori, "deskripsi": deskripsi,
            "tanggal": tanggal, "foto": foto,
        })

    grid = '<div class="gallery-grid">\n' + "\n".join(items) + '\n</div>'
    script = ('<script>window.GALERI_DATA = '
              + json.dumps(data, ensure_ascii=False)
              + ';</script>')
    return grid + "\n" + script


def berita_data():
    """Baca data/berita.csv -> (list kartu HTML, list data modal), atau None."""
    if not BERITA_CSV.exists():
        return None
    with BERITA_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if (r.get("judul") or "").strip()]
    if not rows:
        return None

    items, data = [], []
    for i, r in enumerate(rows):
        judul = (r.get("judul") or "").strip()
        tanggal = (r.get("tanggal") or "").strip()
        kategori = (r.get("kategori") or "").strip()
        ringkasan = (r.get("ringkasan") or "").strip()
        isi = (r.get("isi") or "").strip()
        foto = foto_url(r.get("foto", ""), size="w800")

        if foto:
            thumb = (f'<div class="news-thumb">'
                     f'<img src="{html.escape(foto)}" alt="{html.escape(judul)}" loading="lazy"></div>')
        else:
            thumb = '<div class="news-thumb">📰</div>'
        meta_parts = [p for p in (kategori, tanggal) if p]
        meta = (f'<span class="meta">{html.escape(" · ".join(meta_parts))}</span>'
                if meta_parts else "")
        ringkas = f'<p>{html.escape(ringkasan)}</p>' if ringkasan else ""
        items.append(
            f'<div class="card news-card" data-berita="{i}" role="button" tabindex="0">\n'
            f'  {thumb}\n'
            f'  <div class="news-body">\n'
            f'    {meta}\n'
            f'    <h3>{html.escape(judul)}</h3>\n'
            f'    {ringkas}\n'
            f'    <span class="more">Baca selengkapnya →</span>\n'
            f'  </div>\n'
            f'</div>'
        )
        data.append({
            "judul": judul, "tanggal": tanggal, "kategori": kategori,
            "ringkasan": ringkasan, "isi": isi, "foto": foto,
        })
    return items, data


def build_berita():
    """Daftar berita + data modal untuk halaman berita.html."""
    res = berita_data()
    if not res:
        return None
    items, data = res
    lst = '<div class="news-list">\n' + "\n".join(items) + '\n</div>'
    script = ('<script>window.BERITA_DATA = '
              + json.dumps(data, ensure_ascii=False)
              + ';</script>')
    return lst + "\n" + script


def build_berita_home(limit=6):
    """Carousel berita + data modal untuk beranda (index.html)."""
    res = berita_data()
    if not res:
        return None
    items, data = res
    items = items[:limit]
    data = data[:limit]
    scroll = scroll_wrap("\n".join(items), "news-scroll")
    script = ('<script>window.BERITA_DATA = '
              + json.dumps(data, ensure_ascii=False)
              + ';</script>')
    return scroll + "\n" + script


def build_slider():
    """Slide hero beranda (dari data/slider.csv)."""
    if not SLIDER_CSV.exists():
        return None
    with SLIDER_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    slides = []
    for i, r in enumerate(rows):
        img = foto_url(r.get("gambar", ""), size="w1600")
        if not img:
            continue
        judul = (r.get("judul") or "").strip()
        alt = judul or f"RS Bhirawa Bhakti — slide {i + 1}"
        cap = (f'<div class="slide-caption">{html.escape(judul)}</div>' if judul else "")
        loading = "eager" if i == 0 else "lazy"
        slides.append(
            f'<div class="slide">\n'
            f'  <img src="{html.escape(img)}" alt="{html.escape(alt)}" loading="{loading}">\n'
            f'  {cap}\n'
            f'</div>'
        )
    if not slides:
        return None
    return "\n".join(slides)


def build_profil():
    """Kartu Kepala RS beranda (dari data/profil.csv)."""
    if not PROFIL_CSV.exists():
        return None
    with PROFIL_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    r = rows[0]
    nama = (r.get("nama") or "").strip()
    if not nama:
        return None
    pangkat = (r.get("pangkat") or "").strip()
    visi = (r.get("visi") or "").strip()
    foto = foto_url(r.get("foto", ""), size="w800")

    if foto:
        foto_html = (f'<div class="kepala-photo">\n'
                     f'  <img src="{html.escape(foto)}" alt="{html.escape(nama)}">\n'
                     f'</div>')
    else:
        foto_html = '<div class="kepala-photo">👨‍⚕️</div>'

    pangkat_html = (f'<div class="kepala-pangkat">{html.escape(pangkat)}</div>'
                    if pangkat else "")
    visi_html = (f'<p class="kepala-visi">“{html.escape(visi)}”</p>' if visi else "")

    return (
        '<div class="kepala-card">\n'
        f'  {foto_html}\n'
        '  <div class="kepala-body">\n'
        '    <span class="eyebrow">Sambutan</span>\n'
        '    <h2>Kepala Rumah Sakit Bhirawa Bhakti</h2>\n'
        f'    <div class="kepala-nama">{html.escape(nama)}</div>\n'
        f'    {pangkat_html}\n'
        f'    {visi_html}\n'
        '  </div>\n'
        '</div>'
    )


def build_pengumuman():
    """Teks berjalan (ticker) di atas halaman (dari data/pengumuman.csv)."""
    if not PENGUMUMAN_CSV.exists():
        return None
    with PENGUMUMAN_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    items = []
    for r in rows:
        teks = (r.get("teks") or "").strip()
        if teks:
            items.append(f'<span class="ticker-item">{html.escape(teks)}</span>')
    if not items:
        return None
    return "\n".join(items)


def _kontak_row():
    """Baris pertama data/kontak.csv -> dict, atau None."""
    if not KONTAK_CSV.exists():
        return None
    with KONTAK_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    r = rows[0]

    def g(k):
        return (r.get(k) or "").strip()
    return g


def build_kontak():
    """Kolom 'Hubungi Kami' di footer (dari data/kontak.csv)."""
    g = _kontak_row()
    if not g:
        return None
    alamat, telepon, teleponugd, email, whatsapp = g("alamat"), g("telepon"), g("teleponugd"), g("email"), g("whatsapp")
    if not any((alamat, telepon, teleponugd, email, whatsapp)):
        return None

    li = []
    if alamat:
        li.append(f'<li>📍 {html.escape(alamat)}</li>')
    if telepon:
        li.append(f'<li>📞 <a href="tel:{re.sub(r"[^0-9+]", "", telepon)}">{html.escape(telepon)}</a></li>')
    if teleponugd:
        li.append(f'<li>🚑 <a href="tel:{re.sub(r"[^0-9+]", "", teleponugd)}">{html.escape(teleponugd)} (UGD 24 Jam)</a></li>')
    if whatsapp:
        wa = re.sub(r"[^0-9]", "", whatsapp)
        li.append(f'<li>💬 <a href="https://wa.me/{wa}" target="_blank" rel="noopener">WhatsApp</a></li>')
    if email:
        li.append(f'<li>✉️ <a href="mailto:{html.escape(email)}">{html.escape(email)}</a></li>')
    if not li:
        return None
    return '<ul class="foot-contact">\n  ' + "\n  ".join(li) + "\n</ul>"


def build_sosmed():
    """Ikon media sosial di footer (dari data/kontak.csv)."""
    g = _kontak_row()
    if not g:
        return None
    links = []
    if g("instagram"):
        links.append(f'<a href="{html.escape(g("instagram"))}" target="_blank" rel="noopener" title="Instagram">📷</a>')
    if g("facebook"):
        links.append(f'<a href="{html.escape(g("facebook"))}" target="_blank" rel="noopener" title="Facebook">📘</a>')
    if g("youtube"):
        links.append(f'<a href="{html.escape(g("youtube"))}" target="_blank" rel="noopener" title="YouTube">▶️</a>')
    if not links:
        return None
    return '<div class="social-row">\n  ' + "\n  ".join(links) + "\n</div>"


def build_hero():
    """Judul + deskripsi + tombol hero beranda (dari data/hero.csv)."""
    if not HERO_CSV.exists():
        return None
    with HERO_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    r = rows[0]
    judul = (r.get("judul") or "").strip()
    if not judul:
        return None
    deskripsi = (r.get("deskripsi") or "").strip()
    tekstombol = (r.get("tekstombol") or "").strip() or "Lihat Dokter & Jadwal"

    # Dukung teks beraksen: "bagian biasa | bagian berwarna"
    if "|" in judul:
        normal, _, accent = judul.partition("|")
        h1 = (f'<h1>{html.escape(normal.strip())} '
              f'<span>{html.escape(accent.strip())}</span></h1>')
    else:
        h1 = f'<h1>{html.escape(judul)}</h1>'

    parts = [h1]
    if deskripsi:
        parts.append(f'<p class="lead">{html.escape(deskripsi)}</p>')
    parts.append(
        '<div class="hero-cta">\n'
        f'    <a href="dokter.html" class="btn btn-accent btn-lg">🩺 {html.escape(tekstombol)}</a>\n'
        '    <a href="komplain.html" class="btn btn-ghost-light btn-lg">Sampaikan Komplain</a>\n'
        '  </div>'
    )
    return "\n".join(parts)


BULAN_PENDEK = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _parse_tanggal(s):
    """'DD/MM/YYYY' -> (hari, bulan singkat). Bila gagal -> teks apa adanya."""
    s = (s or "").strip()
    m = re.match(r"(\d{1,2})\s*[/-]\s*(\d{1,2})(?:\s*[/-]\s*\d{2,4})?", s)
    if not m:
        return (s, "")
    hari = m.group(1)
    try:
        bulan = BULAN_PENDEK[int(m.group(2)) - 1]
    except (IndexError, ValueError):
        bulan = m.group(2)
    return (hari, bulan)


def build_kegiatan():
    """Daftar kegiatan/event mendatang (dari data/kegiatan.csv)."""
    if not KEGIATAN_CSV.exists():
        return None
    with KEGIATAN_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cards = []
    for r in rows:
        nama = (r.get("nama") or "").strip()
        if not nama:
            continue
        tanggal = (r.get("tanggal") or "").strip()
        waktu = (r.get("waktu") or "").strip()
        tempat = (r.get("tempat") or "").strip()
        deskripsi = (r.get("deskripsi") or "").strip()
        hari, bulan = _parse_tanggal(tanggal)
        meta = " · ".join(x for x in (waktu, tempat) if x)

        p = ['<div class="card event-card">',
             f'  <div class="event-date"><b>{html.escape(hari)}</b><span>{html.escape(bulan)}</span></div>',
             '  <div class="event-body">']
        if meta:
            p.append(f'    <span class="meta">{html.escape(meta)}</span>')
        p.append(f'    <h3>{html.escape(nama)}</h3>')
        if deskripsi:
            p.append(f'    <p>{html.escape(deskripsi)}</p>')
        p.append('  </div>')
        p.append('</div>')
        cards.append("\n".join(p))
    if not cards:
        return None
    return '<div class="grid grid-3">\n' + "\n".join(cards) + "\n</div>"


def build_review():
    """Badge rating Google (dari data/review.csv)."""
    if not REVIEW_CSV.exists():
        return None
    with REVIEW_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return None
    r = rows[0]
    rating = (r.get("rating") or "").strip()
    if not rating:
        return None
    jumlah = (r.get("jumlahulasan") or "").strip()
    link = (r.get("linkgoogle") or "").strip()

    try:
        val = float(rating)
    except ValueError:
        val = 0.0
    val = max(0.0, min(5.0, val))
    pct = round(val / 5.0 * 100.0, 1)
    tampil = "%g" % val

    if jumlah and jumlah != "0":
        count_html = f'<p class="review-count">Berdasarkan <b>{html.escape(jumlah)}</b> ulasan di Google</p>'
    else:
        count_html = '<p class="review-count">Ulasan di Google</p>'

    btn = ""
    if link:
        btn = (f'<a href="{html.escape(link)}" target="_blank" rel="noopener" class="btn btn-primary">'
               f'⭐ Beri Ulasan di Google</a>')

    return (
        '<div class="review-card">\n'
        '  <div class="review-head">\n'
        '    <span class="review-g">G</span>\n'
        '    <span class="review-title">Google Review</span>\n'
        '  </div>\n'
        f'  <div class="stars" aria-label="Rating {html.escape(tampil)} dari 5">\n'
        '    <span class="stars-bg">★★★★★</span>\n'
        f'    <span class="stars-fill" style="width:{pct}%">★★★★★</span>\n'
        '  </div>\n'
        f'  <div class="review-score"><b>{html.escape(tampil)}</b> / 5</div>\n'
        f'  {count_html}\n'
        f'  {btn}\n'
        '</div>'
    )


def main():
    if not CSV.exists():
        raise SystemExit(f"FAIL: {CSV} belum ada. Jalankan tools/extract-jadwal.py dulu.")
    with CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    praktek = [r for r in rows if r["sumber"] == "praktek"]
    if not praktek:
        raise SystemExit("FAIL: tidak ada baris sumber=praktek di CSV.")

    html = HTML.read_text(encoding="utf-8")
    if MARK_MULAI not in html or MARK_SELESAI not in html:
        raise SystemExit(f"FAIL: penanda {MARK_MULAI}/{MARK_SELESAI} tidak ada di {HTML.name}")

    blocks = build_blocks(rows)
    generated = "\n\n".join(blocks)
    i1 = html.index(MARK_MULAI) + len(MARK_MULAI)
    i2 = html.index(MARK_SELESAI)
    html = html[:i1] + "\n" + generated + "\n      " + html[i2:]
    HTML.write_text(html, encoding="utf-8")

    n_poli = len(blocks)
    n_dok = len({r["dokter"] for r in praktek})
    print(f"✅ dokter.html ditulis ulang: {n_poli} poli, {n_dok} dokter, "
          f"{len(praktek)} slot jadwal.")

    # --- Beranda: kartu dokter (preview) ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if IDX_MULAI in idx and IDX_SELESAI in idx:
            home = build_home_cards(rows)
            k1 = idx.index(IDX_MULAI) + len(IDX_MULAI)
            k2 = idx.index(IDX_SELESAI)
            idx = idx[:k1] + "\n" + home + "\n      " + idx[k2:]
            INDEX.write_text(idx, encoding="utf-8")
            print(f"✅ index.html ditulis ulang: {n_dok} kartu dokter beranda.")
        else:
            print(f"⚠️ penanda {IDX_MULAI}/{IDX_SELESAI} tidak ada di index.html (beranda dilewati).")
    else:
        print("⚠️ index.html tidak ditemukan.")

    # --- Beranda: kartu layanan (klik -> modal) ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if LAY_MULAI in idx and LAY_SELESAI in idx:
            lay = build_layanan()
            if lay:
                l1 = idx.index(LAY_MULAI) + len(LAY_MULAI)
                l2 = idx.index(LAY_SELESAI)
                idx = idx[:l1] + "\n" + lay + "\n      " + idx[l2:]
                INDEX.write_text(idx, encoding="utf-8")
                n_lay = lay.count('class="card service-card"')
                print(f"✅ index.html: {n_lay} kartu layanan ditulis.")
            else:
                print("⚠️ data/layanan.csv kosong/tidak ada — kartu layanan dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {LAY_MULAI}/{LAY_SELESAI} tidak ada di index.html.")

    # --- Beranda: carousel berita terbaru ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if BER_HOME_MULAI in idx and BER_HOME_SELESAI in idx:
            bhome = build_berita_home()
            if bhome:
                h1 = idx.index(BER_HOME_MULAI) + len(BER_HOME_MULAI)
                h2 = idx.index(BER_HOME_SELESAI)
                idx = idx[:h1] + "\n" + bhome + "\n      " + idx[h2:]
                INDEX.write_text(idx, encoding="utf-8")
                n_bh = bhome.count('class="card news-card"')
                print(f"✅ index.html: {n_bh} berita beranda ditulis.")
            else:
                print("⚠️ data/berita.csv kosong/tidak ada — berita beranda dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {BER_HOME_MULAI}/{BER_HOME_SELESAI} tidak ada di index.html.")

    # --- Beranda: slider hero ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if SLI_MULAI in idx and SLI_SELESAI in idx:
            sli = build_slider()
            if sli:
                s1 = idx.index(SLI_MULAI) + len(SLI_MULAI)
                s2 = idx.index(SLI_SELESAI)
                idx = idx[:s1] + "\n" + sli + "\n      " + idx[s2:]
                INDEX.write_text(idx, encoding="utf-8")
                n_sli = sli.count('class="slide"')
                print(f"✅ index.html: {n_sli} slide ditulis.")
            else:
                print("⚠️ data/slider.csv kosong/tidak ada — slider dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {SLI_MULAI}/{SLI_SELESAI} tidak ada di index.html.")

    # --- Beranda: profil kepala RS ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if PRO_MULAI in idx and PRO_SELESAI in idx:
            pro = build_profil()
            if pro:
                p1 = idx.index(PRO_MULAI) + len(PRO_MULAI)
                p2 = idx.index(PRO_SELESAI)
                idx = idx[:p1] + "\n" + pro + "\n      " + idx[p2:]
                INDEX.write_text(idx, encoding="utf-8")
                print("✅ index.html: profil kepala RS ditulis.")
            else:
                print("⚠️ data/profil.csv kosong/tidak ada — profil dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {PRO_MULAI}/{PRO_SELESAI} tidak ada di index.html.")

    # --- Beranda: pengumuman berjalan (ticker) ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if PEN_MULAI in idx and PEN_SELESAI in idx:
            pen = build_pengumuman()
            if pen:
                q1 = idx.index(PEN_MULAI) + len(PEN_MULAI)
                q2 = idx.index(PEN_SELESAI)
                idx = idx[:q1] + "\n" + pen + "\n      " + idx[q2:]
                INDEX.write_text(idx, encoding="utf-8")
                print(f"✅ index.html: {pen.count('ticker-item')} pengumuman ditulis.")
            else:
                print("⚠️ data/pengumuman.csv kosong/tidak ada — ticker dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {PEN_MULAI}/{PEN_SELESAI} tidak ada di index.html.")

    # --- Beranda: judul & deskripsi hero ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if HER_MULAI in idx and HER_SELESAI in idx:
            her = build_hero()
            if her:
                j1 = idx.index(HER_MULAI) + len(HER_MULAI)
                j2 = idx.index(HER_SELESAI)
                idx = idx[:j1] + "\n" + her + "\n          " + idx[j2:]
                INDEX.write_text(idx, encoding="utf-8")
                print("✅ index.html: teks hero ditulis.")
            else:
                print("⚠️ data/hero.csv kosong/tidak ada — hero dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {HER_MULAI}/{HER_SELESAI} tidak ada di index.html.")

    # --- Footer: kolom 'Hubungi Kami' ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if KON_MULAI in idx and KON_SELESAI in idx:
            kon = build_kontak()
            if kon:
                k1 = idx.index(KON_MULAI) + len(KON_MULAI)
                k2 = idx.index(KON_SELESAI)
                idx = idx[:k1] + "\n" + kon + "\n          " + idx[k2:]
                INDEX.write_text(idx, encoding="utf-8")
                print("✅ index.html: kontak footer ditulis.")
            else:
                print("⚠️ data/kontak.csv kosong/tidak ada — kontak dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {KON_MULAI}/{KON_SELESAI} tidak ada di index.html.")

    # --- Footer: ikon media sosial ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if SOS_MULAI in idx and SOS_SELESAI in idx:
            sos = build_sosmed()
            if sos:
                o1 = idx.index(SOS_MULAI) + len(SOS_MULAI)
                o2 = idx.index(SOS_SELESAI)
                idx = idx[:o1] + "\n" + sos + "\n          " + idx[o2:]
                INDEX.write_text(idx, encoding="utf-8")
                print("✅ index.html: ikon media sosial ditulis.")
            else:
                print("⚠️ data/kontak.csv kosong/tidak ada — sosmed dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {SOS_MULAI}/{SOS_SELESAI} tidak ada di index.html.")

    # --- Beranda: kegiatan/event mendatang ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if KEG_MULAI in idx and KEG_SELESAI in idx:
            keg = build_kegiatan()
            if keg:
                e1 = idx.index(KEG_MULAI) + len(KEG_MULAI)
                e2 = idx.index(KEG_SELESAI)
                idx = idx[:e1] + "\n" + keg + "\n      " + idx[e2:]
                INDEX.write_text(idx, encoding="utf-8")
                n_keg = keg.count('class="card event-card"')
                print(f"✅ index.html: {n_keg} kegiatan ditulis.")
            else:
                print("⚠️ data/kegiatan.csv kosong/tidak ada — kegiatan dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {KEG_MULAI}/{KEG_SELESAI} tidak ada di index.html.")

    # --- Beranda: badge review Google ---
    if INDEX.exists():
        idx = INDEX.read_text(encoding="utf-8")
        if REV_MULAI in idx and REV_SELESAI in idx:
            rev = build_review()
            if rev:
                v1 = idx.index(REV_MULAI) + len(REV_MULAI)
                v2 = idx.index(REV_SELESAI)
                idx = idx[:v1] + "\n" + rev + "\n      " + idx[v2:]
                INDEX.write_text(idx, encoding="utf-8")
                print("✅ index.html: badge review Google ditulis.")
            else:
                print("⚠️ data/review.csv kosong/tidak ada — review dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {REV_MULAI}/{REV_SELESAI} tidak ada di index.html.")

    # --- Galeri ---
    if GALERI_HTML.exists():
        ghtml = GALERI_HTML.read_text(encoding="utf-8")
        if GAL_MULAI in ghtml and GAL_SELESAI in ghtml:
            gal = build_galeri()
            if gal:
                g1 = ghtml.index(GAL_MULAI) + len(GAL_MULAI)
                g2 = ghtml.index(GAL_SELESAI)
                ghtml = ghtml[:g1] + "\n" + gal + "\n      " + ghtml[g2:]
                GALERI_HTML.write_text(ghtml, encoding="utf-8")
                n_gal = gal.count('class="card gallery-item"')
                print(f"✅ galeri.html: {n_gal} foto ditulis.")
            else:
                print("⚠️ data/galeri.csv kosong/tidak ada — galeri dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {GAL_MULAI}/{GAL_SELESAI} tidak ada di galeri.html.")

    # --- Berita ---
    if BERITA_HTML.exists():
        bhtml = BERITA_HTML.read_text(encoding="utf-8")
        if BER_MULAI in bhtml and BER_SELESAI in bhtml:
            ber = build_berita()
            if ber:
                b1 = bhtml.index(BER_MULAI) + len(BER_MULAI)
                b2 = bhtml.index(BER_SELESAI)
                bhtml = bhtml[:b1] + "\n" + ber + "\n      " + bhtml[b2:]
                BERITA_HTML.write_text(bhtml, encoding="utf-8")
                n_ber = ber.count('class="card news-card"')
                print(f"✅ berita.html: {n_ber} berita ditulis.")
            else:
                print("⚠️ data/berita.csv kosong/tidak ada — berita dibiarkan apa adanya.")
        else:
            print(f"⚠️ penanda {BER_MULAI}/{BER_SELESAI} tidak ada di berita.html.")


if __name__ == "__main__":
    main()
