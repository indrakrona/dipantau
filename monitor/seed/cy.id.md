Pada Oktober 2026, seorang politikus senior Jepang menyebut negaranya sedang berada dalam *"state of emergency in cyber space"*. Sebulan kemudian, di Jakarta, Komdigi menerbitkan tiga surat imbauan darurat kepada instansi pemerintah setelah BSSN mengeluarkan peringatan keamanan. Dua negara, dua bulan, satu pola: serangan siber makin cepat, makin otomatis, dan menyasar apa pun yang terhubung ke internet, termasuk website bisnis biasa.

Artikel ini merangkum apa yang terjadi di Jepang dan Indonesia sepanjang 2026, apa benang merahnya, dan langkah konkret yang bisa diambil pemilik website.

{{img:cy-tokyo}}

## Jepang: dari kebocoran data hingga "darurat siber"

Jepang lama dianggap relatif aman berkat "tembok bahasa". Tahun 2026 membuktikan anggapan itu sudah usang. Badan Kepolisian Nasional Jepang mencatat **123 insiden ransomware pada semester I 2026**, angka tertinggi untuk periode enam bulan sejak pencatatan dimulai ([Insurance Journal](https://www.insurancejournal.com/news/international/2026/09/11/884766.htm)). Forescout juga mencatat Jepang naik menjadi negara ke-14 yang paling banyak diserang kelompok ransomware pada Januari–April 2026, dari posisi ke-28 dua tahun sebelumnya ([Forescout](https://www.forescout.com/blog/japans-2026-cyber-threat-landscape-risks-threats-and-guidance/)).

Puncaknya terjadi pada kuartal III dan Oktober. Insikt Group dari Recorded Future mencatat serangkaian insiden besar ([Recorded Future](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)):

- **EPARK** (Juli): platform reservasi, sekitar 33 juta data bocor.
- **Times Car** (September): sekitar 6,6 juta akun layanan berbagi mobil terdampak.
- **IDC Frontier** (7 Oktober): serangan ransomware pada penyedia cloud anak usaha SoftBank yang mengganggu **495 perusahaan dan pemerintah daerah**.
- **Sourcenext** (13 Oktober): penyalahgunaan API data anggota yang menjangkau sekitar 22,5 juta data pelanggan.

Efek serangan ke IDC Frontier menunjukkan risiko rantai pasok. Sistem Nissui Logistics berhenti di 17 lokasi dan website Prefektur Ibaraki ikut offline ([The Next Web](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)). Perusahaan-perusahaan itu tidak diserang langsung; penyedia cloud mereka yang tumbang.

### Respons pemerintah Jepang

Undang-undang *Active Cyber Defense* mulai berlaku 1 Oktober 2026 dan mewajibkan operator infrastruktur kritis tertentu melaporkan insiden. JPCERT/CC menyoroti empat teknik yang dipakai penyerang: mengeksploitasi sistem yang belum di-patch atau salah konfigurasi, menyerang API (kadang dengan kredensial curian), memanfaatkan celah kritis pada Metabase, dan menanam *web shell* di server ([Recorded Future](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)).

Soal peran AI, para ahli berbeda pendapat. GMO Cybersecurity by Ierae melaporkan sebuah alat uji penetrasi berbasis AI dipakai terhadap sekitar 80 perusahaan Jepang, sementara pakar yang diwawancarai The Japan Times menilai belum ada bukti kuat bahwa AI memandu serangan-serangan tersebut ([The Next Web](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)). Yang disepakati: biaya melancarkan serangan makin murah.

## Indonesia: serangan hampir dua kali lipat

{{img:chart-cyber}}

Di Indonesia, skala serangannya terlihat dari volume. Laporan Ancaman Digital Semester I 2026 dari AwanPintar.id mencatat **257,98 juta serangan siber** pada Januari–Juni 2026, naik 93,33% dibanding periode yang sama 2025, atau rata-rata sekitar 16 serangan per detik ([Fortune Indonesia](https://www.fortuneidn.com/tech/riset-serangan-siber-ke-ri-tembus-258-juta-naik-93-dalam-6-bulan-00-4pj81-66kn5y)). Jenis yang paling dominan adalah upaya mendapatkan hak akses administrator, yaitu mengambil alih sistem, bukan sekadar mengintip.

Ransomware juga meningkat tajam. Perusahaan keamanan siber Cyble mencatat **56 serangan ransomware** terhadap organisasi di Indonesia sepanjang 1 Januari hingga 23 November 2026, naik dari 30 serangan pada 2025 dan 16 serangan pada 2024 ([Bisnis.com](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026)). Sektor paling sering disasar adalah instansi pemerintah dan penegak hukum, disusul jasa keuangan serta energi. Cyble juga mencatat aksi *hacktivist* berupa *defacement*, DDoS, dan kebocoran data yang berdampak pada lebih dari 1.900 domain Indonesia ([Katadata](https://katadata.co.id/amp/digital/teknologi/6b0d0f6fb9321/serangan-hacker-ransomware-ke-ri-melonjak-pemerintah-dan-bank-jadi-sasaran)).

### November 2026: peringatan BSSN dan Komdigi

{{img:cy-jakarta}}

Pada 8 November 2026 BSSN menerbitkan *Security Advisory*, dan sehari kemudian Komdigi mengirim tiga surat imbauan kepada pengguna Pusat Data Nasional, pengelola domain instansi, dan seluruh penyelenggara sistem elektronik publik ([Katadata](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah); [Siaran pers Komdigi](https://infopublik.id/kategori/siaran-pers/996648/siaran-pers-waspada-ancaman-serangan-siber-kemkomdigi-perkuat-kesiapsiagaan-layanan-digital-pemerintah)). Isinya: memperkuat autentikasi akun administrator, memperbarui perangkat lunak, meningkatkan perlindungan DDoS, memperketat pemantauan jaringan, dan memastikan *backup* serta mekanisme pemulihan layanan berjalan.

Pada saat yang sama, dasbor FortiGuard Labs mencatat sekitar 2,2 juta percobaan serangan ke Indonesia dalam 24 jam, tertinggi di Asia Tenggara, dengan sektor keuangan menjadi sasaran utama. BSSN menekankan bahwa keaslian ancaman yang beredar di media sosial belum terverifikasi, namun tetap meminta semua pihak bersiaga.

Satu temuan lain patut dicatat. Pemindaian Vaksincom per 23 Oktober 2026 menemukan 96,7% versi PHP yang terbaca pada situs *.go.id* sudah tidak lagi mendapat pembaruan keamanan resmi ([Katadata](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah)). Masalah serupa sangat mungkin terjadi di website bisnis yang lama tidak diperbarui.

## Benang merah: website adalah pintu depan sekaligus target

Jika ditarik garis dari Tokyo ke Jakarta, polanya mirip:

1. **Sistem yang menghadap internet diserang lebih dulu.** Website, panel admin, VPN, dan API adalah titik masuk favorit.
2. **Perangkat lunak usang membuka jalan.** Celah yang sudah diumumkan tetap dieksploitasi karena banyak pemilik sistem belum menambalnya.
3. **Pihak ketiga ikut menentukan nasib Anda.** Ketika penyedia cloud atau hosting diserang, website Anda bisa ikut down walau tidak disentuh sama sekali.
4. **Dampaknya sering terlihat sebagai downtime.** DDoS membuat website tidak bisa diakses; *defacement* mengubah tampilan atau menyisipkan konten. Laporan Keamanan Siber BSSN 2024 mencatat 4.071 dari 5.780 dugaan kasus *web defacement* berupa sisipan konten judi online ([GoodStats, mengutip BSSN](https://data.goodstats.id/statistic/iklan-judi-online-ramai-masuk-situs-pemerintahan-ini-datanya-q4F5z)).

## Daftar periksa untuk pemilik website

Anda tidak perlu tim keamanan sebesar bank untuk menutup sebagian besar celah. Mulailah dari sini:

- **Perbarui semuanya secara rutin:** CMS (misalnya WordPress), plugin, tema, PHP, dan panel hosting. Hapus plugin yang tidak dipakai.
- **Aktifkan autentikasi dua faktor (MFA)** untuk akun admin website, hosting, domain, dan email.
- **Backup otomatis dan uji pemulihannya.** Backup yang belum pernah dicoba dipulihkan belum tentu bisa dipakai.
- **Pasang lapisan perlindungan** seperti CDN atau *web application firewall* untuk meredam DDoS dan serangan umum.
- **Pantau website dari luar, setiap menit.** Ketahui segera jika website tidak bisa diakses, jika sertifikat SSL akan habis, atau jika isi halaman berubah tanpa izin.
- **Siapkan kontak darurat:** siapa yang dihubungi di tim, di penyedia hosting, dan bagaimana mengabari pelanggan.

## Mengapa pemantauan konten penting untuk mendeteksi defacement

Website yang terkena *defacement* sering tetap "hidup", karena server masih merespons normal. Pemeriksaan biasa yang hanya melihat apakah website bisa dibuka tidak akan menangkapnya. Di sinilah pemeriksaan kata kunci berguna: sistem memastikan teks tertentu (misalnya nama brand Anda) masih ada di halaman, dan memberi peringatan jika hilang atau berubah.

[diPantau.com](/signup) memeriksa website Anda hingga setiap menit dari luar jaringan Anda, mengingatkan sebelum sertifikat SSL berakhir, dan pada paket Business dapat memeriksa kata kunci di halaman. Notifikasi dikirim lewat WhatsApp, Telegram, atau email, sehingga Anda bisa bertindak sebelum pelanggan atau mesin pencari menyadarinya.

## Pertanyaan yang sering diajukan

**Berapa jumlah serangan siber ke Indonesia pada 2026?**
Menurut AwanPintar.id, terdapat 257,98 juta serangan pada semester I 2026, naik 93,33% dari semester I 2025. BSSN secara terpisah mencatat lebih dari 3,3 miliar anomali trafik sepanjang 2026, meski anomali tidak selalu berarti serangan yang berhasil.

**Mengapa Jepang menyatakan "darurat siber" pada Oktober 2026?**
Karena gelombang serangan beruntun, termasuk ransomware terhadap penyedia cloud IDC Frontier yang mengganggu 495 perusahaan dan pemerintah daerah, serta kebocoran data jutaan pelanggan di beberapa perusahaan besar.

**Apakah website bisnis kecil juga menjadi target?**
Ya. Sebagian besar serangan bersifat otomatis dan memindai seluruh internet untuk mencari perangkat lunak usang atau kata sandi lemah, tanpa memilih besar kecilnya bisnis.

**Apa tanda website terkena defacement?**
Tampilan berubah, muncul konten asing seperti iklan judi online, atau halaman dialihkan ke situs lain. Pemantauan kata kunci membantu mendeteksinya secara otomatis.

## Sumber

- Recorded Future (Insikt Group), "Behind Japan's Warnings of a Cyber Crisis", 22 Oktober 2026. [Tautan](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)
- The Next Web, "Japan steps up cyber warnings as data leaks hit millions of customers", 12 Oktober 2026. [Tautan](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)
- Insurance Journal, laporan rekor ransomware Jepang semester I 2026, 11 September 2026. [Tautan](https://www.insurancejournal.com/news/international/2026/09/11/884766.htm)
- Forescout, "Japan's 2026 Cyber Threat Landscape". [Tautan](https://www.forescout.com/blog/japans-2026-cyber-threat-landscape-risks-threats-and-guidance/)
- Fortune Indonesia, "Riset: Serangan Siber ke RI Tembus 258 Juta, Naik 93% dalam 6 Bulan", 19 Agustus 2026. [Tautan](https://www.fortuneidn.com/tech/riset-serangan-siber-ke-ri-tembus-258-juta-naik-93-dalam-6-bulan-00-4pj81-66kn5y)
- Bisnis.com, "Sektor Pemerintahan Paling Sering Terima Serangan Ransomware November 2026", 27 November 2026. [Tautan](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026)
- Katadata, "Serangan Hacker Ransomware ke RI Melonjak, Pemerintah dan Bank Jadi Sasaran", 30 November 2026. [Tautan](https://katadata.co.id/amp/digital/teknologi/6b0d0f6fb9321/serangan-hacker-ransomware-ke-ri-melonjak-pemerintah-dan-bank-jadi-sasaran)
- Katadata, "Komdigi Terbitkan Tiga Surat Imbauan Antisipasi Serangan Hacker ke Pemerintah", 10 November 2026. [Tautan](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah)
- InfoPublik, Siaran Pers Kemkomdigi, 10 November 2026. [Tautan](https://infopublik.id/kategori/siaran-pers/996648/siaran-pers-waspada-ancaman-serangan-siber-kemkomdigi-perkuat-kesiapsiagaan-layanan-digital-pemerintah)
- GoodStats, data web defacement judi online dari Laporan Keamanan Siber BSSN 2024. [Tautan](https://data.goodstats.id/statistic/iklan-judi-online-ramai-masuk-situs-pemerintahan-ini-datanya-q4F5z)

*Foto: Mika Baumeister, Louie Martinez, dan Eko Herwantoro di Unsplash (Lisensi Unsplash). Grafik: diPantau.com.*
