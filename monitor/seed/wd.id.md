Website down paling sering disebabkan oleh masalah di server atau hosting, domain dan DNS, sertifikat SSL yang kedaluwarsa, pembaruan kode atau plugin yang galat, lonjakan trafik, serangan siber, dan gangguan di layanan pihak ketiga. Cara mengatasinya dimulai dengan memastikan di lapisan mana masalahnya, lalu memperbaiki dari lapisan paling dasar: domain, DNS, server, aplikasi, dan terakhir layanan pendukung.

{{figure src="@media:wd-cover" alt="Ilustrasi rak server dengan tanda silang merah dan garis detak jantung yang berubah menjadi garis datar merah" caption="Website down jarang punya satu penyebab tunggal. Yang penting adalah cepat tahu, lalu cepat menemukan lapisan yang bermasalah." credit="Ilustrasi: diPantau"}}

## Apa arti website down?

Website disebut down ketika pengunjung tidak bisa membukanya atau server mengirim halaman galat, bukan isi website. Gejalanya beragam: halaman tidak pernah selesai dimuat, pesan “This site can’t be reached”, galat 500 atau 503, peringatan sertifikat, sampai halaman yang terbuka tetapi isinya kosong atau berubah.

Gangguan bisa menimpa siapa saja, termasuk perusahaan teknologi terbesar. Pada Senin sore, 21 Desember 2026, layanan Google seperti Search, Gmail, Drive, dan Gemini sulit diakses pengguna di Indonesia. Menurut Bisnis.com, gangguan mulai sekitar pukul 15.30 WIB, Downdetector mencatat 1.098 laporan untuk Google Search pada sekitar pukul 16.26 WIB, dan layanan dilaporkan normal kembali sekitar pukul 18.00 WIB. Kementerian Komunikasi dan Digital menyatakan masih mempelajari di mana kendalanya, dan hingga artikel ini ditulis penyebabnya belum dipastikan.

{{figure src="@media:wd-lapisan" alt="Enam ikon berurutan: globe untuk domain, papan penunjuk untuk DNS, server, kode aplikasi berwarna merah, gembok untuk SSL, dan grafik lonjakan trafik" caption="Lapisan yang dilewati setiap kunjungan: domain, DNS, server, aplikasi, SSL, dan kapasitas trafik. Website down jika salah satunya gagal." credit="Ilustrasi: diPantau"}}

## Apa saja penyebab website down?

Berikut 12 penyebab yang paling sering ditemui, dikelompokkan dari lapisan paling dasar.

| No | Penyebab | Gejala yang biasa terlihat | Langkah pertama |
| --- | --- | --- | --- |
| 1 | Domain kedaluwarsa | Halaman parkir dari registrar atau DNS tidak ditemukan | Cek masa aktif dan perpanjang di registrar |
| 2 | DNS bermasalah | DNS_PROBE_FINISHED_NXDOMAIN, website mengarah ke server lama | Cek catatan A/CNAME dan nameserver |
| 3 | Sertifikat SSL kedaluwarsa | “Koneksi Anda tidak pribadi”, NET::ERR_CERT_DATE_INVALID | Perpanjang sertifikat, cek perpanjangan otomatis |
| 4 | Sumber daya server habis | Lambat lalu 503 atau 508, disk penuh | Cek CPU, RAM, disk, dan batas paket hosting |
| 5 | Gangguan di penyedia hosting atau cloud | Banyak website di penyedia yang sama ikut down | Cek halaman status dan kanal resmi penyedia |
| 6 | Pembaruan kode, plugin, atau tema | Galat 500 atau layar putih tepat setelah pembaruan | Kembalikan ke versi sebelumnya |
| 7 | Database bermasalah | “Error establishing a database connection” | Cek layanan database dan batas koneksi |
| 8 | Lonjakan trafik | Lambat saat promo, kampanye, atau konten viral | Aktifkan cache, tambah kapasitas sementara |
| 9 | Serangan DDoS | Lonjakan trafik ke satu alamat, 503, *timeout* | Aktifkan perlindungan CDN, hubungi hosting |
| 10 | Peretasan, malware, ransomware, deface | Isi halaman berubah, pengalihan ke situs judi, file terkunci | Isolasi server, pulihkan dari backup bersih |
| 11 | Gangguan layanan pihak ketiga | Website terbuka tetapi login, pembayaran, atau peta gagal | Cek status penyedia, siapkan cadangan |
| 12 | Gangguan jaringan atau pemblokiran di satu wilayah | Bisa dibuka dari luar negeri atau lewat jaringan lain | Uji dari beberapa jaringan dan lokasi |

