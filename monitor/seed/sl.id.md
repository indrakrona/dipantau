SSL adalah teknologi enkripsi yang mengamankan koneksi antara browser dan website, kini secara teknis bernama TLS. Sertifikat SSL adalah file digital yang diterbitkan lembaga tepercaya (*Certificate Authority*) untuk membuktikan bahwa website memang milik domain tersebut, sehingga alamatnya bisa diawali https:// dan data pengunjung tidak bisa dibaca pihak lain di tengah jalan.

{{figure src="@media:ssl-cover" alt="Ilustrasi sertifikat dengan ikon gembok dan segel centang hijau, serta garis detak jantung" caption="Sertifikat SSL membuktikan identitas website dan mengaktifkan koneksi HTTPS yang terenkripsi." credit="Ilustrasi: diPantau"}}

## Apa itu SSL dan TLS?

SSL (*Secure Sockets Layer*) adalah protokol keamanan lama yang sudah digantikan oleh TLS (*Transport Layer Security*). Meski begitu, istilah “SSL” tetap dipakai sehari-hari, termasuk oleh penyedia hosting dan penjual sertifikat. Jadi ketika orang menyebut “sertifikat SSL”, yang dimaksud adalah sertifikat yang dipakai untuk koneksi TLS.

Saat Anda membuka website dengan HTTPS, browser dan server melakukan “jabat tangan” singkat. Server menunjukkan sertifikatnya, browser mengecek apakah sertifikat itu sah, diterbitkan lembaga tepercaya, cocok dengan nama domain, dan belum kedaluwarsa. Kalau semuanya beres, keduanya sepakat memakai kunci enkripsi, dan ikon gembok muncul di bilah alamat.

HTTPS kini menjadi standar. Menurut Let’s Encrypt, porsi lalu lintas web yang terenkripsi HTTPS naik dari di bawah 30% menjadi sekitar 80% secara global dalam sepuluh tahun terakhir.

## Apa fungsi sertifikat SSL?

Sertifikat SSL punya tiga fungsi utama:

1. **Enkripsi.** Data yang dikirim pengunjung, seperti kata sandi, nomor telepon, atau data pembayaran, diacak sehingga tidak bisa dibaca orang yang menyadap jaringan, misalnya di Wi-Fi publik.
2. **Autentikasi.** Sertifikat membuktikan bahwa server yang menjawab memang server untuk domain yang Anda ketik, bukan server lain yang menyamar.
3. **Integritas.** Data tidak bisa diubah diam-diam di tengah jalan, misalnya disisipi iklan atau skrip oleh pihak ketiga.

Selain itu, browser modern memberi peringatan pada halaman tanpa HTTPS, terutama yang memiliki formulir. Bagi website bisnis, peringatan seperti itu cukup untuk membuat calon pelanggan mundur.

Satu hal yang sering disalahpahami: gembok hanya berarti koneksinya terenkripsi, bukan berarti websitenya jujur. Situs phishing pun bisa memasang sertifikat gratis. Cara membedakannya ada di panduan [phishing adalah](/insight/phishing-adalah).

## Apa saja jenis sertifikat SSL?

Berdasarkan tingkat pemeriksaan identitas pemiliknya, ada tiga jenis:

| Jenis | Yang diperiksa penerbit | Cocok untuk | Contoh penerbit |
| --- | --- | --- | --- |
| DV (*Domain Validation*) | Hanya kepemilikan domain | Blog, website company profile, sebagian besar UMKM | Let’s Encrypt (gratis), penyedia berbayar |
| OV (*Organization Validation*) | Domain dan keberadaan organisasi | Website perusahaan, portal pelanggan | Certificate Authority berbayar |
| EV (*Extended Validation*) | Domain, organisasi, dan dokumen legal secara lebih ketat | Lembaga keuangan, perusahaan besar | Certificate Authority berbayar |

Berdasarkan cakupan domainnya, sertifikat juga dibedakan menjadi *single domain* (satu nama domain), *wildcard* (semua subdomain satu tingkat, misalnya *.namadomain.co.id), dan *multi-domain* atau SAN (beberapa domain berbeda dalam satu sertifikat).

