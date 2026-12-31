Kebocoran data adalah terbukanya data pribadi atau data rahasia kepada pihak yang tidak berhak, baik karena diretas, salah konfigurasi, maupun kelalaian orang dalam. Di Indonesia, perusahaan yang mengalaminya wajib memberi tahu pemilik data dan lembaga pengawas paling lambat 3 × 24 jam menurut UU Pelindungan Data Pribadi. Pencegahan terbaik dimulai dari akun, akses, dan pemantauan.

{{figure src="@media:kb-cover" alt="Ilustrasi tabung database yang retak dengan kotak-kotak merah bocor keluar dan tanda silang merah" caption="Kebocoran data jarang terlihat dari luar. Yang pertama terasa biasanya justru dampaknya: penipuan atas nama perusahaan Anda." credit="Ilustrasi: diPantau"}}

## Apa itu kebocoran data?

Kebocoran data (*data leak* atau *data breach*) adalah kejadian ketika data yang seharusnya terlindungi bisa dilihat, disalin, atau diambil oleh orang yang tidak berhak. Datanya bisa berupa nama dan nomor telepon pelanggan, nomor KTP, riwayat transaksi, kata sandi, sampai dokumen internal perusahaan.

Dalam bahasa hukum Indonesia, istilahnya adalah “kegagalan pelindungan data pribadi”. Cakupannya makin luas. Menurut ringkasan PwC Indonesia atas Peraturan Pemerintah Nomor 33 Tahun 2026, kegagalan itu kini juga meliputi data yang diubah, rusak, hilang, atau tidak bisa diakses tanpa izin. Artinya, serangan ransomware yang mengunci data atau penghapusan yang tidak disengaja bisa ikut terhitung, meskipun datanya tidak tersebar ke internet.

Ada dua hal yang sering tertukar:

- **Kebocoran data:** data terbuka atau berpindah ke pihak yang tidak berhak.
- **Peredaran ulang data lama:** data dari kebocoran bertahun-tahun lalu dikumpulkan lagi, digabung dengan informasi publik, lalu disebarkan seolah-olah kebocoran baru.

Keduanya sama-sama berbahaya bagi pemilik data, tetapi penanganannya berbeda.

## Apa contoh kebocoran data di Indonesia?

Tiga kejadian dalam beberapa bulan terakhir menunjukkan bentuk yang berbeda-beda.

| Kejadian | Tanggal | Apa yang terjadi |
| --- | --- | --- |
| Aplikasi belanja Astro | Dikonfirmasi 28 Desember 2026 | Akses tidak sah ke sistem. Nama, nomor telepon, dan email semua pelanggan terdampak; sebagian juga alamat pengiriman, riwayat pesanan, nomor KTP terenkripsi, dan sebagian nomor kartu pembayaran yang disamarkan |
| Ransomware di Biznet Gio Cloud | Mulai 14 Desember 2026 | Banyak layanan cloud dan hosting lumpuh. Biznet Gio menyebut kemungkinan ada data pelanggan yang hilang, tetapi cakupannya belum dipastikan saat itu |
| Data pribadi yang ramai beredar | 5 Oktober 2026 | BSSN menyimpulkan analisis awal: bukan kebocoran baru, melainkan gabungan informasi terbuka dan data dari kebocoran sebelumnya |

### Kasus Astro: apa saja yang bocor?

Menurut CNBC Indonesia, PT Astro Technologies Indonesia mengonfirmasi insiden keamanan siber pada 28 Desember 2026. Perusahaan menyatakan sudah menutup celah, menghentikan akses tidak sah, dan memperkuat keamanan platformnya, serta melaporkan insiden ini ke Kementerian Komunikasi dan Digital.

Data yang terdampak dibagi menjadi tiga kelompok:

1. **Semua pelanggan:** nama, nomor telepon, dan alamat email jika terdaftar.
2. **Sebagian pelanggan:** riwayat pesanan dan pembayaran, penggunaan voucher, kode referral, ID perangkat, alamat pengiriman dan data penerima, nomor KTP yang terenkripsi, PIN akun yang di-*hash*, serta informasi kartu pembayaran dengan nomor yang disamarkan sebagian.
3. **Sejumlah kecil pelanggan:** saldo dan poin akun, nomor rekening untuk penarikan, alamat IP dan lokasi perangkat, serta riwayat chat dengan layanan pelanggan.