## Penyebab di lapisan domain, DNS, dan SSL

### 1. Domain kedaluwarsa

Domain yang lupa diperpanjang berhenti mengarah ke server Anda. Ini penyebab yang sepenuhnya bisa dicegah, tetapi tetap sering terjadi karena email pengingat masuk ke alamat orang yang sudah tidak bekerja di perusahaan, atau kartu pembayaran yang terdaftar sudah tidak aktif.

### 2. DNS bermasalah

DNS menerjemahkan nama domain menjadi alamat IP server. Satu catatan yang salah atau kosong bisa membuat website tidak bisa ditemukan sama sekali. Skala dampaknya bisa sangat besar: pada 19–20 Oktober 2025, gangguan besar AWS di wilayah us-east-1 dipicu *race condition* pada sistem pengelolaan DNS DynamoDB yang menghasilkan catatan DNS kosong untuk alamat layanannya. Sebagian pelanggan terdampak hingga 15 jam.

### 3. Sertifikat SSL kedaluwarsa

Server hidup, tetapi browser menolak membuka halaman karena sertifikatnya sudah lewat tanggal. Risiko ini naik karena masa berlaku sertifikat terus dipangkas, dan sertifikat Let’s Encrypt akan berlaku 64 hari mulai 10 Februari 2027. Penjelasan lengkapnya ada di artikel [SSL adalah](/insight/ssl-adalah).

## Penyebab di lapisan server dan hosting

### 4. Sumber daya server habis

Paket hosting punya batas CPU, RAM, jumlah proses, dan ruang disk. Begitu salah satunya habis, server mulai menolak permintaan. Disk penuh karena file log atau backup yang menumpuk adalah penyebab klasik yang sering baru ketahuan saat website sudah mati.

### 5. Gangguan di penyedia hosting atau cloud

Kadang masalahnya bukan di server Anda, melainkan di penyedia. Pada 14 Desember 2026, Biznet Gio Cloud mendeteksi aktivitas mencurigakan pada infrastruktur Object Storage, yang kemudian diindikasikan sebagai serangan ransomware. Layanan NEO Lite baru pulih sebagian pada 16 Desember, lebih dari dua hari kemudian. Ulasan lengkapnya ada di artikel [ransomware adalah](/insight/ransomware-adalah).

Contoh lain dari skala global: gangguan Microsoft pada 12 November 2026 membuat Outlook tidak bisa dipakai hampir 24 jam, seperti diulas di [pelajaran dari gangguan Microsoft 2026](/insight/gangguan-microsoft-2026-dampak-bisnis).

## Penyebab di lapisan aplikasi

### 6. Pembaruan kode, plugin, atau tema

Pembaruan plugin WordPress, tema baru, atau rilis kode yang belum diuji adalah penyebab yang sangat umum. Polanya mudah dikenali: website mati tepat setelah ada perubahan. Karena itu, catat setiap perubahan dan siapkan cara cepat untuk kembali ke versi sebelumnya.

### 7. Database bermasalah

Website dinamis bergantung pada database. Jika layanan database mati, kehabisan koneksi, atau tabelnya rusak, halaman tidak bisa dibuat. Di WordPress, gejalanya pesan “Error establishing a database connection”.

### 8. Lonjakan trafik

