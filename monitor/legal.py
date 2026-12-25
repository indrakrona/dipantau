"""Privacy policy, cookie policy, cookie consent and optional tracking (Google Analytics 4, Meta Pixel).

Everything is stored in app_settings under "legal" and edited in Admin -> Privasi & cookie. Policy texts are Markdown
with placeholders ({company}, {address}, {email}, {cookie_table}, ...) that are filled from the company profile and
the cookies the site actually sets, so the pages stay accurate when settings change."""

import hashlib
import json
import re
import time

from . import settings as cfg

CONSENT_COOKIE = "consent"
CONSENT_DAYS = 180
GA_RE = re.compile(r"^G-[A-Z0-9]{4,12}$")
PIXEL_RE = re.compile(r"^\d{8,20}$")
GADS_RE = re.compile(r"^AW-\d{6,14}/[A-Za-z0-9_-]{6,40}$")  # Google Ads conversion: "AW-123456789/label"

PRIVACY_ID = """Kebijakan Privasi ini menjelaskan bagaimana **{company}** ("kami") mengumpulkan, menggunakan, menyimpan, dan melindungi data pribadi Anda saat Anda menggunakan **{site}** (website, dasbor, dan layanan notifikasinya). Kami memproses data pribadi dengan mengacu pada Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) dan peraturan terkait.

Terakhir diperbarui: **{updated}**

## 1. Siapa kami

Pengendali data pribadi untuk layanan ini adalah:

- **{company}**
- {address}
- Email: {email}{phone_line}

## 2. Data yang kami kumpulkan

| Kategori | Contoh data | Sumber |
|---|---|---|
| Akun | Nama, alamat email, kata sandi (disimpan dalam bentuk hash, bukan teks asli), bahasa, paket langganan | Anda, saat mendaftar dan memakai dasbor |
| Penerima notifikasi | Nama, nomor WhatsApp, alamat email, dan username atau ID chat Telegram dari orang yang Anda tetapkan sebagai penerima peringatan | Anda |
| Website yang dipantau | Alamat (URL) website, hasil pemeriksaan (kode status, waktu respons, isi kata kunci), data sertifikat SSL, dan riwayat gangguan | Anda dan sistem pemantauan kami |
| Penagihan | Tagihan, nominal pembayaran, bukti transfer yang Anda unggah, serta nama pengirim dan bank yang Anda isi. Kami **tidak** menyimpan nomor kartu kredit atau kata sandi perbankan | Anda |
| Formulir kontak | Nama, email, nomor telepon, nama perusahaan, isi pesan, dan alamat IP (untuk mencegah spam) | Anda |
| Data teknis | Alamat IP, jenis browser dan perangkat, halaman yang dibuka, serta waktu akses yang tercatat di log server | Otomatis saat Anda mengakses layanan |
| Cookie | Lihat [Kebijakan Cookie](/cookie) | Otomatis |

Alamat IP juga dipakai sesaat untuk memperkirakan negara pengunjung agar website tampil dalam bahasa yang sesuai. Untuk keperluan ini kami tidak menyimpan lokasi Anda.

Jika Anda memasukkan data orang lain sebagai penerima notifikasi, Anda bertanggung jawab memastikan orang tersebut mengetahui dan menyetujui bahwa nomor atau alamatnya digunakan untuk menerima peringatan dari {site}.

## 3. Untuk apa data digunakan

- **Menyediakan layanan:** memantau website Anda, mengirim peringatan saat website down atau pulih, serta pengingat sertifikat SSL.
- **Mengelola akun dan penagihan:** membuat dan mengamankan akun, menerbitkan tagihan, dan memverifikasi pembayaran.
- **Komunikasi:** menjawab pertanyaan, mengirim informasi penting tentang akun, tagihan, atau perubahan layanan.
- **Keamanan:** mencegah penyalahgunaan, spam, dan akses tanpa izin, serta menyelidiki insiden.
- **Peningkatan layanan:** memahami cara layanan digunakan. Statistik pengunjung melalui alat pihak ketiga hanya aktif jika Anda menyetujuinya lewat pengaturan cookie.
- **Kewajiban hukum:** memenuhi kewajiban perpajakan, akuntansi, dan permintaan sah dari otoritas.

## 4. Dasar pemrosesan

Kami memproses data pribadi berdasarkan dasar yang diakui UU PDP, yaitu: **pemenuhan perjanjian** dengan Anda (untuk menjalankan layanan yang Anda daftarkan), **persetujuan** Anda (misalnya untuk cookie analitik dan pemasaran), **kewajiban hukum** (misalnya penyimpanan dokumen penagihan), serta **kepentingan yang sah** (misalnya menjaga keamanan sistem dan mencegah penipuan).

## 5. Pihak yang menerima data

Kami **tidak menjual** data pribadi Anda. Data hanya dibagikan kepada pihak berikut sejauh diperlukan:

- **Penyedia server:** Hostinger, tempat server kami berjalan di pusat data **Jakarta, Indonesia**.
- **Penyedia pengiriman notifikasi:** penyedia gateway WhatsApp (Api.co.id) dan WhatsApp Business milik Meta untuk pesan WhatsApp; Telegram untuk pesan Telegram; serta penyedia layanan email untuk email. Mereka menerima nomor atau alamat tujuan beserta isi peringatan.
- **Alat analitik dan pemasaran:** {tracking_line}
- **Otoritas yang berwenang:** jika diwajibkan oleh hukum atau perintah pengadilan.

Beberapa penyedia di atas dapat memproses data di luar Indonesia. Dalam hal tersebut kami memastikan pengiriman data dilakukan sesuai ketentuan transfer data pribadi dalam UU PDP.

## 6. Berapa lama data disimpan

- **Data akun dan penerima notifikasi:** selama akun aktif. Setelah akun dihapus, data dihapus atau dianonimkan dalam waktu wajar, kecuali yang wajib kami simpan menurut hukum.
- **Hasil pemeriksaan website:** sekitar {keep_days} hari, lalu dihapus otomatis. Ringkasan uptime dan riwayat insiden dapat disimpan lebih lama selama akun aktif.
- **Data penagihan:** selama jangka waktu yang diwajibkan peraturan perpajakan dan akuntansi.
- **Pesan formulir kontak:** selama diperlukan untuk menindaklanjuti pesan Anda.
- **Log server:** dalam jangka waktu terbatas untuk keperluan keamanan.

## 7. Keamanan data

Kami menerapkan langkah teknis dan organisasi yang wajar, antara lain koneksi terenkripsi (HTTPS), kata sandi yang disimpan dalam bentuk hash, pembatasan akses ke data, pemisahan hak akses admin, dan pencatatan aktivitas admin. Tidak ada sistem yang sepenuhnya bebas risiko. Jika terjadi kegagalan pelindungan data pribadi, kami akan memberi tahu Anda dan lembaga yang berwenang secara tertulis paling lambat 3 x 24 jam sesuai Pasal 46 UU PDP.

## 8. Hak Anda

Sebagai subjek data pribadi, Anda berhak antara lain untuk:

- mendapatkan informasi tentang pemrosesan data pribadi Anda;
- mengakses dan memperoleh salinan data pribadi Anda;
- memperbaiki data yang tidak akurat;
- mengakhiri pemrosesan, menghapus, atau memusnahkan data pribadi Anda;
- menarik kembali persetujuan yang telah diberikan;
- menunda atau membatasi pemrosesan;
- mendapatkan data Anda dalam format yang umum digunakan; dan
- mengajukan keberatan atau pengaduan.

Sebagian data dapat Anda ubah langsung di dasbor. Untuk permintaan lainnya, hubungi kami di **{email}**. Kami dapat meminta verifikasi identitas sebelum memproses permintaan, dan akan menanggapinya dalam jangka waktu yang ditetapkan UU PDP.

## 9. Anak-anak

Layanan ini ditujukan untuk bisnis dan pengguna dewasa. Kami tidak dengan sengaja mengumpulkan data pribadi anak.

## 10. Perubahan kebijakan

Kami dapat memperbarui kebijakan ini dari waktu ke waktu. Tanggal "Terakhir diperbarui" di atas akan berubah, dan untuk perubahan penting kami akan memberi tahu pengguna melalui email atau dasbor.

## 11. Hubungi kami

Pertanyaan tentang privasi atau data pribadi Anda dapat dikirim ke **{email}** atau melalui [halaman kontak](/kontak).
"""

