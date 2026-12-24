Serangan DDoS (*Distributed Denial of Service*) adalah upaya melumpuhkan website, server, atau jaringan dengan membanjirinya lewat lalu lintas palsu dari banyak perangkat sekaligus. Akibatnya, pengunjung asli tidak bisa masuk: halaman menjadi sangat lambat, menampilkan galat 503, atau tidak terbuka sama sekali. Sebagian besar serangan hanya berlangsung beberapa menit, sehingga mudah terlewat tanpa pemantauan.

{{figure src="@media:dd-cover" alt="Ilustrasi puluhan titik merah yang mengirim lalu lintas ke satu server sampai garis detak jantungnya berubah merah" caption="Dalam serangan DDoS, ribuan perangkat mengirim permintaan ke satu sasaran sampai server tidak sanggup melayani pengunjung asli." credit="Ilustrasi: diPantau"}}

## Apa itu serangan DDoS?

Cloudflare mendefinisikan DDoS sebagai upaya jahat untuk mengganggu lalu lintas normal ke server, layanan, atau jaringan dengan membanjirinya lewat trafik internet. Kata kuncinya adalah *distributed*: serangan datang dari banyak sumber, biasanya botnet, yaitu kumpulan komputer, router, kamera CCTV, atau perangkat IoT lain yang sudah dikuasai penyerang tanpa sepengetahuan pemiliknya.

Bedanya dengan DoS biasa ada pada jumlah sumber. Serangan DoS datang dari satu mesin, jadi relatif mudah diblokir. Serangan DDoS datang dari ribuan alamat IP di berbagai negara, sehingga sulit dibedakan dari pengunjung asli.

Perlu dicatat, DDoS tidak mencuri data. Tujuannya membuat layanan tidak tersedia. Meski begitu, dampaknya tetap mahal: toko online tidak bisa menerima pesanan, aplikasi tidak bisa login, dan pelanggan pindah ke kompetitor.

## Seberapa sering Indonesia diserang DDoS?

Data dua penyedia perlindungan DDoS menunjukkan Indonesia termasuk sasaran yang paling sering diserang.

- **Peringkat ketiga dunia.** Dalam laporan ancaman DDoS kuartal III 2026 (Juli–September) yang terbit 4 November 2026, Cloudflare menempatkan Indonesia di posisi ketiga lokasi yang paling banyak diserang, dengan porsi 2,93% dari seluruh serangan, di bawah Amerika Serikat dan Tiongkok. Pada kuartal yang sama, Cloudflare memitigasi 18,2 juta serangan DDoS di lapisan jaringan.
- **Naik 62%.** StormWall melaporkan serangan DDoS terhadap organisasi di Indonesia pada kuartal I 2026 naik 62% dibanding periode yang sama tahun sebelumnya. Sekitar 70% serangan bermotif finansial, dan 41% di antaranya disertai permintaan tebusan.
- **Sektor yang disasar.** Menurut StormWall, telekomunikasi menerima 26% trafik serangan, hiburan 22%, dan keuangan 17%.

Penting membaca angka ini dengan hati-hati. Cloudflare menghitung serangan yang dilihat di jaringannya, dan lokasi sasaran dikelompokkan berdasarkan negara penagihan pelanggan. Jadi angka tersebut menggambarkan tren, bukan jumlah total serangan ke seluruh Indonesia. Gambaran lebih luas tentang serangan siber sepanjang tahun ada di [rekap serangan siber Indonesia 2026](/insight/serangan-siber-indonesia-2026).

## Apa saja jenis serangan DDoS?

Cloudflare membagi serangan DDoS menjadi tiga kelompok besar. Satu serangan bisa memakai beberapa jenis sekaligus.

| Jenis | Yang dihabiskan | Contoh | Gejala di website |
| --- | --- | --- | --- |
| Volumetrik | Kapasitas bandwidth antara server dan internet | Banjir UDP, amplifikasi DNS | Website dan layanan lain di jaringan yang sama ikut lambat atau putus |
| Protokol | Sumber daya server, firewall, atau load balancer | Banjir koneksi yang tidak pernah diselesaikan | Koneksi sering *timeout*, server tampak sibuk padahal trafik halaman biasa saja |
| Lapisan aplikasi (HTTP) | Kemampuan aplikasi membuat halaman | Banjir permintaan ke halaman pencarian atau login | Galat 502, 503, atau 504; database dan CPU penuh |

