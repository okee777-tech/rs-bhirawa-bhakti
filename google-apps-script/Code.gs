/**
 * RS Bhirawa Bhakti — pemicu otomatis deploy (event-driven).
 * Edit Google Sheet -> dalam <=5 menit GitHub Actions jalan -> website update sendiri.
 *
 * ===== CARA PASANG (sekali saja) =====
 *   1) Tempel token di baris TOKEN_GITHUB di bawah (lihat tanda "TEMPEL DI SINI").
 *   2) Di editor Apps Script, jalankan fungsi simpanToken() (sekali).
 *   3) Jalankan fungsi setup() (sekali).
 *   4) Tes: edit satu sel di sheet, tunggu <=5 menit, cek situs.
 */

const PROP_TOKEN = 'GITHUB_PAT';
const PROP_PENDING = 'PENDING_EDIT';
const REPO = 'okee777-tech/rs-bhirawa-bhakti';
const WORKFLOW = 'deploy-jadwal.yml';

// ===== TEMPEL DI SINI =====
// Ganti teks 'TEMPEL_TOKEN_ANDA' dengan token GitHub Anda (diawali github_pat_...).
// Contoh: const TOKEN_GITHUB = 'github_pat_11AAABBBCCCDDD...';
const TOKEN_GITHUB = 'TEMPEL_TOKEN_ANDA';

/** Simpan token dari TOKEN_GITHUB ke penyimpanan script (jalankan sekali). */
function simpanToken() {
  if (TOKEN_GITHUB === 'TEMPEL_TOKEN_ANDA' || TOKEN_GITHUB === '') {
    Logger.log('⚠️ Anda belum menempel token. Isi TOKEN_GITHUB di baris atas dulu.');
    return;
  }
  PropertiesService.getScriptProperties().setProperty(PROP_TOKEN, TOKEN_GITHUB);
  Logger.log('OK: token tersimpan (panjang ' + TOKEN_GITHUB.length + ').');
}

/** Pasang trigger onEdit + penjadwal 5 menit (jalankan sekali). */
function setup() {
  const ss = SpreadsheetApp.getActive();
  const handlers = ScriptApp.getProjectTriggers().map(function (t) {
    return t.getHandlerFunction();
  });
  if (handlers.indexOf('onSheetEdit') === -1) {
    ScriptApp.newTrigger('onSheetEdit').forSpreadsheet(ss).onEdit().create();
  }
  if (handlers.indexOf('checkAndDeploy') === -1) {
    ScriptApp.newTrigger('checkAndDeploy').timeBased().everyMinutes(5).create();
  }
  Logger.log('OK: trigger onEdit + penjadwal 5 menit terpasang.');
}

/** Dipanggil setiap ada edit -> tandai "ada perubahan". */
function onSheetEdit(e) {
  PropertiesService.getScriptProperties().setProperty(PROP_PENDING, '1');
}

/** Dicek tiap 5 menit -> kalau ada perubahan, picu GitHub Actions. */
function checkAndDeploy() {
  const p = PropertiesService.getScriptProperties();
  if (p.getProperty(PROP_PENDING) !== '1') return;
  p.setProperty(PROP_PENDING, '0');

  const token = p.getProperty(PROP_TOKEN);
  if (!token) {
    Logger.log('Token belum di-set. Jalankan simpanToken() dulu.');
    return;
  }

  const url = 'https://api.github.com/repos/' + REPO +
      '/actions/workflows/' + WORKFLOW + '/dispatches';
  const resp = UrlFetchApp.fetch(url, {
    method: 'post',
    headers: {
      'Authorization': 'Bearer ' + token,
      'Accept': 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28'
    },
    payload: JSON.stringify({ ref: 'main' }),
    muteHttpExceptions: true
  });
  Logger.log('GitHub API: ' + resp.getResponseCode() + ' ' + resp.getContentText());
}

