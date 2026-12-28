# Panduan Pemakaian untuk Pemula

> ⚠️ **Tahap uji coba (beta).** Sudah diuji pada Home Assistant OS Intel/AMD 64-bit dengan satu kamera RTSP. Belum diuji luas.

## 1. Apa fungsi aplikasi ini?

Aplikasi ini melihat video dari CCTV Anda (lewat alamat RTSP). Saat ada tangan membuat gerakan tertentu, misalnya telapak tangan terbuka atau jempol, aplikasi mengirim **pesan** ke Home Assistant. Pesan itu bernama `rtsp_gesture_detected`.

Aplikasi **tidak menyalakan lampu sendiri**. Anda membuat **Automation** di Home Assistant yang menerima pesan itu lalu menyalakan atau mematikan perangkat. Dengan cara ini, setiap kamera di setiap ruangan bisa mengendalikan perangkat yang berbeda.

Jika diaktifkan, aplikasi juga bisa mengecek apakah wajah yang terlihat cocok dengan wajah yang sudah Anda daftarkan.

**Jangan pakai untuk kunci pintu, alarm, atau kontrol akses.** Pengenalan wajah di sini tidak bisa membedakan wajah asli dari foto, dan tidak membuktikan bahwa tangan milik wajah yang terlihat.

## 2. Yang perlu disiapkan

- Home Assistant OS dengan prosesor **Intel/AMD 64-bit** (bukan Raspberry Pi).
- CCTV yang punya alamat **RTSP** dan bisa dijangkau dari Home Assistant.
- Username dan password kamera (jika kamera memakainya).
- Nama perangkat di Home Assistant yang ingin dikendalikan, misalnya `light.lampu_ruang_tamu`. Cari di **Settings → Devices & services → Entities**.
- Koneksi internet saat pemasangan pertama, untuk mengunduh paket dan model.

## 3. Langkah 1 — Pasang aplikasi

1. Buka Home Assistant, lalu **Settings → Apps → Install app**.
2. Klik **⋮** (tiga titik) di kanan atas, pilih **Repositories**.
3. Tempel alamat repo GitHub proyek ini, lalu klik **Add** dan tutup jendelanya.
4. Klik **⋮ → Check for updates**.
5. Pilih **RTSP Gesture Control 1.0**, lalu klik **Install**. Tunggu beberapa menit.

Jika muncul error `could not read Username for 'https://github.com'`, berarti repo masih **Private**. Repo harus **Public** agar Home Assistant bisa membacanya.

## 4. Langkah 2 — Isi data kamera

1. Buka aplikasi **RTSP Gesture Control 1.0**, lalu tab **Configuration**.
2. Tambahkan satu kamera dan isi kolomnya:

| Kolom | Isi | Contoh |
|---|---|---|
| `id` | Nama pendek kamera. Huruf kecil, angka, dan `_`. Harus unik. | `ruang_tamu` |
| `enabled` | `true` agar kamera aktif | `true` |
| `room` | Nama ruangan (boleh dikosongkan) | `Ruang Tamu` |
| `rtsp_url` | Alamat RTSP **tanpa** username dan password | `rtsp://192.168.1.10:554/stream` |
| `username` | Username kamera | `admin` |
| `password` | Password kamera. Ketik apa adanya, termasuk `@` | |
| `require_face` | Biarkan `false` dulu | `false` |

3. Biarkan `mode` bernilai **`monitor`**. Mode ini hanya mencatat di Log, belum mengirim apa pun ke Home Assistant.
4. Klik **Save**.

**Cara menemukan alamat RTSP:** lihat buku manual kamera atau situs pembuatnya. Bentuknya berbeda tiap merek, misalnya `rtsp://IP:554/cam/realmonitor?channel=1&subtype=0` atau `rtsp://IP:554/Streaming/Channels/101`. Contoh ini hanya gambaran, jadi cocokkan dengan kamera Anda.

**Penting:** jangan menulis username dan password di dalam `rtsp_url`. Isi di kolom `username` dan `password`.

## 5. Langkah 3 — Tes kamera dan gesture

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

Gesture yang dikenali: `Open_Palm` (telapak terbuka), `Closed_Fist` (kepal), `Thumb_Up` (jempol ke atas), `Thumb_Down` (jempol ke bawah), `Victory` (dua jari), `Pointing_Up` (telunjuk ke atas), dan `ILoveYou`.

Baris peringatan berawalan `W0000` dari MediaPipe bukan error. Abaikan.

## 6. Langkah 4 — Daftarkan wajah (opsional)

Lewati langkah ini jika Anda tidak perlu mengecek wajah.

1. Pastikan aplikasi berjalan dan Log sudah menampilkan `FIRST_FRAME`.
2. Di halaman aplikasi, klik **Open Web UI**.
3. Pilih kamera, lalu klik **Daftarkan wajah**.
4. Dekatkan wajah ke kamera dengan cahaya cukup. **Pastikan hanya wajah Anda yang terlihat.** Sistem mengambil 5 sampel otomatis. Tunggu sampai statusnya berhasil.
5. Kembali ke **Configuration**, ubah `require_face` menjadi `true` pada kamera yang ingin dicek wajahnya, lalu **Save → Restart**.
6. Tunjukkan gesture lagi. Log akan menampilkan:
   - `FACE VERIFIED`: wajah cocok, event boleh dikirim.
   - `FACE BLOCKED`: wajah tidak cocok atau tidak terbaca, event ditahan.