Dari sisi enkripsi, sertifikat DV gratis dan sertifikat EV mahal sama kuatnya. Perbedaannya ada pada seberapa dalam identitas pemilik diperiksa.

## Berapa lama masa berlaku sertifikat SSL?

Masa berlaku sertifikat terus diperpendek. Pada April 2025, CA/Browser Forum, forum tempat penerbit sertifikat dan pembuat browser menyepakati aturan, mengesahkan Ballot SC-081 yang memangkas masa berlaku maksimal secara bertahap:

| Berlaku untuk sertifikat yang terbit | Masa berlaku maksimal |
| --- | --- |
| Sebelum 15 Maret 2026 | 398 hari |
| 15 Maret 2026 – 14 Maret 2027 | 200 hari |
| 15 Maret 2027 – 14 Maret 2029 | 100 hari |
| Mulai 15 Maret 2029 | 47 hari |

{{figure src="@media:ssl-masa-berlaku" alt="Grafik batang masa berlaku maksimal sertifikat SSL: 398 hari, 200 hari pada 2026, 100 hari pada 2027, dan 47 hari pada 2029" caption="Masa berlaku maksimal sertifikat SSL publik dalam hari, sesuai Ballot SC-081 CA/Browser Forum." credit="Ilustrasi: diPantau"}}

Let’s Encrypt, penerbit sertifikat gratis yang pada akhir 2025 sering menerbitkan sepuluh juta sertifikat per hari, bergerak lebih cepat. Sertifikatnya saat ini berlaku 90 hari. Mulai 10 Februari 2027, setiap sertifikat yang terbit atau diperpanjang berlaku 64 hari, dan pada 2028 masa berlaku bawaannya turun lagi menjadi 45 hari.

Artinya sederhana: perpanjangan manual setahun sekali tidak lagi realistis. Sertifikat harus diperpanjang otomatis, dan perpanjangan otomatis itu harus dipantau, karena justru di situ masalah sering muncul tanpa ketahuan.

## Apa yang terjadi jika sertifikat SSL kedaluwarsa?

Pengunjung akan melihat halaman peringatan penuh dari browser, misalnya “Koneksi Anda tidak pribadi” dengan kode NET::ERR_CERT_DATE_INVALID. Sebagian besar orang langsung menutup halaman. Aplikasi seluler dan integrasi API yang memanggil website Anda juga bisa berhenti bekerja karena menolak koneksi.

Perusahaan besar pun pernah mengalaminya. Pada 3 Februari 2020, Microsoft Teams tidak bisa diakses karena sebuah sertifikat autentikasi kedaluwarsa. Microsoft mulai memasang sertifikat baru dalam waktu sekitar satu jam, tetapi penerapannya baru tuntas sekitar lima jam kemudian.

Yang membuat kasus seperti ini menyebalkan: servernya sebenarnya hidup. Dari sisi teknis tidak ada yang rusak, hanya sebuah tanggal yang terlewat.

## Bagaimana cara cek sertifikat SSL kedaluwarsa?

Ada empat cara, dari yang paling cepat sampai yang paling andal:

1. **Lewat browser.** Klik ikon di sebelah kiri alamat website, pilih informasi koneksi atau sertifikat, lalu lihat tanggal “berlaku hingga”.
2. **Lewat terminal.** Jalankan perintah berikut dan lihat baris `notAfter`:

    `echo | openssl s_client -connect namadomain.co.id:443 -servername namadomain.co.id 2>/dev/null | openssl x509 -noout -dates`

3. **Lewat layanan pengecek SSL daring.** Banyak layanan gratis menampilkan tanggal kedaluwarsa, penerbit, dan rantai sertifikat sekaligus.
4. **Lewat pemantauan otomatis.** Cara di atas hanya berguna kalau Anda ingat melakukannya. Pemantauan otomatis mengecek setiap hari dan mengingatkan sebelum terlambat.

Jika website down dan Anda belum yakin penyebabnya SSL, ikuti dulu panduan [cara cek website down](/insight/cara-cek-website-down).

## Bagaimana mencegah sertifikat SSL kedaluwarsa?

Gunakan daftar periksa ini:

1. **Aktifkan perpanjangan otomatis** di panel hosting atau dengan klien ACME seperti Certbot.
2. **Pastikan klien ACME mendukung ARI** (*ACME Renewal Information*). Menurut Let’s Encrypt, klien yang mendukung ARI akan diberi tahu kapan harus memperpanjang. Jika jadwal perpanjangan diatur manual, perpanjang saat sekitar dua pertiga masa berlaku sudah lewat.
3. **Catat semua domain dan subdomain** yang memakai sertifikat, termasuk subdomain lama seperti mail, staging, atau api.
4. **Jangan lupa domainnya sendiri.** Sertifikat tidak bisa diperpanjang jika domain sudah kedaluwarsa atau DNS-nya berubah.
5. **Pasang pengingat yang tidak bergantung pada satu orang.** Email pengingat dari penerbit sering masuk ke kotak masuk orang yang sudah pindah kerja.
6. **Pantau dari luar.** Perpanjangan otomatis bisa gagal diam-diam, misalnya setelah pindah server atau perubahan konfigurasi firewall.

## Bagaimana diPantau memantau sertifikat SSL?

diPantau mengecek tanggal kedaluwarsa sertifikat setiap website yang Anda pantau secara berkala, setiap enam jam. Jika sisa masa berlakunya 14 hari atau kurang, tim Anda mendapat peringatan lewat saluran notifikasi yang sama dengan peringatan down: email dan Telegram di semua paket, ditambah WhatsApp di paket berbayar. Peringatan ini tersedia di semua paket, termasuk Free.

Jika sertifikat sudah terlanjur kedaluwarsa atau tidak valid, pengecekan website ikut gagal dan dicatat sebagai gangguan, lengkap dengan pesan galat sertifikatnya. Dengan masa berlaku yang makin pendek, pengingat seperti ini berubah dari pelengkap menjadi kebutuhan. Mulai gratis dari [halaman pendaftaran](/signup).

## Pertanyaan umum

### Apa beda SSL dan TLS?

TLS adalah penerus SSL. Protokol SSL versi lama sudah tidak aman dan tidak dipakai lagi, tetapi namanya bertahan sebagai sebutan umum. Sertifikat yang dijual sebagai “sertifikat SSL” sebenarnya dipakai untuk koneksi TLS.

### Apakah SSL gratis sama amannya dengan SSL berbayar?

Dari sisi enkripsi, ya. Sertifikat gratis seperti Let’s Encrypt memakai standar enkripsi yang sama. Sertifikat berbayar jenis OV dan EV menambah pemeriksaan identitas organisasi, garansi, dan dukungan.

### Apakah website tanpa transaksi juga butuh SSL?

Butuh. Browser memberi peringatan pada halaman tanpa HTTPS, formulir kontak pun mengirim data pribadi, dan HTTPS mencegah pihak ketiga menyisipkan konten ke halaman Anda.

### Kenapa website saya tetap “tidak aman” padahal sudah pasang SSL?

Penyebab yang umum: sertifikat kedaluwarsa, sertifikat tidak mencakup nama domain atau subdomain yang dibuka, rantai sertifikat tidak lengkap, atau halaman masih memuat gambar dan skrip lewat http:// (*mixed content*).

### Seberapa sering sertifikat Let’s Encrypt harus diperpanjang?

Saat ini sertifikat Let’s Encrypt berlaku 90 hari. Mulai 10 Februari 2027 berlaku 64 hari, dan pada 2028 turun menjadi 45 hari. Karena itu perpanjangan harus otomatis.

Sumber: [Let’s Encrypt: sertifikat 64 hari](https://letsencrypt.org/2026/10/07/64-day-certs) · [Let’s Encrypt: 10 tahun](https://letsencrypt.org/2025/12/09/10-years) · [CA/Browser Forum: Ballot SC-081v3](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/) · [DigiCert: jadwal masa berlaku sertifikat](https://www.digicert.com/faq/tls-ssl-certificate-validity) · [CIO Dive: Microsoft Teams dan sertifikat kedaluwarsa](https://www.ciodive.com/news/microsoft-Teams-outage-security-certificate/571639/)
