Cara paling cepat untuk cek website down atau tidak adalah membukanya dari jaringan lain (misalnya data seluler), lalu memakai layanan pengecek seperti downforeveryoneorjustme.com. Kalau dari mana pun website tetap tidak terbuka, berarti website memang down untuk semua orang, bukan hanya untuk Anda. Langkah berikutnya adalah mencari tahu di lapisan mana masalahnya: domain, DNS, server, atau sertifikat SSL.

{{figure src="@media:cek-website-alur" alt="Alur pengecekan website: alamat website, DNS, respons server, lalu notifikasi" caption="Urutan pengecekan: alamat website, DNS, respons server, lalu notifikasi ke tim." credit="Ilustrasi: diPantau"}}

## Website down itu apa?

Website disebut down ketika pengunjung tidak bisa membukanya atau server mengirim halaman galat, bukan isi website. Dari sisi pengunjung, gejalanya bisa berupa halaman kosong, pesan “This site can’t be reached”, galat 500 atau 503, atau peringatan “Koneksi Anda tidak pribadi” karena sertifikat SSL kedaluwarsa.

Penting untuk membedakan dua hal: website down untuk semua orang, atau hanya tidak bisa dibuka dari perangkat Anda. Yang kedua biasanya disebabkan oleh koneksi internet, cache DNS di perangkat, atau pemblokiran jaringan kantor.

## Cara cek website down dalam 5 langkah

### 1. Buka dari jaringan dan perangkat lain

Matikan Wi-Fi dan buka website lewat data seluler, atau minta rekan di kota lain membukanya. Jika dari jaringan lain website terbuka normal, masalahnya ada di jaringan Anda, bukan di website.

### 2. Pakai layanan cek website down

Layanan seperti downforeveryoneorjustme.com atau isitdownrightnow.com mengecek website dari server mereka sendiri. Hasilnya menjawab satu pertanyaan sederhana: apakah website ini down untuk semua orang?

### 3. Cek DNS dan domain

Jika browser menampilkan “DNS_PROBE_FINISHED_NXDOMAIN” atau “server IP address could not be found”, alamat domain tidak lagi mengarah ke server. Penyebab umumnya domain lupa diperpanjang atau catatan DNS berubah. Dari komputer, Anda bisa menjalankan `nslookup namadomain.co.id`. Jika tidak ada alamat IP yang muncul, masalahnya di DNS atau domain.

### 4. Lihat kode status HTTP

Kode status adalah jawaban server atas permintaan browser. Dari terminal, jalankan `curl -I https://namadomain.co.id` untuk melihat baris pertamanya.

| Kode | Artinya | Yang biasanya perlu dicek |
| --- | --- | --- |
| 200 | Normal, halaman terkirim | Tidak ada masalah di server |
| 301 / 302 | Dialihkan ke alamat lain | Pastikan tujuan pengalihan benar |
| 403 | Akses ditolak | Firewall, izin file, pemblokiran IP |
| 404 | Halaman tidak ditemukan | Tautan rusak atau halaman terhapus |
| 500 | Galat di aplikasi server | Kode, plugin, atau database |
| 502 / 504 | Server perantara tidak mendapat jawaban | Server aplikasi mati atau terlalu lambat |
| 503 | Layanan tidak tersedia sementara | Server kelebihan beban atau sedang maintenance |

### 5. Periksa sertifikat SSL

Jika browser memperingatkan koneksi tidak aman, klik ikon di samping alamat website dan lihat tanggal berlaku sertifikat. Sertifikat Let’s Encrypt, misalnya, saat ini berlaku 90 hari, dan mulai 10 Februari 2027 masa berlakunya turun menjadi 64 hari. Makin pendek masa berlaku, makin sering perpanjangan harus berjalan dengan benar. Kalau perpanjangan otomatis gagal, pengunjung akan melihat peringatan merah meski server sebenarnya berjalan.

## Penyebab website down yang paling sering

- **Hosting atau server bermasalah:** server penuh, kehabisan memori, atau penyedia hosting sedang gangguan.
- **Domain atau SSL kedaluwarsa:** tagihan perpanjangan terlewat, atau perpanjangan otomatis gagal.
- **Perubahan kode atau plugin:** pembaruan plugin WordPress atau rilis kode baru yang membuat aplikasi galat.
- **Lonjakan trafik:** kampanye iklan atau promo yang membawa pengunjung lebih banyak dari kapasitas server.
- **Serangan:** DDoS yang membanjiri server, atau peretasan yang mengganti isi halaman (deface).

## Kenapa cek manual saja tidak cukup

Cara di atas berguna saat Anda sudah curiga ada masalah. Masalahnya, website sering down saat tidak ada yang melihat: tengah malam, akhir pekan, atau saat tim sedang rapat. Yang pertama tahu justru pelanggan, dan sebagian besar dari mereka tidak melapor. Mereka langsung pindah ke kompetitor.

Pemantauan uptime membalik urutan itu. Layanan seperti diPantau mengecek website Anda setiap menit dari Jakarta. Begitu website tidak menjawab, mengirim kode galat, atau sertifikat SSL-nya hampir habis, tim Anda langsung dikabari lewat WhatsApp, Telegram, atau email, lalu dikabari lagi saat website sudah pulih. Riwayat setiap gangguan tersimpan, jadi Anda tahu berapa lama website mati dan seberapa sering.

:::note
Website sering down dan butuh tim untuk merapikan server atau kodenya? [Krona](https://www.krona.co.id/services/), perusahaan saudara diPantau, menangani pengembangan website dan managed services.
:::

## Pertanyaan umum

### Bagaimana cara cek apakah website down untuk semua orang?

Gunakan layanan seperti downforeveryoneorjustme.com atau buka website dari jaringan lain, misalnya data seluler. Jika dari semua tempat website tetap tidak terbuka, berarti website memang down.

### Apa beda website down dan server down?

Server down berarti mesin atau layanan yang menjalankan website mati. Website down lebih luas: penyebabnya bisa server, tetapi juga domain, DNS, sertifikat SSL, atau galat di aplikasi.

### Berapa sering website sebaiknya dicek?

Untuk website bisnis, setiap satu menit adalah standar umum. Dengan interval itu, gangguan sudah terdeteksi sebelum sebagian besar pelanggan menyadarinya.

### Apakah bisa cek website down secara gratis?

Bisa. Pengecekan manual bisa memakai layanan gratis di atas. Untuk pemantauan otomatis, paket Free diPantau memantau satu website setiap lima menit dengan notifikasi Telegram dan email.

Sumber: [MDN Web Docs: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) · [Let’s Encrypt: 64-Day Certificate Lifetimes Coming Feb 2027](https://letsencrypt.org/2026/10/07/64-day-certs.html)