PRIVACY_EN = """This Privacy Policy explains how **{company}** ("we") collects, uses, stores and protects your personal data when you use **{site}** (its website, dashboard and alert services). We process personal data in line with Indonesia's Law No. 27 of 2022 on Personal Data Protection (the PDP Law) and related regulations.

Last updated: **{updated}**

## 1. Who we are

The data controller for this service is:

- **{company}**
- {address}
- Email: {email}{phone_line}

## 2. Data we collect

| Category | Examples | Source |
|---|---|---|
| Account | Name, email address, password (stored as a hash, never in plain text), language, subscription plan | You, when you sign up and use the dashboard |
| Alert recipients | Name, WhatsApp number, email address, and Telegram username or chat ID of the people you set to receive alerts | You |
| Monitored websites | Website addresses (URLs), check results (status code, response time, keyword matches), SSL certificate data and incident history | You and our monitoring system |
| Billing | Invoices, payment amounts, transfer receipts you upload, and the sender name and bank you enter. We do **not** store card numbers or banking passwords | You |
| Contact form | Name, email, phone number, company name, message, and IP address (to prevent spam) | You |
| Technical data | IP address, browser and device type, pages visited and access times recorded in server logs | Automatically when you use the service |
| Cookies | See our [Cookie Policy](/cookie?lang=en) | Automatically |

Your IP address is also used briefly to estimate your country so the website appears in the right language. We do not store your location for this purpose.

If you add other people as alert recipients, you are responsible for making sure they know and agree that their number or address will be used to receive alerts from {site}.

## 3. How we use data

- **To provide the service:** monitor your websites, send alerts when they go down or recover, and send SSL certificate reminders.
- **To manage accounts and billing:** create and secure accounts, issue invoices and verify payments.
- **To communicate:** answer questions and send important information about your account, billing or changes to the service.
- **For security:** prevent abuse, spam and unauthorised access, and investigate incidents.
- **To improve the service:** understand how it is used. Visitor statistics through third-party tools are only switched on if you agree in the cookie settings.
- **To meet legal obligations:** tax, accounting and lawful requests from authorities.

## 4. Legal basis

We process personal data on the grounds recognised by the PDP Law: **performance of a contract** with you (to run the service you signed up for), your **consent** (for example for analytics and marketing cookies), **legal obligations** (for example keeping billing records) and **legitimate interests** (for example keeping our systems secure and preventing fraud).

## 5. Who receives data

We **do not sell** your personal data. We only share it with the following, as far as needed:

- **Server provider:** Hostinger, whose data centre in **Jakarta, Indonesia** runs our servers.
- **Alert delivery providers:** a WhatsApp gateway provider (Api.co.id) and Meta's WhatsApp Business for WhatsApp messages; Telegram for Telegram messages; and an email service provider for email. They receive the destination number or address and the alert content.
- **Analytics and marketing tools:** {tracking_line}
- **Competent authorities:** when required by law or a court order.

Some of these providers may process data outside Indonesia. Where that happens, we make sure the transfer follows the PDP Law's rules on cross-border transfers.

## 6. How long we keep data

- **Account and alert-recipient data:** while your account is active. After an account is deleted, the data is deleted or anonymised within a reasonable time, except what we must keep by law.
- **Website check results:** about {keep_days} days, then deleted automatically. Uptime summaries and incident history may be kept longer while the account is active.
- **Billing data:** for the period required by tax and accounting rules.
- **Contact form messages:** for as long as needed to follow up on your message.
- **Server logs:** for a limited period for security purposes.

## 7. Security

We use reasonable technical and organisational measures, including encrypted connections (HTTPS), hashed passwords, restricted access to data, separate admin permissions and logging of admin activity. No system is completely risk-free. If a personal data protection failure occurs, we will notify you and the competent authority in writing within 3 x 24 hours, as required by Article 46 of the PDP Law.

## 8. Your rights

As a data subject, your rights include to:

- get information about how your personal data is processed;
- access and obtain a copy of your personal data;
- correct inaccurate data;
- end processing of, delete or destroy your personal data;
- withdraw consent you have given;
- delay or restrict processing;
- receive your data in a commonly used format; and
- object or file a complaint.

You can change some data yourself in the dashboard. For anything else, contact us at **{email}**. We may ask you to verify your identity first, and will respond within the time limits set by the PDP Law.

## 9. Children

The service is meant for businesses and adult users. We do not knowingly collect children's personal data.

## 10. Changes to this policy

We may update this policy from time to time. The "Last updated" date above will change, and for important changes we will tell users by email or in the dashboard.

## 11. Contact us

Questions about privacy or your personal data can be sent to **{email}** or through our [contact page](/kontak?lang=en).
"""