Ada pelajaran penting di sini. Data yang “hanya” berupa nama, nomor telepon, dan riwayat pesanan sudah cukup untuk membuat pesan penipuan yang sangat meyakinkan. Itulah sebabnya Astro mengimbau pengguna mewaspadai pesan, email, atau telepon mencurigakan, termasuk yang mengatasnamakan Astro.

### Data lama yang beredar ulang

Pada 5 Oktober 2026, Antara melaporkan pernyataan Sulistyo, Deputi Bidang Keamanan Siber dan Sandi Pemerintahan dan Pembangunan Manusia BSSN. Analisis awal menunjukkan data yang ramai beredar saat itu bukan berasal dari kebocoran baru, melainkan campuran informasi terbuka dan data dari kebocoran lama yang dikumpulkan ulang. Sulistyo mengingatkan bahwa data lama tetap bisa disalahgunakan bila diperjualbelikan.

## Apa penyebab kebocoran data?

Laporan *Cost of a Data Breach* 2026 dari IBM memberi gambaran global yang cukup jelas:

1. **Serangan yang disengaja** menyumbang 55% pelanggaran data, kesalahan manusia 23%, dan kegagalan sistem TI 22%.
2. **Phishing** menjadi pintu masuk paling umum selama empat tahun berturut-turut. Satu kata sandi karyawan yang tertipu bisa membuka akses ke banyak sistem. Baca juga panduan [phishing adalah](/insight/phishing-adalah).
3. **Penyalahgunaan akun yang sah** dan **serangan lewat rantai pasok** (vendor atau aplikasi pihak ketiga) termasuk jalur yang paling sering.
4. **Ransomware** terlibat di 39% insiden tahun ini, naik dari 34% setahun sebelumnya. Pelaku ransomware modern biasanya menyalin data dulu sebelum menguncinya. Lihat [cara kerja ransomware](/insight/ransomware-adalah).
5. **Data yang tidak dienkripsi.** IBM mencatat 53% organisasi yang dibobol tidak mengenkripsi data sensitif, baik saat disimpan maupun saat dikirim.

Di luar angka-angka itu, ada celah sehari-hari yang patut dicek di bisnis mana pun: kata sandi yang dipakai ulang di banyak layanan, akun admin tanpa verifikasi dua langkah, dan file cadangan atau database yang terbuka ke internet karena salah pengaturan.

## Berapa kerugian akibat kebocoran data?

IBM menghitung rata-rata biaya pelanggaran data secara global mencapai US$4,99 juta pada 2026, rekor tertinggi dan naik 12% dibanding tahun sebelumnya. Rata-rata butuh 247 hari untuk menemukan dan menahan sebuah pelanggaran. Pelanggaran yang baru tertangani setelah lebih dari 200 hari rata-rata memakan biaya US$5,65 juta, dibandingkan US$4,32 juta untuk yang lebih cepat.

Data pribadi pelanggan ada di 52% kasus. Untuk bisnis kecil, angka dolar itu mungkin terasa jauh. Yang lebih dekat adalah biaya yang tidak tercatat di laporan keuangan: pelanggan yang tertipu atas nama Anda, waktu tim yang habis untuk menjawab keluhan, dan kepercayaan yang butuh waktu lama untuk kembali.

## Apa kewajiban perusahaan menurut UU PDP?

UU Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi berlaku penuh sejak 17 Oktober 2024. Aturan pelaksananya, PP Nomor 33 Tahun 2026, diterbitkan 16 Juli 2026 dan mulai berlaku **16 Januari 2027**, minggu ini.

Pasal 46 UU PDP mewajibkan pengendali data pribadi, yaitu perusahaan atau lembaga yang menentukan untuk apa data dipakai, untuk:

1. Memberi tahu secara tertulis **paling lambat 3 × 24 jam** kepada pemilik data dan kepada lembaga pelindungan data pribadi.
2. Menyebutkan dalam pemberitahuan itu, paling sedikit, data apa yang terungkap, kapan dan bagaimana data itu terungkap, serta upaya penanganan dan pemulihan yang sudah dilakukan.
3. Dalam kondisi tertentu, mengumumkan kegagalan itu kepada masyarakat.

{{figure src="@media:kb-72jam" alt="Garis waktu dari jam 0 sampai jam 72 dengan tanda peringatan merah di awal dan ikon amplop hijau di akhir" caption="Sejak kebocoran diketahui, waktu untuk memberi tahu pemilik data dan lembaga pengawas hanya 3 × 24 jam." credit="Ilustrasi: diPantau"}}