Yang tersimpan adalah data angka wajah di Home Assistant, bukan foto. Anda bisa menghapusnya lewat tombol **Hapus data wajah** di Web UI. Daftarkan wajah hanya dengan persetujuan orangnya.

## 7. Langkah 5 — Kirim pesan ke Home Assistant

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

## 8. Langkah 6 — Buat Automation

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
   - `camera_id: ruang_tamu` → `id` kamera Anda (muncul dua kali).
   - `light.lampu_ruang_tamu` → nama perangkat Anda. Jika perangkatnya saklar, ganti `light.turn_on` dan `light.turn_off` menjadi `switch.turn_on` dan `switch.turn_off`, dan nama perangkatnya menjadi `switch.…`.
4. Klik **Save**, lalu uji: telapak terbuka menyalakan, jempol ke atas mematikan.

## 9. Banyak ruangan

Tambahkan satu kamera per ruangan di **Configuration**, masing-masing dengan `id` berbeda, misalnya `ruang_tamu`, `kamar`, `dapur`. Lalu **gandakan Automation** dan ubah `camera_id` serta perangkatnya. Gesture di kamera kamar hanya menjalankan Automation yang memakai `camera_id: kamar`.

## 10. Pengaturan lain

| Pengaturan | Nilai awal | Fungsi |
|---|---|---|
| `fps_per_camera` | 5 | Berapa kali per detik video diperiksa, 1 sampai 10. Makin besar, makin berat untuk komputer. |
| `confidence` | 0.5 | Seberapa yakin gesture harus dikenali, 0.1 sampai 1. |
| `confirm_frames` | 1 | Berapa frame berturut-turut yang harus cocok, 1 sampai 5. |
| `cooldown_seconds` | 2 | Jeda minimal sebelum gesture yang sama dikirim lagi, 1 sampai 30 detik. |

Satu gesture yang ditahan hanya mengirim satu pesan. Lepaskan tangan sebentar sebelum mengulang.

## 11. Jika ada masalah

| Gejala | Penyebab umum | Yang dilakukan |
|---|---|---|
| Install gagal, `could not read Username` | Repo GitHub masih Private | Jadikan repo Public |
| Tidak ada `FIRST_FRAME` | Alamat RTSP, username, atau password salah. Kamera tidak terjangkau. | Cek alamat dan login. Tes dulu dengan aplikasi pemutar video seperti VLC. |
| `RTSP_RECONNECT` berulang | Kamera membatasi jumlah koneksi, atau jaringan tidak stabil | Hentikan aplikasi lain yang memakai kamera yang sama. Cek kabel dan Wi-Fi. |
| Banyak baris `[hevc] Could not find ref…` | Kamera mengirim video H.265 yang rusak sebagian | Aplikasi tidak bisa memperbaikinya. Coba stream kedua (substream) kamera, atau ubah pengaturan video kamera jika bisa. |
| `GESTURE None` terus | Tangan terlalu kecil atau jauh, cahaya kurang | Dekatkan tangan, tunjukkan telapak menghadap kamera |
| `FACE BLOCKED` terus | Wajah belum terdaftar, terlalu kecil, atau ada banyak wajah | Daftarkan ulang wajah dari jarak yang biasa dipakai. Pastikan hanya satu wajah terlihat. |
| Tidak ada pesan di Developer Tools | `mode` masih `monitor` | Ubah ke `event`, lalu Save dan Restart |
| Pesan muncul tapi perangkat diam | `camera_id` atau nama perangkat di Automation salah | Samakan dengan Configuration dan daftar Entities |
| Respons terlambat | Penyebab bisa dari kamera, pemrosesan wajah, atau jaringan. Belum diukur. | Log `EVENT` mungkin tidak menampilkan waktu pada versi ini. Coba matikan `require_face` untuk melihat apakah jeda berkurang. |

Jika bertanya di GitHub, sertakan baris Log yang bermasalah. **Hapus password, token, dan alamat kamera pribadi** sebelum menempelkannya.

## 12. Keterbatasan yang diketahui

- Jika `require_face` aktif dan ada beberapa wajah di depan kamera, event diblokir.
- Ada jeda dari gesture sampai perangkat bereaksi. Penyebabnya belum diukur.
- Tidak ada jaminan akurasi pada jarak 3 sampai 4 meter. Hasilnya tergantung ukuran wajah di video.
- Hanya diuji pada Home Assistant OS Intel/AMD 64-bit.

## 13. Dukung proyek ini

Jika proyek ini membantu, Anda bisa mendukungnya di

<a href="https://saweria.co/bayuaziz"><img src="saweria-rp.svg" alt="Traktir lewat Saweria"></a>