COOKIES_ID = """Kebijakan Cookie ini menjelaskan cookie yang digunakan **{site}**, milik **{company}**, dan cara Anda mengaturnya.

Terakhir diperbarui: **{updated}**

## Apa itu cookie?

Cookie adalah file teks kecil yang disimpan browser Anda saat membuka sebuah website. Cookie membantu website mengingat informasi, misalnya bahwa Anda sudah masuk ke akun atau bahasa yang Anda pilih.

## Jenis cookie yang kami gunakan

- **Wajib:** diperlukan agar website dan dasbor berfungsi dan aman, misalnya untuk menjaga sesi login dan melindungi formulir. Cookie ini tidak dapat dimatikan melalui pengaturan kami.
- **Analitik:** membantu kami memahami cara pengunjung menggunakan website, misalnya halaman yang paling sering dibuka. Hanya aktif jika Anda menyetujuinya.
- **Pemasaran:** dipakai untuk mengukur efektivitas iklan. Hanya aktif jika Anda menyetujuinya.

## Daftar cookie

{cookie_table}

## Cara mengatur cookie

Anda dapat mengubah pilihan kapan saja melalui tautan **Pengaturan cookie** di bagian bawah setiap halaman. Anda juga dapat menghapus atau memblokir cookie melalui pengaturan browser. Jika cookie wajib diblokir, sebagian fitur, seperti masuk ke dasbor, tidak akan berfungsi.

## Perubahan

Jika daftar cookie atau kebijakan ini berubah secara berarti, kami akan memperbarui tanggal di atas dan dapat meminta persetujuan Anda kembali.

Informasi lebih lanjut tentang cara kami memproses data pribadi tersedia di [Kebijakan Privasi](/privasi). Pertanyaan dapat dikirim ke **{email}**.
"""

