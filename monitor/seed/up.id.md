Uptime adalah persentase waktu sebuah website atau layanan bisa diakses dan berfungsi normal dalam satu periode. Uptime 99,9% berarti batas waktu down sekitar 43 menit dalam sebulan (30 hari) atau 8 jam 46 menit setahun. Angka itu biasanya dijanjikan dalam SLA, perjanjian tingkat layanan antara penyedia dan pelanggan.

{{figure src="@media:up-cover" alt="Ilustrasi cincin persentase berwarna hijau hampir penuh dengan potongan kecil merah dan garis detak jantung di tengah" caption="Potongan merah kecil itulah jatah downtime. Pada 99,9%, jatahnya sekitar 43 menit per bulan." credit="Ilustrasi: diPantau"}}

## Apa itu uptime dan downtime?

**Uptime** adalah waktu ketika website bisa dibuka dan berfungsi. **Downtime** adalah kebalikannya: waktu ketika website tidak bisa diakses, menampilkan galat, atau terlalu lambat untuk dipakai. Keduanya biasanya dinyatakan dalam persentase, misalnya uptime 99,9% berarti downtime 0,1%.

Persentase itu terlihat kecil, tetapi selisih satu angka di belakang koma berarti jam-jam yang sangat berbeda. Dampak bisnis dari downtime dibahas lebih rinci di artikel [kenapa website bisnis butuh sistem peringatan](/insight/pentingnya-notifikasi-uptime-website).

## Berapa lama downtime yang diizinkan oleh 99,9%?

Tabel berikut menghitung batas downtime untuk tiap tingkat uptime. Satu bulan dihitung 30 hari (43.200 menit) dan satu tahun 365 hari (525.600 menit).

| Uptime | Per hari | Per minggu | Per bulan | Per tahun |
| --- | --- | --- | --- | --- |
| 99% | 14 menit 24 detik | 1 jam 41 menit | 7 jam 12 menit | 3 hari 15 jam 36 menit |
| 99,5% | 7 menit 12 detik | 50 menit 24 detik | 3 jam 36 menit | 1 hari 19 jam 48 menit |
| 99,9% | 1 menit 26 detik | 10 menit 5 detik | 43 menit 12 detik | 8 jam 46 menit |
| 99,95% | 43 detik | 5 menit 2 detik | 21 menit 36 detik | 4 jam 23 menit |
| 99,99% | 8,6 detik | 1 menit | 4 menit 19 detik | 52 menit 34 detik |
| 99,999% | 0,9 detik | 6 detik | 26 detik | 5 menit 15 detik |

{{figure src="@media:up-batas" alt="Grafik batang merah yang makin pendek: 432, 216, 43,2, 21,6, dan 4,32 menit untuk uptime 99, 99,5, 99,9, 99,95, dan 99,99 persen" caption="Batas downtime per bulan (30 hari) dalam menit untuk tiap tingkat uptime." credit="Ilustrasi: diPantau"}}

Istilah “tiga sembilan” untuk 99,9% dan “empat sembilan” untuk 99,99% sering dipakai di kalangan teknis. Setiap tambahan satu angka sembilan memangkas jatah downtime sepuluh kali lipat, dan biaya untuk mencapainya biasanya naik jauh lebih cepat.

## Bagaimana cara menghitung uptime?

Rumus dasarnya:

**Uptime (%) = (total waktu − waktu down) ÷ total waktu × 100**

Contoh: dalam bulan 30 hari (43.200 menit), website down total 90 menit karena dua gangguan.

1. Waktu berjalan normal: 43.200 − 90 = 43.110 menit.
2. Uptime: 43.110 ÷ 43.200 × 100 = **99,79%**.
3. Dibandingkan target 99,9% (jatah 43 menit), bulan itu melewati batas lebih dari dua kali lipat.

### Menghitung uptime dari hasil pengecekan

Alat pemantauan biasanya menghitung uptime dari jumlah pengecekan, bukan dari menit. diPantau, misalnya, menghitung persentase pengecekan yang berhasil dari semua pengecekan dalam periode itu.

Artinya, interval pengecekan ikut menentukan ketelitian angka uptime:

- **Interval 5 menit:** sekitar 8.640 pengecekan dalam 30 hari. Satu pengecekan gagal menurunkan uptime sekitar 0,012%. Gangguan yang jatuh di antara dua pengecekan tidak terhitung sama sekali.
- **Interval 1 menit:** sekitar 43.200 pengecekan dalam 30 hari. Satu pengecekan gagal hanya bernilai sekitar 0,002%, dan gangguan singkat jauh lebih mungkin tercatat.