/** Buat tab "Layanan" + judul kolom + contoh isian (jalankan sekali). */
function setupLayanan() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Layanan');
  if (!sheet) sheet = ss.insertSheet('Layanan');

  const headers = ['Layanan', 'Ikon', 'Deskripsi', 'Foto', 'Telepon', 'Jadwal'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  const contoh = [
    ['Poli Umum', '🩺', 'Pemeriksaan dan pengobatan penyakit umum oleh dokter umum.', '', '0896-7171-3279', 'Senin – Sabtu, 08.00 – 20.00'],
    ['Poli Gigi & Mulut', '🦷', 'Perawatan gigi, tambal, cabut, dan pembersihan karang gigi.', '', '0896-7171-3279', 'Senin – Sabtu, 08.00 – 20.00'],
    ['Poli Anak', '👶', 'Layanan kesehatan bayi dan anak oleh dokter spesialis anak.', '', '0896-7171-3279', 'Senin – Sabtu, 08.00 – 20.00'],
    ['Poli Kandungan', '🤰', 'Pemeriksaan kehamilan dan kesehatan reproduksi wanita.', '', '0896-7171-3279', 'Senin – Sabtu, 08.00 – 20.00'],
    ['IGD 24 Jam', '🚑', 'Layanan gawat darurat siap siaga sepanjang waktu.', '', '0813-5715-8896', '24 Jam'],
    ['Rawat Inap', '🛏️', 'Kamar perawatan yang nyaman untuk pemulihan pasien.', '', '0896-7171-3279', '24 Jam'],
    ['Laboratorium', '🔬', 'Pemeriksaan laboratorium lengkap dan akurat.', '', '0896-7171-3279', 'Senin – Sabtu, 07.00 – 15.00'],
    ['Farmasi', '💊', 'Penyediaan obat dan konsultasi penggunaan obat.', '', '0896-7171-3279', '24 Jam']
  ];
  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, contoh.length, headers.length).setValues(contoh);
  }

  Logger.log('OK: tab "Layanan" siap. Isi kolom Foto & Telepon aslinya, lalu publish tab ini ke web.');
}

/** Buat tab "Galeri" + judul kolom + contoh isian (jalankan sekali). */
function setupGaleri() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Galeri');
  if (!sheet) sheet = ss.insertSheet('Galeri');

  const headers = ['Judul', 'Kategori', 'Foto', 'Tanggal', 'Deskripsi'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  const contoh = [
    ['Ruang Rawat Inap', 'Fasilitas', '', '17/09/2026', 'Kamar perawatan yang nyaman untuk pemulihan pasien.'],
    ['Kegiatan Donor Darah', 'Kegiatan', '', '17/09/2026', 'Kegiatan donor darah rutin RS Bhirawa Bhakti.'],
    ['Peralatan Laboratorium', 'Fasilitas', '', '17/09/2026', 'Peralatan laboratorium modern dan akurat.']
  ];
  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, contoh.length, headers.length).setValues(contoh);
  }

  Logger.log('OK: tab "Galeri" siap. Isi kolom Foto (link Google Drive), lalu publish tab ini ke web.');
}

/** Buat tab "Berita" + judul kolom + contoh isian (jalankan sekali). */
function setupBerita() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Berita');
  if (!sheet) sheet = ss.insertSheet('Berita');

  const headers = ['Judul', 'Tanggal', 'Kategori', 'Foto', 'Ringkasan', 'Isi'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  const contoh = [
    ['Pemeriksaan Kesehatan Gratis', '17/09/2026', 'Kegiatan', '',
     'Pemeriksaan kesehatan gratis untuk masyarakat umum.',
     'Pemeriksaan kesehatan gratis akan dilaksanakan di RS Bhirawa Bhakti.\nSyarat: membawa KTP dan kartu keluarga.'],
    ['Penambahan Jam Layanan Poli Anak', '17/09/2026', 'Pengumuman', '',
     'Poli Anak menambah jam layanan mulai bulan ini.',
     'Mulai bulan ini Poli Anak melayani pasien dengan jam lebih panjang.']
  ];
  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, contoh.length, headers.length).setValues(contoh);
  }

  Logger.log('OK: tab "Berita" siap. Isi konten aslinya, lalu publish tab ini ke web.');
}

/** Buat tab "Slider" + judul kolom + contoh isian (jalankan sekali). */
function setupSlider() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Slider');
  if (!sheet) sheet = ss.insertSheet('Slider');

  const headers = ['Gambar', 'Judul'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  const contoh = [
    ['https://drive.google.com/file/d/17g2k3O-UHZ5qQ_yeXwJZHGtdH9N4c7Iz/view?usp=sharing', ''],
    ['https://drive.google.com/file/d/1FUvTV8doopozAVURl5yTB73luDe_vxsb/view?usp=sharing', ''],
    ['https://drive.google.com/file/d/1ob9BKwpXbMNnnwYQ8PMZ7890AZ32TfAv/view?usp=sharing', '']
  ];
  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, contoh.length, headers.length).setValues(contoh);
  }

  Logger.log('OK: tab "Slider" siap. Ganti link Gambar & isi Judul (opsional), lalu publish tab ini ke web.');
}