Promo besar, iklan yang baru tayang, atau konten yang viral bisa membawa pengunjung jauh melebihi kapasitas server. Ini masalah yang “baik”, tetapi tetap merugikan karena terjadi tepat saat calon pelanggan paling banyak datang.

## Penyebab dari serangan siber

### 9. Serangan DDoS

Serangan DDoS membanjiri server dengan lalu lintas palsu dari banyak perangkat. Menurut Cloudflare, Indonesia menjadi lokasi ketiga yang paling banyak diserang pada kuartal III 2026, dan 96% serangan selesai dalam kurang dari 10 menit. Tanda dan cara mitigasinya dibahas di artikel [serangan DDoS](/insight/serangan-ddos).

### 10. Peretasan, malware, ransomware, dan deface

Peretas bisa mengganti isi halaman (deface), menyisipkan pengalihan ke situs judi online, atau mengunci file dengan ransomware. Jenis gangguan ini berbahaya karena tidak selalu membuat website mati total: server tetap menjawab normal, padahal isi halamannya sudah bukan milik Anda.

## Penyebab dari luar website Anda

### 11. Gangguan layanan pihak ketiga

Website modern bergantung pada banyak layanan lain: CDN, gerbang pembayaran, layanan login, peta, dan sebagainya. Pada 18 November 2025, jaringan Cloudflare gagal mengirim lalu lintas mulai pukul 11.20 UTC. Penyebabnya bukan serangan, melainkan perubahan izin database yang membuat sebuah file konfigurasi Bot Management membengkak dua kali lipat. Lalu lintas inti baru mengalir normal sekitar pukul 14.30 UTC, dan semua sistem pulih pukul 17.06 UTC. Ribuan website yang servernya sehat ikut tidak bisa diakses.

### 12. Gangguan jaringan atau pemblokiran di satu wilayah

Ada gangguan yang hanya terasa di satu negara atau satu jaringan. Saat layanan Google sulit diakses pada 21 Desember 2026, Uzone.id melaporkan gangguan hanya terjadi pada pengguna di Indonesia, dan sebagian pengguna bisa mengakses kembali lewat VPN ke negara lain. Karena itu, penting mengetahui dari mana website dicek: dari dalam Indonesia, tempat sebagian besar pelanggan Anda berada.

## Bagaimana cara mengatasi website down?

Ikuti urutan ini supaya tidak menebak-nebak:

1. **Pastikan website memang down untuk semua orang.** Buka dari jaringan lain dan pakai layanan pengecek. Langkah detailnya ada di panduan [cara cek website down](/insight/cara-cek-website-down).
2. **Catat gejalanya.** Kode galat, pesan browser, dan jam mulai sangat membantu tim teknis atau penyedia hosting.
3. **Tanya: apa yang berubah terakhir kali?** Pembaruan plugin, rilis kode, perubahan DNS, atau pindah server. Jika ada, kembalikan dulu.
4. **Cek lapisan dasar.** Masa aktif domain, catatan DNS, lalu sertifikat SSL.
5. **Cek server.** Status layanan web dan database, penggunaan CPU, RAM, dan disk, serta log galat.
6. **Cek penyedia.** Halaman status hosting, CDN, dan layanan pihak ketiga yang Anda pakai.
7. **Kabari pelanggan** lewat media sosial atau WhatsApp bisnis jika gangguan berlangsung lebih dari beberapa menit.
8. **Setelah pulih, tulis catatan insiden.** Apa penyebabnya, berapa lama, dan apa yang diubah agar tidak terulang.