Kalau Anda ingin membuktikan apakah penyedia memenuhi janji 99,9%, pengecekan setiap menit memberi gambaran yang jauh lebih jujur.

## Apa itu SLA, SLO, dan SLI?

Buku *Site Reliability Engineering* dari Google membedakan tiga istilah yang sering tertukar:

| Istilah | Arti | Contoh |
| --- | --- | --- |
| SLI (*service level indicator*) | Ukuran kuantitatif dari satu aspek layanan | Persentase pengecekan yang berhasil, waktu respons |
| SLO (*service level objective*) | Target untuk ukuran itu | Uptime minimal 99,9% per bulan |
| SLA (*service level agreement*) | Perjanjian dengan pelanggan yang memuat konsekuensi bila target tidak tercapai | Kompensasi berupa kredit layanan bila uptime di bawah 99,9% |

Cara mudah membedakannya, menurut buku itu: tanyakan “apa yang terjadi kalau targetnya tidak tercapai?” Kalau tidak ada konsekuensi tertulis, itu SLO, bukan SLA.

## Seperti apa contoh SLA dari penyedia besar?

Dua contoh dari halaman SLA resmi:

| | Amazon EC2 (tingkat region) | Google Workspace |
| --- | --- | --- |
| Janji uptime bulanan | 99,99% | 99,9% |
| Downtime dihitung saat | Semua instance di dua atau lebih *availability zone* dalam satu region tidak bisa dihubungi dari luar | Antarmuka web layanan menghasilkan lebih dari 5% galat bagi pengguna |
| Kompensasi tahap 1 | Kredit 10% bila uptime di bawah 99,99% sampai 99,0% | Tambahan 3 hari bila di bawah 99,9% sampai 99,0% |
| Kompensasi tahap 2 | Kredit 30% bila di bawah 99,0% sampai 95,0% | Tambahan 7 hari bila di bawah 99,0% sampai 95,0% |
| Kompensasi tahap 3 | Kredit 100% bila di bawah 95,0% | Tambahan 15 hari bila di bawah 95,0% |

Ada tiga pelajaran dari tabel ini:

1. **Definisi downtime berbeda-beda.** Website Anda bisa terasa down bagi pelanggan, tetapi belum memenuhi definisi downtime di SLA penyedia.
2. **Kompensasinya berupa kredit layanan,** bukan ganti rugi atas penjualan yang hilang. Untuk satu instance EC2 tanpa cadangan di zona lain, AWS hanya menjanjikan 99,5%.
3. **Ada pengecualian,** misalnya gangguan di luar kendali penyedia atau akibat konfigurasi pelanggan sendiri. Klaim biasanya harus diajukan dalam batas waktu tertentu, misalnya 30 hari untuk Google Workspace.

## Seperti apa uptime dalam kejadian nyata?

Pada 21 Desember 2026, layanan Google seperti Search, Gmail, dan Drive sulit diakses pengguna di Indonesia. Menurut Bisnis.com, gangguan mulai sekitar pukul 15.30 WIB dan layanan dilaporkan normal sekitar pukul 18.00 WIB, sekitar dua setengah jam.

Sebagai latihan hitung saja: 150 menit gangguan dalam bulan 30 hari berarti uptime sekitar 99,65% bagi pengguna yang terdampak, lebih dari tiga kali jatah 99,9%. Apakah kejadian itu masuk hitungan SLA tergantung definisi dan penyebabnya, yang menurut Komdigi saat itu masih ditelusuri. Namun bagi bisnis yang bergantung pada Gmail atau Google Search sore itu, angka di SLA tidak banyak membantu.

## Apakah uptime hosting 99,9% berarti website Anda pasti online?

Tidak. Janji uptime hosting biasanya hanya mencakup server dan jaringan milik penyedia. Website Anda bisa tetap down karena:

- kode atau plugin yang galat setelah pembaruan,
- database yang penuh atau macet,
- domain yang lupa diperpanjang,
- sertifikat SSL yang kedaluwarsa,
- serangan DDoS atau peretasan.

Gangguan di penyedia pun bisa panjang. Saat ransomware menyerang Biznet Gio pada 14 Desember 2026, banyak layanan cloud dan hosting terganggu, dan perusahaan menyatakan akan memberikan kompensasi dan restitusi sesuai ketentuannya. Kompensasi itu tidak mengembalikan pesanan yang hilang selama website mati.

