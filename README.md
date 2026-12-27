# RTSP Gesture Control 1.0

Home Assistant OS amd64 (Intel/AMD 64-bit). Kamera RTSP mengirim gesture lewat app, lalu Home Assistant Automation memilih aksi. Frigate dan firmware kamera tidak diubah.

## Instal tanpa Samba
1. Ekstrak ZIP. Di Studio Code Server buat folder `rtsp_gesture_control_final` di `/addons`. Unggah tujuh file dari folder bernama sama di ZIP ke folder baru. `config.yaml` harus berada langsung di `/addons/rtsp_gesture_control_final/config.yaml`. Jangan timpa app lama.
2. Di Home Assistant: **Settings > Apps > Install app > menu tiga titik > Check for updates**. Di **Local apps**, pilih **RTSP Gesture Control 1.0 > Install**. Ini instalasi baru, bukan Rebuild. Build awal memerlukan internet untuk mengunduh paket dan model.
3. Pada **Configuration**, tambahkan satu konfigurasi kamera lama yang sudah berfungsi. Biarkan `monitor`. Klik **Save > Start**. Di Log, tunggu `FIRST_FRAME` dan coba `GESTURE Open_Palm`.

## Semua pengaturan

| Kolom | Arti / default |
|---|---|
| `mode` | `monitor`: log saja (default). `event`: kirim event Home Assistant. |
| `cameras[].id` | ID unik untuk filter Automation, 1-40 huruf kecil, angka dan garis bawah. |
| `cameras[].enabled` | `true` aktif; `false` matikan feed. |
| `cameras[].room` | Nama ruangan. Jika kosong, memakai ID kamera. |
| `cameras[].rtsp_url` | URL RTSP asli tanpa username/password. |
| `cameras[].username`, `password` | Isi keduanya untuk kamera yang butuh login. Karakter `@` diketik apa adanya. |
| `cameras[].require_face` | `false` jika kosong. `true` memblokir event tanpa wajah cocok. |
| `fps_per_camera` | 5 (1-10). Batas inferensi, bukan FPS yang dinegosiasikan dengan CCTV. |
| `confidence` | 0.5 (0.1-1). Ambang gesture, bukan wajah. |
| `confirm_frames` | 1 (1-5). Jumlah frame yang cocok berturut-turut. |
| `cooldown_seconds` | 2 (1-30). Berlaku per kamera dan gesture. |

Tidak ada kolom Actions. Atur semua perangkat melalui Automation. App menyambung ulang jika feed gagal dibaca, tetapi tidak memperbaiki bitstream kamera yang rusak.

Contoh Configuration:
```yaml
mode: monitor
cameras:
  - id: ruang_tamu
    room: Ruang Tamu
    enabled: true
    rtsp_url: rtsp://192.0.2.10:554/stream
    username: ganti_username
    password: ganti_password
    require_face: false
  - id: kamar
    room: Kamar
    enabled: false
    rtsp_url: rtsp://192.0.2.11:554/stream
    require_face: false
fps_per_camera: 5
confidence: 0.5
confirm_frames: 1
cooldown_seconds: 2
```

## Daftarkan wajah sekali
1. Saat app berjalan dan kamera berstatus `FIRST_FRAME`, buka **Open Web UI**. Pilih kamera, klik **Daftarkan wajah**, lalu berdiri dekat kamera. Pastikan hanya wajah sendiri yang terlihat. Tunggu status berhasil. Sistem mengambil lima sampel otomatis.
2. Buka **Configuration**, aktifkan `require_face` pada kamera pilihan. **Save > Restart**. Tanpa wajah cocok di frame gesture yang sama, app memblokir event. Profil berlaku untuk semua kamera. Anda bisa menghapus profil lewat Web UI. Foto tidak disimpan, hanya representasi wajah lokal. Daftarkan wajah dengan persetujuan dan jaga privasi backup Home Assistant.

Pencocokan bukan pemeriksaan liveness dan tidak membuktikan bahwa tangan milik wajah yang terdeteksi. Jangan gunakan untuk kunci, alarm, atau akses. Jika beberapa wajah terdeteksi, pencocokan diblokir.

## Automation per ruangan
Sebelum menyalakan `event`, hentikan app lama jika masih mengontrol perangkat. Di **Developer Tools > Events**, dengarkan `rtsp_gesture_detected`. Ubah mode jadi `event`, simpan dan restart app; tunjukkan telapak tangan. Event membawa `camera_id`, `room`, `gesture`.

Buat Automation baru, pilih menu **Edit in YAML**, lalu tempel contoh berikut. Ganti kedua `camera_id` dengan ID yang ada di Configuration (mis. `cctv_001`), dan ganti kedua `entity_id` dengan nama lampu asli. Untuk ruangan kedua, duplikasi Automation lalu ubah ID kamera dan lampu. App tidak mengirim perintah ke perangkat langsung.

```yaml
alias: Gesture ruang tamu - lampu ON dan OFF
triggers:
  - trigger: event
    event_type: rtsp_gesture_detected
    event_data:
      camera_id: ruang_tamu
      gesture: Open_Palm
    id: on_palm
  - trigger: event
    event_type: rtsp_gesture_detected
    event_data:
      camera_id: ruang_tamu
      gesture: Thumb_Up
    id: off_thumb
conditions: []
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: on_palm
        sequence:
          - action: light.turn_on
            target:
              entity_id: light.lampu_ruang_tamu
      - conditions:
          - condition: trigger
            id: off_thumb
        sequence:
          - action: light.turn_off
            target:
              entity_id: light.lampu_ruang_tamu
mode: queued
```

Gesture yang dikenali model: `Open_Palm`, `Thumb_Up`, `Closed_Fist`, `Thumb_Down`, `Victory`, `Pointing_Up`, `ILoveYou`.

## GitHub dan masalah instalasi
Unggah isi ZIP ke root repo, bukan ZIP-nya. Jangan unggah konfigurasi asli, token, atau profil wajah. Jika folder tersembunyi tidak terunggah, buat `.github/workflows/build.yaml` dengan isi file dari ZIP. Action **Build app** membangun Docker dan menjalankan tes logika serta uji pemuatan model. Repo belum dipublikasikan. Jika repo privat tidak dapat diakses Supervisor, instal dengan metode lokal di atas.

Jika **Install** gagal, buka **Settings > System > Logs > Supervisor** dan catat baris `ERROR` pertama dari percobaan terbaru serta beberapa baris sesudahnya. Jangan sertakan kredensial atau URL privat.

## Referensi
- https://contributors.home-assistant.io/apps/guides/communication/
- https://contributors.home-assistant.io/apps/guides/ingress/
- https://github.com/opencv/opencv_zoo