:::note
Iklan tetap berjalan saat website mati, jadi anggaran terbuang ke halaman galat. [Pakar Iklan](https://pakariklan.com/wawasan/), perusahaan saudara diPantau, membahas cara mengelola kampanye dan landing page agar tidak boros.
:::

## Bagaimana mencegah website down?

Tidak ada website dengan uptime 100%, tetapi sebagian besar penyebab di atas bisa dicegah atau dipersingkat:

- **Perpanjang domain dan SSL secara otomatis**, dan pastikan email pengingatnya masuk ke alamat tim, bukan pribadi.
- **Uji pembaruan di staging** sebelum dipasang di website utama, dan siapkan cara kembali ke versi sebelumnya.
- **Pantau sumber daya server** dan bersihkan log serta backup lama secara berkala.
- **Pakai CDN dan cache** untuk menahan lonjakan trafik dan serangan DDoS.
- **Simpan backup terpisah** yang sudah diuji pemulihannya.
- **Pantau dari luar, setiap menit.** Semua langkah di atas mengurangi peluang gangguan, tetapi hanya pemantauan yang memberi tahu Anda saat gangguan tetap terjadi.

diPantau membuka website Anda dari Jakarta setiap menit di paket Basic dan Business, atau setiap lima menit di paket Free. Galat HTTP, *timeout*, dan sertifikat yang tidak valid langsung dicatat sebagai gangguan dan dikirim ke email, Telegram, atau WhatsApp. Sertifikat yang hampir kedaluwarsa diingatkan 14 hari sebelumnya. Di paket Business, pengecekan kata kunci menangkap halaman yang berubah atau di-deface meski server menjawab normal. Riwayat setiap gangguan tersimpan, lengkap dengan durasinya, sehingga Anda bisa melihat pola penyebab dari waktu ke waktu. Bandingkan paketnya di [halaman harga](/#pricing).

## Pertanyaan umum

### Apa penyebab website tiba-tiba tidak bisa diakses?

Yang paling umum adalah masalah server atau hosting, domain atau SSL yang kedaluwarsa, dan pembaruan kode atau plugin yang galat. Jika website mati tepat setelah ada perubahan, perubahan itu tersangka utamanya.

### Bagaimana tahu penyebabnya di website atau di jaringan saya?

Buka website dari jaringan lain, misalnya data seluler, atau pakai layanan pengecek website. Jika dari tempat lain website terbuka normal, masalahnya ada di jaringan atau perangkat Anda.

### Apa arti galat 503 Service Unavailable?

Server sedang tidak sanggup melayani permintaan, biasanya karena kelebihan beban, sedang maintenance, atau diserang. Berbeda dengan galat 500 yang biasanya berasal dari kode aplikasi.

### Berapa lama website down masih bisa ditoleransi?

Tergantung bisnisnya. Uptime 99,9% berarti sekitar 43 menit gangguan per bulan. Untuk toko online, gangguan beberapa menit di jam ramai pun sudah berarti pesanan yang hilang.

### Apakah hosting mahal menjamin website tidak pernah down?

Tidak. Hosting yang lebih baik mengurangi risiko di lapisan server, tetapi domain, DNS, SSL, kode, dan layanan pihak ketiga tetap bisa gagal. Karena itu pemantauan tetap dibutuhkan.

Sumber: [Bisnis.com: Komdigi soal gangguan Google 21 Desember](https://teknologi.bisnis.com/read/20261222/101/2031560/komdigi-buka-suara-soal-gangguan-layanan-google-senin-2112) · [CNN Indonesia: Google Search hingga Gmail sempat down](https://www.cnnindonesia.com/teknologi/20261222142055-185-1441849/google-search-hingga-gmail-sempat-down-ini-kata-komdigi) · [Uzone.id: gangguan Google di Indonesia](https://uzone.id/google-sempat-down-search-hingga-gmail-tidak-bisa-diakses-di-ri) · [Cloudflare: outage 18 November 2025](https://blog.cloudflare.com/18-november-2025-outage/) · [InfoQ: postmortem AWS DynamoDB](https://www.infoq.com/news/2025/11/aws-dynamodb-outage-postmortem) · [Bisnis.com: Biznet Gio Cloud kena ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [detikInet: status pemulihan Biznet Gio](https://inet.detik.com/security/d-8801640/neo-lite-biznet-gio-mulai-pulih-usai-ransomware-ini-status-layanan-lain) · [Cloudflare: Laporan Ancaman DDoS Kuartal 3 2026](https://blog.cloudflare.com/id-id/ddos-threat-report-2026-q3)