Karena itu, ukur uptime website Anda sendiri dari luar, seperti yang dilihat pengunjung. Jangan hanya mengandalkan angka dari penyedia. Daftar penyebab lainnya ada di [12 penyebab website down](/insight/penyebab-website-down).

## Bagaimana menentukan target uptime yang realistis?

1. **Hitung biaya per jam downtime.** Pendapatan online per jam, ditambah biaya iklan yang tetap berjalan dan waktu tim untuk menangani keluhan.
2. **Lihat kapan pelanggan aktif.** Toko online yang ramai malam hari butuh perhatian berbeda dengan website perusahaan yang sepi di akhir pekan.
3. **Ingat bahwa ketergantungan saling mengalikan.** Website yang bergantung pada hosting 99,9% dan penyedia DNS 99,9% secara teori hanya bisa mencapai sekitar 99,8% (0,999 × 0,999). Tambah satu layanan pembayaran 99,9%, angkanya turun ke sekitar 99,7%.
4. **Pilih target yang sesuai.** Untuk banyak bisnis kecil dan menengah, 99,9% sudah realistis. Target 99,99% biasanya membutuhkan server cadangan di lokasi berbeda dan tim yang siaga.
5. **Ukur dan laporkan setiap bulan.** Target tanpa pengukuran hanyalah harapan.

## Bagaimana cara meningkatkan uptime website?

- **Ketahui lebih cepat.** Waktu down sangat ditentukan oleh seberapa cepat Anda sadar ada masalah. Pemantauan setiap menit dengan notifikasi ke WhatsApp atau Telegram memangkas waktu itu.
- **Perpanjang otomatis domain dan SSL,** dan pasang pengingat sebelum kedaluwarsa.
- **Uji pembaruan di lingkungan staging** sebelum dipasang di website utama.
- **Siapkan cadangan yang bisa dipulihkan,** dan uji pemulihannya.
- **Gunakan CDN dan perlindungan DDoS** untuk website yang ramai. Baca [serangan DDoS](/insight/serangan-ddos).
- **Catat setiap insiden:** penyebab, lama gangguan, dan perbaikannya, supaya kesalahan yang sama tidak terulang.

diPantau mencatat uptime dan waktu respons setiap website yang Anda pantau dari Jakarta, lalu menyusunnya menjadi laporan harian, mingguan, bulanan, kuartalan, dan tahunan yang bisa diunduh. Paket Free mengecek satu website setiap lima menit; paket Basic dan Business mengecek setiap menit. [Mulai gratis](/signup) untuk mengetahui uptime website Anda yang sebenarnya.

## Pertanyaan umum

### Apa arti uptime 99,9%?

Website boleh down paling lama sekitar 43 menit dalam sebulan 30 hari, atau sekitar 8 jam 46 menit dalam setahun.

### Bagaimana rumus menghitung uptime?

Uptime (%) = (total waktu − waktu down) ÷ total waktu × 100. Alat pemantauan biasanya memakai jumlah pengecekan berhasil dibagi seluruh pengecekan.

### Apa beda SLA dan SLO?

SLO adalah target internal, misalnya uptime 99,9%. SLA adalah perjanjian dengan pelanggan yang memuat konsekuensi, misalnya kredit layanan, bila target itu tidak tercapai.

### Berapa uptime yang bagus untuk website bisnis?

Untuk sebagian besar bisnis kecil dan menengah, 99,9% per bulan adalah target yang realistis. Layanan pembayaran atau aplikasi penting biasanya menargetkan 99,95% sampai 99,99%.

### Apakah uptime 100% mungkin?

Dalam praktiknya hampir tidak mungkin dijamin. Pemeliharaan, pembaruan, gangguan jaringan, dan layanan pihak ketiga selalu membawa risiko. Yang realistis adalah menekan downtime dan memulihkannya secepat mungkin.

Sumber: [Amazon Compute Service Level Agreement](https://aws.amazon.com/ec2-sla/) · [Google Workspace Service Level Agreement](https://workspace.google.com/terms/sla/) · [Google SRE Book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) · [Bisnis.com: Komdigi soal gangguan Google 21 Desember](https://teknologi.bisnis.com/read/20261222/101/2031560/komdigi-buka-suara-soal-gangguan-layanan-google-senin-2112) · [Bisnis.com: Biznet Gio Cloud kena ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412)