Serangan lapisan aplikasi paling sulit dikenali karena setiap permintaan tampak seperti kunjungan biasa. Satu permintaan ke halaman pencarian atau keranjang belanja bisa memaksa server menjalankan banyak kueri database, sehingga beberapa ribu permintaan per detik sudah cukup untuk membuat website kecil tumbang.

## Kenapa serangan DDoS sering tidak disadari?

Karena kebanyakan serangan sangat singkat. Dalam laporan kuartal III 2026, Cloudflare mencatat 96% serangan selesai dalam waktu kurang dari 10 menit, dan 98% bertahan di bawah 1 Gbps. StormWall mencatat 62% serangan di Indonesia berakhir dalam kurang dari lima menit.

{{figure src="@media:dd-singkat" alt="Dua diagram lingkaran: 96 persen serangan selesai di bawah 10 menit dan 98 persen di bawah 1 Gbps" caption="Kiri: porsi serangan yang selesai dalam kurang dari 10 menit. Kanan: porsi serangan di bawah 1 Gbps. Data: Cloudflare, kuartal III 2026." credit="Ilustrasi: diPantau"}}

Serangan sependek itu sering sudah selesai sebelum ada orang yang sempat membuka website. Masalahnya, bagi toko online atau layanan pembayaran, lima menit tidak bisa diakses tetap berarti transaksi yang hilang. StormWall juga mencatat tren *probing*, yaitu serangan kecil untuk mencari celah, naik 81%. Serangan kecil yang berulang sering menjadi pemanasan sebelum serangan besar.

## Apa tanda website sedang diserang DDoS?

IBM merangkum beberapa tanda yang patut dicurigai:

1. Website atau layanan tiba-tiba melambat atau tidak bisa diakses sama sekali.
2. Lonjakan trafik dari satu alamat IP atau satu rentang IP.
3. Lonjakan trafik dari pengunjung dengan profil serupa, misalnya jenis perangkat atau lokasi yang sama.
4. Lonjakan permintaan ke satu halaman atau satu *endpoint* saja, misalnya halaman login.
5. Trafik melonjak di jam yang tidak biasa, atau berulang dengan pola teratur, misalnya setiap lima menit.
6. Galat atau *timeout* yang tidak bisa dijelaskan.
7. Layanan lain di jaringan yang sama ikut melambat pada waktu bersamaan.

Satu tanda saja belum tentu serangan. Lonjakan trafik juga bisa datang dari promo yang sukses atau artikel yang viral. Bedanya, pengunjung asli datang dari sumber yang wajar (iklan, media sosial, pencarian) dan membuka banyak halaman berbeda, sedangkan trafik serangan biasanya menghantam satu alamat berulang-ulang.

## Bagaimana cara mitigasi serangan DDoS?

Tidak ada website yang benar-benar kebal DDoS, tetapi dampaknya bisa ditekan dengan persiapan berikut.

### Sebelum serangan

1. **Pakai CDN atau layanan anti-DDoS.** Layanan seperti Cloudflare, Akamai, atau fitur perlindungan dari penyedia cloud menyerap trafik serangan di jaringan mereka sebelum sampai ke server Anda.
2. **Sembunyikan alamat IP asli server.** Jika memakai CDN, pastikan server hanya menerima trafik dari CDN tersebut. Kalau IP asli bocor, penyerang bisa melewati perlindungan.
3. **Batasi laju permintaan (*rate limiting*).** Batasi jumlah permintaan per IP ke halaman berat seperti login, pencarian, dan formulir.
4. **Cache sebanyak mungkin.** Halaman yang disajikan dari cache tidak membebani database.
5. **Tanya penyedia hosting.** Tanyakan apakah paket Anda mendapat perlindungan DDoS dan apa yang terjadi saat serangan: apakah server Anda akan diputus sementara untuk melindungi pelanggan lain?
6. **Siapkan rencana dan kontak darurat.** Catat siapa yang dihubungi (hosting, penyedia CDN, tim developer) dan siapa yang berwenang mengaktifkan mode perlindungan.

### Saat serangan berlangsung