COOKIES_EN = """This Cookie Policy explains the cookies used by **{site}**, operated by **{company}**, and how you can control them.

Last updated: **{updated}**

## What are cookies?

Cookies are small text files your browser stores when you visit a website. They help the site remember things, such as that you are signed in or which language you chose.

## The types of cookies we use

- **Necessary:** needed for the website and dashboard to work securely, for example to keep you signed in and to protect forms. They cannot be switched off in our settings.
- **Analytics:** help us understand how visitors use the website, for example which pages are visited most. Only used if you agree.
- **Marketing:** used to measure how well our ads work. Only used if you agree.

## Cookies we use

{cookie_table}

## How to control cookies

You can change your choice at any time through the **Cookie settings** link at the bottom of every page. You can also delete or block cookies in your browser settings. If you block necessary cookies, some features, such as signing in to the dashboard, will not work.

## Changes

If the cookies we use or this policy change in a meaningful way, we will update the date above and may ask for your consent again.

More about how we process personal data is in our [Privacy Policy](/privasi?lang=en). Questions can be sent to **{email}**.
"""


REFERRAL_ID = """Syarat dan Ketentuan ini mengatur keikutsertaan Anda dalam **Program Referral {site}** yang dikelola oleh **{company}** ("kami"). Dengan mendaftar dan mencentang persetujuan di dasbor, Anda ("Mitra") menyetujui seluruh ketentuan di bawah ini.

*Terakhir diperbarui: {updated}*

## 1. Pendaftaran dan kelayakan

- Program terbuka untuk pemilik akun {site} yang telah mendaftar sebagai Mitra melalui dasbor dan menyetujui ketentuan ini.
- Mitra perorangan harus berusia minimal 18 tahun. Mitra badan usaha harus didaftarkan oleh orang yang berwenang mewakilinya.
- Data pendaftaran harus benar dan terkini. Rekening penerima pembayaran harus atas nama Mitra sendiri (perorangan atau badan usaha yang terdaftar).
- Satu orang atau badan usaha hanya boleh memiliki satu keanggotaan Mitra.

## 2. Cara kerja komisi

- Setiap Mitra mendapat link dan kode referral pribadi. Akun baru yang mendaftar melalui link atau kode tersebut tercatat sebagai pelanggan rujukan Mitra.
- Mitra berhak atas komisi sebesar **{pct}** dari setiap pembayaran yang diterima dari pelanggan rujukannya, {months_line}
- Komisi dihitung dari jumlah yang benar-benar dibayar pelanggan, **tidak termasuk PPN dan kode unik transfer**, setelah dikurangi diskon, kode promo, dan kredit.
- Setiap pelanggan hanya dapat tercatat pada satu Mitra. Pencatatan terjadi saat pendaftaran dan tidak dapat dipindahkan.
- Komisi tidak diberikan untuk akun milik Mitra sendiri, akun yang dikendalikan Mitra, atau pembayaran yang dilakukan oleh Mitra untuk pelanggan rujukannya.

## 3. Masa tunggu dan pembatalan

- Setiap komisi ditahan selama **{hold} hari** sejak pembayaran pelanggan dikonfirmasi, untuk mengantisipasi pembatalan atau pengembalian dana.
- Jika pembayaran pelanggan dibatalkan, dikembalikan, atau terbukti tidak sah, komisi terkait dibatalkan. Bila komisi tersebut sudah ditransfer, kami dapat memotongnya dari komisi berikutnya.

## 4. Pembayaran komisi

- Komisi yang telah melewati masa tunggu dapat ditarik setelah saldo mencapai minimal **{min}**.
- Penarikan diajukan melalui dasbor dan ditransfer ke rekening bank yang didaftarkan Mitra pada hari kerja, setelah diverifikasi tim finance kami.
- Pembayaran komisi dikenai pemotongan pajak sesuai ketentuan perpajakan yang berlaku di Indonesia. Bukti potong akan diberikan bila diwajibkan. Mitra bertanggung jawab atas kewajiban pajak pribadinya selebihnya.
- Kami dapat menunda pembayaran untuk memeriksa aktivitas yang mencurigakan.

## 5. Larangan

Mitra dilarang:

- Mengirim spam atau pesan massal tanpa persetujuan penerima, termasuk melalui WhatsApp, e-mail, SMS, atau kolom komentar.
- Membuat klaim yang menyesatkan tentang {site}, misalnya menjanjikan fitur, harga, atau jaminan yang tidak kami tawarkan.
- Membuat akun palsu, akun ganda, atau menggunakan identitas orang lain untuk memperoleh komisi.
- Memasang iklan berbayar yang menargetkan kata kunci merek "diPantau" atau variasinya, atau meniru situs, akun media sosial, maupun materi resmi kami.
- Menyebut diri sebagai karyawan, perwakilan resmi, atau agen {company}.

Pelanggaran dapat mengakibatkan pembatalan komisi yang belum dibayar dan pengakhiran keanggotaan.

## 6. Penggunaan nama dan logo

Mitra boleh menyebut nama {site} dan memakai logo resmi dari halaman program untuk mempromosikan layanan, sepanjang tidak diubah dan tidak menimbulkan kesan bahwa Mitra adalah bagian dari {company}.

## 7. Perubahan dan pengakhiran program

- Kami dapat mengubah besaran komisi, masa tunggu, minimal penarikan, atau ketentuan ini. Perubahan berlaku untuk pembayaran pelanggan setelah tanggal perubahan dan akan diberitahukan melalui dasbor atau e-mail.
- Bila perubahan bersifat penting, Mitra diminta menyetujui ketentuan terbaru sebelum dapat mengajukan penarikan berikutnya.
- Mitra dapat berhenti kapan saja dengan menghubungi kami. Komisi yang sudah sah dan melewati masa tunggu tetap dibayarkan, kecuali terdapat pelanggaran.
- Kami dapat menghentikan program atau keanggotaan Mitra dengan pemberitahuan. Komisi yang sah sebelum penghentian tetap dibayarkan, kecuali terdapat pelanggaran.

## 8. Data pribadi

Data yang Anda berikan saat pendaftaran dan untuk pembayaran (nama, kontak, data rekening, dan NPWP bila ada) digunakan untuk menjalankan program, membayar komisi, dan memenuhi kewajiban perpajakan, sesuai [Kebijakan Privasi](/privasi) kami.

## 9. Hubungan para pihak

Mitra bertindak secara mandiri. Program ini tidak menciptakan hubungan kerja, kemitraan usaha, keagenan, maupun waralaba antara Mitra dan {company}.

## 10. Hukum yang berlaku

Ketentuan ini tunduk pada hukum Republik Indonesia. Perselisihan diselesaikan terlebih dahulu secara musyawarah.

## 11. Kontak

Pertanyaan tentang program ini dapat dikirim ke **{email}** atau melalui [halaman kontak](/kontak).
"""