Pelanggaran bisa dikenai sanksi administratif menurut Pasal 57: peringatan tertulis, penghentian sementara pemrosesan data, penghapusan data, sampai denda paling tinggi 2% dari pendapatan tahunan yang terkait dengan pelanggaran. Menurut PwC Indonesia, lembaga pengawas PDP belum terbentuk saat ringkasan PP 33/2026 mereka ditulis, tetapi kewajiban dalam UU PDP sendiri sudah berlaku sejak Oktober 2024.

Batas 3 × 24 jam itu singkat. Perusahaan yang baru tahu dirinya dibobol dari unggahan di media sosial sudah kehilangan banyak waktu. Karena itu, kemampuan mendeteksi lebih awal sama pentingnya dengan kemampuan mencegah.

*Artikel ini bukan nasihat hukum. Untuk kasus spesifik, konsultasikan dengan konsultan hukum yang memahami UU PDP.*

## Apa yang harus dilakukan perusahaan saat terjadi kebocoran data?

Urutan langkah berikut membantu tim tidak panik:

1. **Hentikan aksesnya.** Cabut kunci API, ganti kata sandi akun yang terlibat, putus akses vendor yang dicurigai, dan tutup celah yang ditemukan.
2. **Simpan bukti.** Jangan hapus log atau server yang terdampak. Salin log akses, catat jam kejadian, dan dokumentasikan apa yang dilihat tim.
3. **Petakan dampaknya.** Data apa saja, milik siapa, berapa banyak, dan sejak kapan. Inilah isi wajib pemberitahuan menurut Pasal 46.
4. **Beri tahu dalam 3 × 24 jam.** Kirim pemberitahuan tertulis ke pemilik data dan lembaga terkait. Untuk insiden siber, koordinasikan juga dengan BSSN.
5. **Beri pelanggan langkah yang jelas.** Data apa yang bocor, apa risikonya, dan apa yang harus mereka lakukan, misalnya mengganti kata sandi dan mewaspadai pesan yang mengatasnamakan perusahaan.
6. **Siapkan diri menghadapi penipuan susulan.** Penipu sering memakai data bocor untuk mengirim pesan palsu atas nama perusahaan. Umumkan saluran resmi Anda dan cara memastikan pesan itu asli.
7. **Tulis laporan pascainsiden.** Apa penyebabnya, apa yang diperbaiki, dan apa yang akan dicegah ke depan.

## Bagaimana cara mencegah kebocoran data?

Tidak ada sistem yang kebal, tetapi sebagian besar kebocoran bisa dipersulit dengan langkah dasar yang konsisten.

| Langkah | Kenapa penting |
| --- | --- |
| Verifikasi dua langkah (MFA) di email, hosting, panel admin, dan cloud | Kata sandi yang dicuri lewat phishing tidak cukup untuk masuk |
| Kata sandi unik untuk setiap akun, disimpan di pengelola kata sandi | Kebocoran di satu layanan tidak menjalar ke layanan lain |
| Akses seperlunya, dan cabut akses karyawan atau vendor yang sudah selesai | Makin sedikit akun yang punya akses, makin kecil peluang bocor |
| Enkripsi data sensitif dan cadangan | Data yang tercuri tidak langsung bisa dibaca |
| Simpan data secukupnya, hapus yang sudah tidak diperlukan | Data yang tidak disimpan tidak bisa bocor |
| Perbarui CMS, plugin, dan server secara rutin | Celah lama adalah jalan masuk paling murah bagi peretas |
| Latih karyawan mengenali phishing | Phishing adalah pintu masuk paling umum |
| Pantau website dan sistem dari luar | Gangguan mendadak atau isi halaman yang berubah bisa menjadi tanda awal serangan |

### Di mana pemantauan website berperan?

Supaya jelas: alat pemantauan uptime seperti diPantau tidak mendeteksi data yang dicuri. Namun banyak serangan meninggalkan jejak yang terlihat dari luar. Ransomware membuat website atau aplikasi tiba-tiba tidak bisa diakses. Peretas yang masuk ke CMS kadang mengganti isi halaman atau menyisipkan konten judi online.

diPantau membuka website Anda dari Jakarta setiap lima menit di paket Free dan setiap menit di paket Basic dan Business, lalu mengirim notifikasi lewat email, Telegram, atau WhatsApp (mulai Basic) saat website tidak menjawab. Paket Business juga bisa mengecek kata kunci tertentu di halaman, sehingga Anda diberi tahu bila isi halaman berubah atau di-*deface*. Semakin cepat Anda tahu ada yang janggal, semakin banyak waktu tersisa dari jatah 3 × 24 jam itu.

