Ransomware adalah jenis malware yang mengunci atau mengenkripsi data dan sistem korban, lalu meminta tebusan agar akses dikembalikan. Kelompok ransomware modern juga mencuri data sebelum menguncinya, lalu mengancam membocorkannya bila tebusan tidak dibayar. Di Indonesia, serangan ini naik tajam: Cyble mencatat 56 serangan ransomware terhadap organisasi Indonesia sepanjang 1 Januari hingga 23 November 2026, naik dari 30 serangan sepanjang 2025 dan 16 serangan pada 2024.

## Bagaimana ransomware bekerja?

Serangan ransomware jarang terjadi dalam satu langkah. Umumnya polanya seperti ini:

1. **Masuk:** lewat email phishing, kata sandi yang bocor, akses jarak jauh (RDP atau VPN) yang lemah, atau celah perangkat lunak yang belum ditambal.
2. **Menyebar:** penyerang berpindah ke server lain dan mencari akun admin, sering selama berhari-hari tanpa ketahuan.
3. **Mencuri data:** file penting disalin ke luar sebagai bahan ancaman.
4. **Mematikan cadangan:** backup yang terhubung ke jaringan dihapus atau ikut dienkripsi.
5. **Mengunci dan memeras:** data dienkripsi, layanan berhenti, dan catatan tebusan muncul.

{{youtube id="eizn9TC68E8" title="Protecting Yourself from Ransomware" credit="Video: IBM Technology / YouTube" link="https://www.youtube.com/@IBMTechnology"}}

## Pelajaran dari serangan ke Biznet Gio Cloud

Kasus terbaru yang paling banyak dibicarakan menimpa penyedia cloud lokal. Tim teknis Biznet Gio Cloud pertama kali mendeteksi aktivitas mencurigakan pada infrastruktur Object Storage pada Senin, 14 Desember 2026 pukul 06.45 WIB, dan satu jam kemudian gangguan terdeteksi pada layanan GIO Enterprise Cloud. Investigasi awal mengindikasikan serangan ransomware.

Untuk membatasi dampak, Biznet Gio membatasi trafik internasional dan mengisolasi infrastruktur yang terdampak. Perusahaan mengakui sebagian data pelanggan mungkin hilang, melibatkan Cisometric untuk investigasi forensik, dan menjanjikan kompensasi bagi pelanggan. Layanan NEO Lite baru pulih sebagian pada 16 Desember 2026 pukul 18.05 WIB, lebih dari dua hari setelah gangguan pertama.

Beberapa pelajaran bagi pemilik website dan aplikasi:

- **Penyedia infrastruktur juga bisa terkena.** Serangan pada satu lapisan, di sini penyimpanan objek, bisa merembet ke layanan lain yang bergantung padanya.
- **Backup harus terpisah.** Cadangan yang berada di penyedia dan jaringan yang sama ikut terancam. Simpan salinan di lokasi lain dan uji pemulihannya.
- **Waktu pemulihan bisa berhari-hari.** Rencanakan apa yang terjadi pada bisnis Anda jika website mati 48 jam.
- **Anda harus tahu lebih dulu.** Website yang dipantau sendiri memberi tahu pemiliknya lewat notifikasi dalam hitungan menit, bukan lewat keluhan pembeli.

## Haruskah membayar tebusan?

Membayar tidak menjamin data kembali atau tidak dibocorkan, dan justru membiayai serangan berikutnya. Menurut laporan Cost of a Data Breach 2025 dari IBM dan Ponemon Institute, 63% organisasi yang terkena ransomware menolak membayar, naik dari 59% tahun sebelumnya. Penegak hukum juga makin aktif: pada Desember 2026 polisi menyita lebih dari 300 server dan domain serta sekitar €3 juta dalam operasi terhadap kelompok ransomware Akira.

## Cara mencegah dan bersiap menghadapi ransomware

| Langkah | Yang dilakukan |
| --- | --- |
| Tambal sistem | Perbarui CMS, plugin, server, dan VPN secepatnya, terutama celah yang sedang dieksploitasi |
| Kunci akses | Verifikasi dua langkah untuk email, panel hosting, dan akses jarak jauh |
| Backup 3-2-1 | Tiga salinan, dua media berbeda, satu di luar lokasi dan tidak terhubung |
| Uji pemulihan | Latih restore secara berkala, bukan hanya membuat backup |
| Batasi hak akses | Akun admin hanya untuk yang membutuhkan |
| Latih tim | Kenali phishing, pintu masuk ransomware yang paling sering |
| Pantau 24/7 | Ketahui saat website mati, berubah isi, atau sertifikatnya bermasalah |

Pemantauan tidak mencegah serangan, tetapi menentukan seberapa cepat Anda bereaksi. diPantau mengecek website dan aplikasi Anda setiap menit dan mengabari tim lewat WhatsApp, Telegram, atau email begitu ada yang tidak menjawab. Fitur cek kata kunci menangkap halaman yang tiba-tiba berubah atau terkena deface, dan riwayat insiden membantu menyusun laporan untuk manajemen atau asuransi.

:::note
Butuh bantuan memulihkan atau memperkuat website setelah insiden? [Krona](https://www.krona.co.id/services/), perusahaan saudara diPantau, menangani pengembangan website dan managed services.
:::

## Pertanyaan umum

### Ransomware adalah virus?

Ransomware termasuk malware, keluarga perangkat lunak berbahaya yang juga mencakup virus. Bedanya, tujuan ransomware jelas: mengunci data dan memeras korban.

### Apa contoh ransomware terkenal?

WannaCry menyebar ke ratusan ribu komputer di seluruh dunia pada 2017. Belakangan, kelompok seperti LockBit dan RansomHouse disebut dalam data ancaman di Indonesia oleh BSSN dan Cyble.

### Bagaimana tanda website terkena ransomware?

Website tiba-tiba tidak bisa diakses atau menampilkan galat, file berubah nama dengan ekstensi aneh, muncul catatan tebusan di server, atau panel hosting tidak bisa dibuka. Pemantauan uptime membantu Anda tahu dalam hitungan menit.

### Apakah data bisa dipulihkan tanpa membayar?

Bisa, jika Anda punya backup yang terpisah dan sudah diuji. Untuk sebagian jenis ransomware lama, alat dekripsi gratis tersedia di situs No More Ransom.

Sumber: [Bisnis.com: Biznet Gio Cloud kena ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [Bisnis.com: janji kompensasi](https://teknologi.bisnis.com/read/20261216/101/2029938/biznet-gio-cloud-janjikan-kompensasi-usai-layanan-lumpuh-akibat-ransomware) · [detikInet: status pemulihan](https://inet.detik.com/security/d-8801640/neo-lite-biznet-gio-mulai-pulih-usai-ransomware-ini-status-layanan-lain) · [CXO Digital Pulse: data pelanggan](https://www.cxodigitalpulse.com/biznet-gio-cloud-ransomware-attack-exposes-vulnerabilities-in-cloud-resilience-and-business-continuity/) · [Bisnis.com: data Cyble](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026) · [IBM: What is ransomware?](https://www.ibm.com/think/topics/ransomware) · [The Hacker News: operasi Akira](https://thehackernews.com/search/label/ransomware) · [Bisnis.com: data BSSN](https://teknologi.bisnis.com/read/20261111/84/2020282/bssn-serangan-siber-ke-sektor-ketenagalistrikan-sasar-aktivitas-operasional/2) · [Fortune IDN: data Cyble](https://www.fortuneidn.com/tech/56-serangan-ransomware-di-indonesia-00-5mjpg-0rm7x0) · [No More Ransom](https://www.nomoreransom.org/)