REFERRAL_EN = """These Terms and Conditions govern your participation in the **{site} Referral Programme** run by **{company}** ("we", "us"). By registering and ticking the agreement in your dashboard, you (the "Partner") accept all of the terms below.

*Last updated: {updated}*

## 1. Registration and eligibility

- The programme is open to {site} account holders who register as a Partner in the dashboard and accept these terms.
- Individual Partners must be at least 18 years old. A company Partner must be registered by someone authorised to act for it.
- Registration details must be true and up to date. The bank account for payouts must be in the Partner's own name (the individual or the registered company).
- Each person or company may hold only one Partner membership.

## 2. How commission works

- Each Partner gets a personal referral link and code. New accounts that sign up through that link or code are recorded as the Partner's referred customers.
- The Partner earns **{pct}** of every payment we receive from their referred customers, {months_line}
- Commission is calculated on the amount the customer actually paid, **excluding VAT (PPN) and the unique transfer code**, after discounts, promo codes and credit.
- Each customer can be linked to only one Partner. The link is made at sign-up and cannot be transferred.
- No commission is paid for the Partner's own accounts, accounts the Partner controls, or payments the Partner makes on behalf of a referred customer.

## 3. Hold period and reversals

- Each commission is held for **{hold} days** after the customer's payment is confirmed, in case the payment is reversed or refunded.
- If a customer's payment is cancelled, refunded or found to be invalid, the related commission is cancelled. If it has already been paid out, we may deduct it from later commission.

## 4. Payouts

- Commission that has passed the hold period can be withdrawn once the balance reaches at least **{min}**.
- Payouts are requested in the dashboard and transferred to the Partner's registered bank account on business days, after our finance team has checked them.
- Payouts are subject to tax withholding under Indonesian tax law. We provide withholding slips where required. The Partner is responsible for any other personal tax obligations.
- We may delay a payout to look into suspicious activity.

## 5. Not allowed

Partners must not:

- Send spam or bulk messages without the recipient's consent, including on WhatsApp, e-mail, SMS or in comment sections.
- Make misleading claims about {site}, such as promising features, prices or guarantees we do not offer.
- Create fake or duplicate accounts, or use someone else's identity, to earn commission.
- Run paid ads that target the "diPantau" brand name or its variations, or imitate our website, social media accounts or official materials.
- Present themselves as an employee, official representative or agent of {company}.

Breaking these rules can lead to cancellation of unpaid commission and termination of the membership.

## 6. Use of our name and logo

Partners may mention {site} and use the official logo from the programme page to promote the service, as long as it is not altered and does not suggest that the Partner is part of {company}.

## 7. Changes and termination

- We may change the commission rate, hold period, minimum payout or these terms. Changes apply to customer payments made after the change and will be announced in the dashboard or by e-mail.
- For important changes, Partners will be asked to accept the new terms before they can request their next payout.
- Partners can leave at any time by contacting us. Valid commission that has passed the hold period will still be paid, unless the terms were broken.
- We may end the programme or a Partner's membership with notice. Valid commission earned before the end will still be paid, unless the terms were broken.

## 8. Personal data

The details you give when registering and for payouts (name, contact details, bank account and NPWP if provided) are used to run the programme, pay commission and meet tax obligations, as described in our [Privacy Policy](/privasi?lang=en).

## 9. Relationship

Partners act independently. The programme does not create an employment relationship, business partnership, agency or franchise between the Partner and {company}.

## 10. Governing law

These terms are governed by the laws of the Republic of Indonesia. Disputes are first settled by discussion in good faith.

## 11. Contact

Questions about the programme can be sent to **{email}** or through our [contact page](/kontak?lang=en).
"""