:::note
Butuh bantuan memperkuat keamanan server, merapikan akses, atau memulihkan sistem setelah insiden? [Krona](https://www.krona.co.id/services/), perusahaan saudara diPantau, menangani pengembangan website dan managed services.
:::

## Apa yang harus dilakukan jika data Anda ikut bocor?

Untuk pengguna, imbauan BSSN dan Astro sejalan:

- Ganti kata sandi akun penting, terutama yang dipakai di lebih dari satu layanan.
- Gunakan kata sandi berbeda untuk setiap akun dan pertimbangkan pengelola kata sandi.
- Aktifkan verifikasi dua langkah di email, media sosial, dan layanan keuangan.
- Jangan pernah memberikan kata sandi, PIN, atau kode OTP kepada siapa pun, termasuk yang mengaku dari perusahaan atau instansi.
- Jangan membuka tautan atau lampiran dari pengirim yang tidak dikenal.
- Hindari bot atau layanan “cek data” yang menawarkan jual beli data pribadi.

Untuk gambaran yang lebih luas, baca rangkuman [serangan siber di Indonesia 2026](/insight/serangan-siber-indonesia-2026).

## Pertanyaan umum

### Apa yang dimaksud dengan kebocoran data?

Kebocoran data adalah terbukanya data pribadi atau rahasia kepada pihak yang tidak berhak, misalnya karena peretasan, salah konfigurasi, atau kelalaian. Dalam UU PDP, istilahnya “kegagalan pelindungan data pribadi”.

### Berapa lama batas waktu melaporkan kebocoran data di Indonesia?

Pasal 46 UU PDP mewajibkan pengendali data memberi tahu pemilik data dan lembaga pelindungan data pribadi secara tertulis paling lambat 3 × 24 jam.

### Apa sanksi bagi perusahaan yang datanya bocor?

Pasal 57 UU PDP mengatur sanksi administratif, mulai dari peringatan tertulis sampai denda paling tinggi 2% dari pendapatan tahunan yang terkait pelanggaran. UU PDP juga memuat ketentuan pidana untuk perbuatan tertentu.

### Kapan PP 33 Tahun 2026 tentang pelindungan data pribadi berlaku?

PP 33/2026 diterbitkan 16 Juli 2026 dan mulai berlaku 16 Januari 2027, setelah masa transisi enam bulan.

### Apakah data lama yang beredar ulang tetap berbahaya?

Ya. BSSN menegaskan data dari kebocoran lama tetap bisa disalahgunakan, misalnya untuk penipuan yang menyebut nama dan nomor telepon korban dengan benar.

Sumber: [CNBC Indonesia: Astro dibobol](https://www.cnbcindonesia.com/tech/20261231084601-37-798624/astro-dibobol-nama-dan-alamat-pengguna-hingga-saldo-bocor) · [Antara: BSSN soal data yang beredar](https://www.antaranews.com/berita/5771816/bssn-sebut-data-pribadi-yang-beredar-kebocoran-lama-tetap-ditelusuri) · [Bisnis.com: Biznet Gio Cloud kena ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [Pasal 46 UU 27/2022](https://pasal.id/peraturan/uu/uu-no-27-tahun-2022/pasal-46) · [Hukumonline: kewajiban dan sanksi UU PDP](https://www.hukumonline.com/klinik/a/kewajiban-penting-dalam-uu-pdp-dan-sanksinya-jika-melanggar-lt633abd26570aa) · [detikInet: UU PDP berlaku penuh](https://inet.detik.com/law-and-policy/d-7597590/uu-pdp-sudah-berlaku-ini-dampak-pelanggar-kebocoran-data) · [PwC Indonesia: PP 33/2026](https://www.pwc.com/id/en/pwc-publications/services-publications/digital-publications/government-regulation-33-2026-personal-data-protection.html) · [IBM: Cost of a Data Breach 2026](https://newsroom.ibm.com/2026-07-29-ibm-study-one-in-four-malicious-breaches-are-ai-enabled,-costing-companies-6-million-on-average) · [eSecurity Planet: temuan utama laporan IBM 2026](https://www.esecurityplanet.com/cybersecurity/ibm-2026-cost-of-a-data-breach-report-key-findings/)
