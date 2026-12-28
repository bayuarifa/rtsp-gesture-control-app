# RTSP Gesture Control

> ⚠️ **TAHAP UJI COBA (BETA)**
> Proyek ini masih diuji dan bisa berubah tanpa pemberitahuan. Sudah diuji pada Home Assistant OS Intel/AMD 64-bit dengan satu kamera RTSP. Belum diuji luas pada banyak kamera, perangkat lain, atau Raspberry Pi.
> Pengenalan wajah bukan sistem keamanan dan tidak mengecek foto palsu. **Jangan dipakai untuk kunci, alarm, atau kontrol akses.** Pakai untuk lampu atau kipas saja.
>
<a href="https://saweria.co/bayuaziz"><img src="saweria-rp.svg" alt="Traktir lewat Saweria"></a>

Aplikasi (app) Home Assistant yang membaca video CCTV lewat RTSP, mengenali gerakan tangan di komputer Anda sendiri, lalu mengirim pesan ke Home Assistant. Anda memakai pesan itu untuk menyalakan atau mematikan perangkat lewat Automation. Tidak ada layanan awan dan tidak ada biaya langganan.

*English summary: a Home Assistant OS (amd64) app that recognizes hand gestures from RTSP cameras locally and fires a `rtsp_gesture_detected` event that you wire to automations. Optional local face matching. Beta; not for locks, alarms, or access control. The documentation below is in Indonesian.*

## Daftar isi