DEFAULTS = {
    "privacy": {"id": PRIVACY_ID, "en": PRIVACY_EN, "updated": 0},
    "cookies": {"id": COOKIES_ID, "en": COOKIES_EN, "updated": 0},
    "referral": {"id": REFERRAL_ID, "en": REFERRAL_EN, "updated": 0, "version": 1},
    "banner": {"enabled": True, "text_id": "", "text_en": "", "version": 1},
    "tracking": {"ga4": "", "meta_pixel": "", "google_ads": ""},
}

_cache = {"t": 0, "v": None}


def get(store):
    """Legal settings merged over the defaults (cached for a few seconds; saving clears the cache)."""
    if _cache["v"] is not None and time.time() - _cache["t"] < 10:
        return _cache["v"]
    try:
        saved = json.loads(store.get_setting("legal") or "{}")
    except ValueError:
        saved = {}
    out = {}
    for k, d in DEFAULTS.items():
        out[k] = {**d, **(saved.get(k) or {})}
    _cache.update(t=time.time(), v=out)
    return out


def save(store, data):
    store.set_setting("legal", json.dumps(data, ensure_ascii=False))
    _cache.update(t=0, v=None)


def categories(store):
    """Optional cookie categories that are actually in use (only these are offered in the banner)."""
    t = get(store)["tracking"]
    cats = []
    if t.get("ga4"):
        cats.append("analytics")
    if t.get("meta_pixel") or t.get("google_ads"):
        cats.append("marketing")
    return cats