1. **Pastikan masalahnya memang serangan.** Cek dari jaringan lain dan lihat log server. Langkah pengecekannya ada di panduan [cara cek website down](/insight/cara-cek-website-down).
2. **Aktifkan mode perlindungan.** Banyak layanan CDN punya mode darurat yang menampilkan tantangan kepada pengunjung sebelum masuk.
3. **Blokir pola yang jelas.** Blokir IP, negara, atau *user agent* yang mendominasi trafik serangan bila memang tidak relevan dengan bisnis Anda.
4. **Kabari pelanggan.** Pengumuman singkat di media sosial lebih baik daripada diam.
5. **Jangan bayar tebusan.** Membayar tidak menjamin serangan berhenti dan menandai Anda sebagai sasaran yang mau membayar. Laporkan insiden ke BSSN melalui kanal resminya.

### Setelah serangan

Catat kapan serangan mulai dan berakhir, halaman apa yang diserang, dan berapa lama website tidak bisa diakses. Data ini berguna untuk evaluasi, klaim SLA ke penyedia hosting, dan laporan ke manajemen.

:::note
Butuh bantuan memasang CDN, firewall aplikasi, atau merapikan server setelah serangan? [Krona](https://www.krona.co.id/services/), perusahaan saudara diPantau, menangani pengembangan website dan managed services.
:::

## Peran pemantauan uptime saat DDoS

Pemantauan uptime tidak menghentikan serangan. Fungsinya memberi tahu Anda secepat mungkin, termasuk saat serangan terjadi tengah malam atau akhir pekan, dan mencatat buktinya.

diPantau membuka website Anda dari Jakarta sesuai interval paket: setiap lima menit di paket Free, dan setiap menit di paket Basic dan Business. Jika website tidak menjawab dalam 10 detik atau mengirim galat seperti 503, diPantau mengecek ulang sekali untuk memastikan, lalu mengirim notifikasi ke Telegram dan email, ditambah WhatsApp di paket berbayar. Selama website masih down, pengecekan diulang setiap 30 detik, dan Anda dikabari lagi saat website pulih. Waktu respons setiap pengecekan juga dicatat, jadi perlambatan sebelum website benar-benar tumbang terlihat di grafik dan laporan.

Dengan interval satu menit, serangan lima menit tertangkap beberapa kali. Dengan pengecekan manual, serangan itu kemungkinan besar tidak pernah Anda ketahui. Bandingkan paketnya di [halaman harga](/#pricing).

## Pertanyaan umum

### Apa beda DoS dan DDoS?

DoS datang dari satu sumber, jadi relatif mudah diblokir. DDoS datang dari banyak perangkat sekaligus, biasanya botnet, sehingga lebih sulit dibedakan dari pengunjung asli dan lebih sulit dihentikan.

### Apakah serangan DDoS bisa mencuri data?

Tidak secara langsung. DDoS bertujuan membuat layanan tidak tersedia. Namun serangan DDoS kadang dipakai sebagai pengalih perhatian, jadi tetap periksa log keamanan setelah serangan.

### Berapa lama serangan DDoS biasanya berlangsung?

Kebanyakan singkat. Cloudflare mencatat 96% serangan pada kuartal III 2026 selesai dalam kurang dari 10 menit. Sebagian kecil bisa berlangsung berjam-jam.

### Apakah website kecil juga bisa diserang DDoS?

Bisa. Serangan bermotif tebusan, persaingan, atau sekadar iseng tidak hanya menyasar perusahaan besar. Website kecil justru lebih cepat tumbang karena kapasitas servernya terbatas.

### Ke mana melaporkan serangan DDoS di Indonesia?

Laporkan ke penyedia hosting atau CDN Anda untuk penanganan teknis, dan ke BSSN sebagai lembaga yang menangani insiden siber nasional. Simpan log dan catatan waktu serangan sebagai bukti.

Sumber: [Cloudflare: What is a DDoS attack?](https://cloudflare.com/learning/ddos) · [Cloudflare: Laporan Ancaman DDoS Kuartal 3 2026](https://blog.cloudflare.com/id-id/ddos-threat-report-2026-q3) · [TNGlobal: Indonesia peringkat ketiga](https://technode.global/2026/10/30/indonesia-third-cloudflare-ddos-target-ranking-q3-2026/) · [IDN Times: data StormWall](https://www.idntimes.com/business/economy/serangan-ddos-di-indonesia-melonjak-62-persen-mayoritas-bermotif-uang-00-bvq5c-9bxnys) · [IBM: What is a DDoS attack?](https://www.ibm.com/think/topics/ddos)