1. [Cara kerja](#cara-kerja)
2. [Yang perlu disiapkan](#yang-perlu-disiapkan)
3. [Langkah 1: Pasang aplikasi](#langkah-1-pasang-aplikasi)
4. [Langkah 2: Isi data kamera](#langkah-2-isi-data-kamera)
5. [Langkah 3: Tes kamera dan gesture](#langkah-3-tes-kamera-dan-gesture)
6. [Langkah 4: Daftarkan wajah (opsional)](#langkah-4-daftarkan-wajah-opsional)
7. [Langkah 5: Kirim pesan ke Home Assistant](#langkah-5-kirim-pesan-ke-home-assistant)
8. [Langkah 6: Buat Automation](#langkah-6-buat-automation)
9. [Banyak kamera dan banyak ruangan](#banyak-kamera-dan-banyak-ruangan)
10. [Referensi pengaturan](#referensi-pengaturan)
11. [Jika ada masalah](#jika-ada-masalah)
12. [Keterbatasan yang diketahui](#keterbatasan-yang-diketahui)
13. [Privasi dan keamanan](#privasi-dan-keamanan)
14. [Dukung proyek ini](#dukung-proyek-ini)

## Cara kerja

```text
CCTV (RTSP) → aplikasi ini mengenali gesture → pesan "rtsp_gesture_detected" → Automation → lampu/kipas
```

- **Aplikasi** hanya mendeteksi dan mengirim pesan. Ia tidak menyalakan perangkat sendiri.
- **Automation** di Home Assistant memutuskan perangkat apa yang dikendalikan. Karena itu, kamera di ruangan berbeda bisa mengendalikan perangkat berbeda.
- **Cek wajah** bersifat opsional. Jika diaktifkan, pesan hanya dikirim saat wajah yang cocok terdeteksi pada frame yang sama.

Gesture yang dikenali: `Open_Palm` (telapak terbuka), `Closed_Fist` (kepal), `Thumb_Up` (jempol ke atas), `Thumb_Down` (jempol ke bawah), `Victory` (dua jari), `Pointing_Up` (telunjuk ke atas), dan `ILoveYou`.

## Yang perlu disiapkan

- Home Assistant OS dengan prosesor **Intel/AMD 64-bit**. Belum didukung: Raspberry Pi dan perangkat ARM.
- CCTV dengan alamat **RTSP** yang bisa dijangkau dari Home Assistant.
- Username dan password kamera, jika kamera memakainya.
- Nama perangkat Home Assistant yang akan dikendalikan, misalnya `light.lampu_ruang_tamu`. Cari di **Settings → Devices & services → Entities**.
- Koneksi internet saat pemasangan pertama, untuk mengunduh paket dan model.

## Langkah 1: Pasang aplikasi

1. Buka Home Assistant, lalu **Settings → Apps → Install app**.
2. Klik **⋮** (tiga titik) di kanan atas, pilih **Repositories**.
3. Tempel alamat repo GitHub ini, klik **Add**, lalu tutup jendelanya.
4. Klik **⋮ → Check for updates**.
5. Pilih **RTSP Gesture Control 1.0**, lalu klik **Install**. Tunggu beberapa menit.

Jika muncul error `could not read Username for 'https://github.com'`, repo masih **Private**. Repo harus **Public** agar Home Assistant bisa membacanya.

**Alternatif tanpa GitHub:** unduh repo ini, lalu salin folder `rtsp_gesture_control_final` ke folder `/addons` lewat Studio Code Server. Pastikan `config.yaml` berada langsung di `/addons/rtsp_gesture_control_final/config.yaml`. Setelah itu lakukan langkah 4 dan 5 di atas, dan cari aplikasinya di bagian **Local apps**.

## Langkah 2: Isi data kamera

1. Buka aplikasi **RTSP Gesture Control 1.0**, lalu tab **Configuration**.
2. Tambahkan satu kamera dan isi kolomnya:

| Kolom | Isi | Contoh |
|---|---|---|
| `id` | Nama pendek kamera. Huruf kecil, angka, dan `_`. Harus unik. | `ruang_tamu` |
| `enabled` | `true` agar kamera aktif | `true` |
| `room` | Nama ruangan (boleh kosong) | `Ruang Tamu` |
| `rtsp_url` | Alamat RTSP **tanpa** username dan password | `rtsp://192.168.1.10:554/stream` |
| `username` | Username kamera | `admin` |
| `password` | Password kamera. Ketik apa adanya, termasuk karakter `@` | |
| `require_face` | Biarkan `false` dulu | `false` |

3. Biarkan `mode` bernilai **`monitor`**. Mode ini hanya mencatat di Log dan belum mengirim apa pun ke Home Assistant.
4. Klik **Save**.

Contoh isi Configuration lengkap:

```yaml
mode: monitor
cameras:
  - id: ruang_tamu
    room: Ruang Tamu
    enabled: true
    rtsp_url: rtsp://192.168.1.10:554/stream
    username: ganti_username
    password: ganti_password
    require_face: false
fps_per_camera: 5
confidence: 0.5
confirm_frames: 1
cooldown_seconds: 2
```

**Cara menemukan alamat RTSP:** lihat buku manual atau situs pembuat kamera. Bentuknya berbeda tiap merek, misalnya `rtsp://IP:554/cam/realmonitor?channel=1&subtype=0` atau `rtsp://IP:554/Streaming/Channels/101`. Contoh itu hanya gambaran, jadi cocokkan dengan kamera Anda. Sebelum mencoba di sini, pastikan alamatnya bisa diputar di aplikasi seperti VLC.

**Jangan menulis username dan password di dalam `rtsp_url`.** Isi di kolom `username` dan `password`.

## Langkah 3: Tes kamera dan gesture

1. Di halaman aplikasi, klik **Start**.
2. Buka tab **Log**.
3. Tunggu baris seperti ini:

```text
RTSP Gesture Control 1.0 | monitor | 1 feed(s)
[ruang_tamu] FIRST_FRAME
```

`FIRST_FRAME` artinya video dari kamera sudah diterima.

4. Berdiri di depan kamera dan tunjukkan **telapak tangan terbuka**. Log seharusnya menampilkan:

```text
[ruang_tamu] GESTURE Open_Palm
```

Baris peringatan berawalan `W0000` dari MediaPipe bukan error. Abaikan.

## Langkah 4: Daftarkan wajah (opsional)

Lewati langkah ini jika Anda tidak perlu mengecek wajah.

1. Pastikan aplikasi berjalan dan Log sudah menampilkan `FIRST_FRAME`.
2. Di halaman aplikasi, klik **Open Web UI**.
3. Pilih kamera, lalu klik **Daftarkan wajah**.
4. Dekatkan wajah ke kamera dengan cahaya cukup. **Pastikan hanya wajah Anda yang terlihat.** Sistem mengambil 5 sampel otomatis. Tunggu sampai statusnya berhasil.
5. Kembali ke **Configuration**, ubah `require_face` menjadi `true` pada kamera yang ingin dicek wajahnya, lalu **Save → Restart**.
6. Tunjukkan gesture lagi. Log akan menampilkan:
   - `FACE VERIFIED`: wajah cocok, pesan boleh dikirim.
   - `FACE BLOCKED`: wajah tidak cocok atau tidak terbaca, pesan ditahan.

Satu profil wajah berlaku untuk semua kamera. Pendaftaran baru menggantikan profil lama. Tombol **Hapus data wajah** di Web UI menghapus profil. Daftarkan wajah hanya dengan persetujuan orangnya.

## Langkah 5: Kirim pesan ke Home Assistant

1. Buka **Configuration**, ubah `mode` menjadi **`event`**, lalu **Save → Restart**.
2. Buka **Developer Tools → Events** di Home Assistant.
3. Di kolom **Listen to events**, ketik `rtsp_gesture_detected`, lalu klik **Start listening**.
4. Tunjukkan gesture ke kamera. Pesan berikut seharusnya muncul:

```yaml
event_type: rtsp_gesture_detected
data:
  camera_id: ruang_tamu
  room: Ruang Tamu
  gesture: Open_Palm
```

Di Log aplikasi, Anda juga akan melihat baris `EVENT Open_Palm: HTTP 200`.

Satu gesture yang ditahan hanya mengirim satu pesan. Lepaskan tangan sebentar sebelum mengulang.

## Langkah 6: Buat Automation

1. Buka **Settings → Automations & scenes → Create automation → Create new automation**.
2. Klik **⋮ → Edit in YAML**, hapus semua isinya, lalu tempel ini:

```yaml
alias: Gesture ruang tamu - lampu ON dan OFF
description: Telapak terbuka = ON, jempol ke atas = OFF.
triggers:
  - trigger: event
    event_type: rtsp_gesture_detected
    event_data:
      camera_id: ruang_tamu
      gesture: Open_Palm
    id: lampu_on
  - trigger: event
    event_type: rtsp_gesture_detected
    event_data:
      camera_id: ruang_tamu
      gesture: Thumb_Up
    id: lampu_off
conditions: []
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: lampu_on
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.lampu_ruang_tamu
      - conditions:
          - condition: trigger
            id: lampu_off
        sequence:
          - action: light.turn_off
            target:
              entity_id: light.lampu_ruang_tamu
mode: queued
max: 5
```

3. **Ganti dua hal** sesuai milik Anda:
   - `camera_id: ruang_tamu` menjadi `id` kamera Anda (muncul dua kali).
   - `light.lampu_ruang_tamu` menjadi nama perangkat Anda. Jika perangkatnya saklar, ganti `light.turn_on` dan `light.turn_off` menjadi `switch.turn_on` dan `switch.turn_off`, dan nama perangkatnya menjadi `switch.…`.
4. Klik **Save**, lalu uji: telapak terbuka menyalakan, jempol ke atas mematikan.

## Banyak kamera dan banyak ruangan

Tambahkan satu kamera per ruangan di **Configuration**, masing-masing dengan `id` berbeda, misalnya `ruang_tamu`, `kamar`, `dapur`. Lalu **gandakan Automation** dan ubah `camera_id` serta perangkatnya. Gesture di kamera `kamar` hanya menjalankan Automation yang memakai `camera_id: kamar`.

Kamera dengan dua lensa dimasukkan sebagai dua kamera, masing-masing dengan alamat RTSP lensanya.

Kamera yang tidak dipakai sementara bisa dimatikan dengan `enabled: false`.

## Referensi pengaturan

| Pengaturan | Nilai awal | Fungsi |
|---|---|---|
| `mode` | `monitor` | `monitor` hanya mencatat di Log. `event` mengirim pesan ke Home Assistant. |
| `cameras[].id` | | Nama unik kamera, 1 sampai 40 karakter: huruf kecil, angka, `_`. Dipakai di Automation. |
| `cameras[].enabled` | `true` | `false` mematikan kamera tanpa menghapusnya. |
| `cameras[].room` | | Nama ruangan. Jika kosong, memakai `id`. |
| `cameras[].rtsp_url` | | Alamat RTSP tanpa username dan password. |
| `cameras[].username`, `password` | | Isi keduanya jika kamera memakai login. |
| `cameras[].require_face` | `false` | `true` memblokir pesan jika wajah terdaftar tidak terverifikasi. |
| `fps_per_camera` | 5 | Berapa kali per detik video diperiksa, 1 sampai 10. Makin besar, makin berat untuk komputer. |
| `confidence` | 0.5 | Seberapa yakin gesture harus dikenali, 0.1 sampai 1. |
| `confirm_frames` | 1 | Jumlah frame berturut-turut yang harus cocok, 1 sampai 5. |
| `cooldown_seconds` | 2 | Jeda minimal sebelum gesture yang sama dikirim lagi, 1 sampai 30 detik. Berlaku per kamera dan gesture. |

Tidak ada kolom aksi perangkat di aplikasi. Semua aksi diatur lewat Automation.

## Jika ada masalah

| Gejala | Penyebab umum | Yang dilakukan |
|---|---|---|
| Install gagal, `could not read Username` | Repo GitHub masih Private | Jadikan repo Public |
| Tidak ada `FIRST_FRAME` | Alamat RTSP, username, atau password salah. Kamera tidak terjangkau. | Cek alamat dan login. Tes dulu dengan VLC. |
| `RTSP_RECONNECT` berulang | Kamera membatasi jumlah koneksi, atau jaringan tidak stabil | Hentikan aplikasi lain yang memakai kamera yang sama. Cek kabel dan Wi-Fi. |
| Banyak baris `[hevc] Could not find ref…` | Kamera mengirim video H.265 yang rusak sebagian | Aplikasi tidak bisa memperbaikinya. Coba stream kedua (substream) kamera, atau ubah pengaturan video kamera jika bisa. |
| `GESTURE None` terus | Tangan terlalu kecil atau jauh, cahaya kurang | Dekatkan tangan, tunjukkan telapak menghadap kamera |
| `FACE BLOCKED` terus | Wajah belum terdaftar, terlalu kecil, atau ada banyak wajah | Daftarkan ulang wajah dari jarak yang biasa dipakai. Pastikan hanya satu wajah terlihat. |
| Tidak ada pesan di Developer Tools | `mode` masih `monitor` | Ubah ke `event`, lalu Save dan Restart |
| Pesan muncul tapi perangkat diam | `camera_id` atau nama perangkat di Automation salah | Samakan dengan Configuration dan daftar Entities |
| Respons terlambat | Penyebab bisa dari kamera, pemrosesan wajah, atau jaringan. Belum diukur. | Coba matikan `require_face` untuk melihat apakah jeda berkurang. |

Jika bertanya di GitHub, sertakan baris Log yang bermasalah. **Hapus password, token, dan alamat kamera pribadi** sebelum menempelkannya.

## Keterbatasan yang diketahui

- Jika `require_face` aktif dan ada beberapa wajah di depan kamera, pesan diblokir.
- Ada jeda dari gesture sampai perangkat bereaksi. Penyebabnya belum diukur.
- Tidak ada jaminan akurasi pada jarak 3 sampai 4 meter. Hasilnya tergantung ukuran wajah di video.
- Pengenalan wajah tidak mengecek foto palsu dan tidak membuktikan bahwa tangan milik wajah yang terdeteksi.
- Hanya diuji pada Home Assistant OS Intel/AMD 64-bit. Belum diuji luas pada banyak kamera.
- Aplikasi tidak memperbaiki video kamera yang rusak.

## Privasi dan keamanan

- Pemrosesan video berjalan di komputer Home Assistant Anda. Video tidak dikirim ke layanan luar.
- Foto wajah tidak disimpan. Yang tersimpan hanya data angka wajah di penyimpanan aplikasi. Data ini ikut masuk ke backup Home Assistant, jadi perlakukan backup sebagai data pribadi.
- Password kamera disembunyikan di formulir, tetapi itu tidak berarti terenkripsi di penyimpanan.
- Jangan unggah konfigurasi asli, password, token, atau data wajah ke GitHub.
- Jangan pakai untuk kunci, alarm, atau kontrol akses.

## Dukung proyek ini

Jika proyek ini membantu, Anda bisa mendukungnya di

<a href="https://saweria.co/bayuaziz"><img src="saweria-rp.svg" alt="Traktir lewat Saweria"></a>