def cookie_rows(store, lang):
    I = lang == "id"
    t = get(store)["tracking"]
    rows = [
        ("sid", "Wajib" if I else "Necessary", "diPantau.com",
         "Menjaga sesi login Anda di dasbor." if I else "Keeps you signed in to the dashboard.",
         f"{cfg.SESSION_DAYS} hari" if I else f"{cfg.SESSION_DAYS} days"),
        ("csrf_anon", "Wajib" if I else "Necessary", "diPantau.com",
         "Melindungi formulir dari permintaan palsu (CSRF)." if I else "Protects forms against forged requests (CSRF).",
         "Sesi browser" if I else "Browser session"),
        ("lang", "Wajib" if I else "Necessary", "diPantau.com",
         "Mengingat bahasa yang Anda pilih (Indonesia/English)." if I else "Remembers the language you chose (Indonesian/English).",
         "1 tahun" if I else "1 year"),
        (CONSENT_COOKIE, "Wajib" if I else "Necessary", "diPantau.com",
         "Menyimpan pilihan cookie Anda." if I else "Stores your cookie choices.",
         f"{CONSENT_DAYS} hari" if I else f"{CONSENT_DAYS} days"),
    ]
    if t.get("ga4"):
        rows += [("_ga, _ga_*", "Analitik" if I else "Analytics", "Google Analytics",
                  "Membedakan pengunjung dan sesi untuk statistik kunjungan." if I else "Distinguishes visitors and sessions for visit statistics.",
                  "2 tahun" if I else "2 years")]
    if t.get("meta_pixel"):
        rows += [("_fbp", "Pemasaran" if I else "Marketing", "Meta",
                  "Mengukur efektivitas iklan di Facebook dan Instagram." if I else "Measures the effectiveness of Facebook and Instagram ads.",
                  "90 hari" if I else "90 days")]
    if t.get("google_ads"):
        rows += [("_gcl_au, _gcl_aw", "Pemasaran" if I else "Marketing", "Google Ads",
                  "Mengukur pendaftaran yang berasal dari iklan Google." if I else "Measures sign-ups that come from Google ads.",
                  "90 hari" if I else "90 days")]
    return rows


def cookie_table(store, lang):
    head = ("| Nama | Jenis | Penyedia | Fungsi | Masa berlaku |\n|---|---|---|---|---|" if lang == "id" else
            "| Name | Type | Provider | Purpose | Duration |\n|---|---|---|---|---|")
    return head + "\n" + "\n".join(f"| `{n}` | {k} | {p} | {f} | {d} |" for n, k, p, f, d in cookie_rows(store, lang))


def fmt_date(ts, lang):
    from .engine import fmt_date as f
    return f(ts or time.time(), lang)