/** Buat tab "Profil" (Kepala RS) + judul kolom + contoh isian (jalankan sekali). */
function setupProfil() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Profil');
  if (!sheet) sheet = ss.insertSheet('Profil');

  const headers = ['Foto', 'Nama', 'Pangkat', 'Visi'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  const contoh = [[
    'https://drive.google.com/file/d/1BHjnWB3Sl0i41F3qxNZHnWisSs2NXqrS/view?usp=drive_link',
    'dr. Hari Indratno, Sp.JP (K), FIHA',
    'Mayor Ckm · NRP. 11070048530182',
    'Menjadi Rumah Sakit Pilihan Utama dan Kebanggaan Prajurit TNI, PNS TNI AD dan Keluarganya serta Masyarakat Kota Malang dan sekitarnya.'
  ]];
  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, contoh.length, headers.length).setValues(contoh);
  }

  Logger.log('OK: tab "Profil" siap. Ganti foto/nama/pangkat/visi, lalu publish tab ini ke web.');
}

/** Buat tab "Pengumuman" (teks berjalan di atas halaman) — jalankan sekali. */
function setupPengumuman() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Pengumuman');
  if (!sheet) sheet = ss.insertSheet('Pengumuman');

  const headers = ['Teks'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, 3, 1).setValues([
      ['Selamat datang di website resmi RS Bhirawa Bhakti Malang 🏥'],
      ['IGD buka 24 jam — hubungi 0813-5715-8896'],
      ['Ikuti kegiatan & edukasi kesehatan kami di Instagram @rs_bhirawa_bhakti']
    ]);
  }

  Logger.log('OK: tab "Pengumuman" siap. Satu baris = satu pengumuman. Publish tab ini ke web.');
}

/** Buat tab "Kontak" (alamat/telepon/media sosial di footer) — jalankan sekali. */
function setupKontak() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Kontak');
  if (!sheet) sheet = ss.insertSheet('Kontak');

  const headers = ['Alamat', 'Telepon', 'TeleponUGD', 'Email', 'WhatsApp', 'Instagram', 'Facebook', 'YouTube'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, 1, headers.length).setValues([[
      'Jl. Panglima Sudirman D-9A, Malang',
      '0896-7171-3279',
      '0813-5715-8896',
      'rsbhirawabhakti@gmail.com',
      '',
      'https://www.instagram.com/rs_bhirawa_bhakti/',
      'https://www.facebook.com/share/18qV29v5Db/?mibextid=wwXIfr',
      ''
    ]]);
  }

  Logger.log('OK: tab "Kontak" siap. Isi kolom kosong bila belum ada. Publish tab ini ke web.');
}

/** Buat tab "Hero" (judul & deskripsi di beranda) — jalankan sekali. */
function setupHero() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Hero');
  if (!sheet) sheet = ss.insertSheet('Hero');

  const headers = ['Judul', 'Deskripsi', 'TeksTombol'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, 1, headers.length).setValues([[
      'Pelayanan Kesehatan | Profesional & Terpercaya untuk Anda dan Keluarga',
      'RS Bhirawa Bhakti melayani rawat jalan, rawat inap, dan layanan gawat darurat 24 jam dengan tenaga medis yang berpengalaman dan fasilitas modern.',
      'Lihat Dokter & Jadwal'
    ]]);
  }

  Logger.log('OK: tab "Hero" siap. Ganti judul/deskripsi/teks tombol, lalu publish tab ini ke web.');
}

/** Buat tab "Kegiatan" (acara/event mendatang) — jalankan sekali. */
function setupKegiatan() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Kegiatan');
  if (!sheet) sheet = ss.insertSheet('Kegiatan');

  const headers = ['Nama', 'Tanggal', 'Waktu', 'Tempat', 'Deskripsi'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, 3, headers.length).setValues([
      ['Penyuluhan Kesehatan Diabetes', '17/09/2026', '08.00 – 10.00', 'Aula RS Bhirawa Bhakti', 'Edukasi pencegahan & pengelolaan diabetes melitus untuk pasien dan keluarga.'],
      ['Donor Darah Rutin', '20/09/2026', '09.00 – 12.00', 'Lobby Utama', 'Ayo donor darah! Bekerja sama dengan PMI Kota Malang.'],
      ['Senam Sehat Lansia', '24/09/2026', '07.00 – 08.00', 'Halaman Parkir Timur', 'Senam bersama untuk lansia, gratis dan terbuka untuk umum.']
    ]);
  }

  Logger.log('OK: tab "Kegiatan" siap. Tanggal pakai format DD/MM/YYYY. Publish tab ini ke web.');
}

/** Buat tab "Review" (rating bintang Google) — jalankan sekali. */
function setupReview() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName('Review');
  if (!sheet) sheet = ss.insertSheet('Review');

  const headers = ['Rating', 'JumlahUlasan', 'LinkGoogle'];
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');

  if (sheet.getLastRow() < 2) {
    sheet.getRange(2, 1, 1, headers.length).setValues([[
      '4.8',
      '0',
      'https://share.google/pCeV6u0LFJbp1BMr4'
    ]]);
  }

  Logger.log('OK: tab "Review" siap. Isi angka Rating & JumlahUlasan sesuai Google, lalu publish tab ini ke web.');
}