def render(store, which, lang, profile):
    """Policy Markdown with placeholders filled in."""
    doc = get(store)[which]
    text = doc.get(lang) or DEFAULTS[which][lang]
    t = get(store)["tracking"]
    tools = [n for n, on in (("Google Analytics (Google)", t.get("ga4")), ("Meta Pixel (Meta)", t.get("meta_pixel")),
                                        ("Google Ads (Google)", t.get("google_ads"))) if on]
    if lang == "id":
        tracking_line = (", ".join(tools) + ", hanya jika Anda menyetujuinya melalui pengaturan cookie.") if tools else \
            "saat ini kami tidak menggunakan alat analitik atau pemasaran pihak ketiga."
    else:
        tracking_line = (", ".join(tools) + ", only if you agree in the cookie settings.") if tools else \
            "we currently do not use third-party analytics or marketing tools."
    addr = "\n- ".join(f"{a.get('label')}: {a.get('text')}" if a.get("label") else a.get("text", "")
                       for a in (profile.get("addresses") or []) if a.get("text"))
    values = {
        "company": profile.get("legal_name") or cfg.COMPANY_NAME, "site": cfg.APP_NAME,
        "address": addr, "email": profile.get("email") or "",
        "phone_line": (f"\n- Telepon: {profile['phone']}" if lang == "id" else f"\n- Phone: {profile['phone']}") if profile.get("phone") else "",
        "updated": fmt_date(doc.get("updated"), lang), "keep_days": cfg.KEEP_DAYS,
        "cookie_table": cookie_table(store, lang), "tracking_line": tracking_line,
    }
    if which == "referral":
        from . import billing as bl
        from . import referral as rf
        rc = rf.conf(store)
        values.update(pct=f"{rc['share_pct']:g}%", hold=rc["hold_days"], min=bl.rupiah(rc["min_payout"]),
                      months_line=(f"selama {rc['share_months']} bulan sejak pelanggan tersebut mendaftar." if lang == "id"
                                   else f"for {rc['share_months']} months from that customer's sign-up.") if rc["share_months"]
                      else ("selama pelanggan tersebut tetap berlangganan dan membayar." if lang == "id"
                            else "for as long as that customer keeps paying."))
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m.group(1), m.group(0))), text)


def consent_value(request):
    """Parsed consent cookie: {"v": version, "analytics": bool, "marketing": bool} or None."""
    raw = request.cookies.get(CONSENT_COOKIE, "")
    m = re.fullmatch(r"v(\d+)\.a([01])\.m([01])", raw)
    if not m:
        return None
    return {"v": int(m.group(1)), "analytics": m.group(2) == "1", "marketing": m.group(3) == "1"}


def needs_banner(store, request):
    b = get(store)["banner"]
    if not b.get("enabled"):
        return False
    c = consent_value(request)
    return not c or c["v"] != int(b.get("version") or 1)


def csp_extra(store):
    """Extra CSP sources for the tracking tools that are switched on."""
    t = get(store)["tracking"]
    script, connect, img = [], [], []
    if t.get("ga4"):
        script += ["https://www.googletagmanager.com"]
        connect += ["https://*.google-analytics.com", "https://*.analytics.google.com", "https://www.googletagmanager.com"]
        img += ["https://*.google-analytics.com", "https://www.googletagmanager.com"]
    if t.get("meta_pixel"):
        script += ["https://connect.facebook.net"]
        connect += ["https://www.facebook.com", "https://connect.facebook.net"]
        img += ["https://www.facebook.com"]
    if t.get("google_ads"):
        script += ["https://www.googletagmanager.com", "https://www.googleadservices.com"]
        connect += ["https://www.googletagmanager.com", "https://www.googleadservices.com", "https://www.google.com",
                    "https://www.google.co.id", "https://*.doubleclick.net"]
        img += ["https://www.googletagmanager.com", "https://www.googleadservices.com", "https://www.google.com",
                "https://www.google.co.id", "https://*.doubleclick.net"]
    return list(dict.fromkeys(script)), list(dict.fromkeys(connect)), list(dict.fromkeys(img))


def ip_hash(ip):
    """Pseudonymous IP for the consent log: proves a choice was made without storing the address."""
    return hashlib.sha256(f"dipantau-consent|{time.strftime('%Y-%m')}|{ip}".encode()).hexdigest()[:16]
