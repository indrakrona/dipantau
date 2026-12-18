"""Onboarding e-mail series: copy in English and Bahasa Indonesia.

Strategy (one goal per e-mail, one main button):
  Activate   1 welcome · 2 first_site · 3 telegram   -> first site + first alert contact
  Educate    4 downtime_cost · 5 defacement          -> why fast alerts and keyword checks matter
  Spread     6 referral                              -> invite friends, earn sites and credit
  Prove      7 report                                -> their own numbers from the first days
  Convert    8 whatsapp                              -> Free -> Basic (WhatsApp step of the ladder)
  Differ     9 ai_agent                              -> MCP: connect diPantau to AI agents

Blocks: ("p", text) · ("h", text) · ("steps", [(title, text, done_flag)]) · ("cta", label, path) ·
("box", tone, title, text) · ("ladder",) · ("calc",) · ("stats",) · ("referral",) · ("img", file, alt, width) ·
("list", [items]) · ("sign",)
Text may use {placeholders} (see lifecycle.facts_for) and <b>…</b> for emphasis. Values are escaped.
"""

SERIES = [
    # key, hours after sign-up, condition name (see lifecycle.CONDITIONS)
    ("welcome", 0, "always"),
    ("first_site", 24, "no_site"),
    ("telegram", 48, "no_telegram"),
    ("downtime_cost", 96, "always"),
    ("defacement", 144, "always"),
    ("referral", 192, "referral_on"),
    ("report", 264, "has_site"),
    ("whatsapp", 384, "on_free"),
    ("ai_agent", 504, "always"),
]

GOALS = {
    "welcome": ("Activation: add the first website", "Aktivasi: tambah website pertama"),
    "first_site": ("Activation: rescue sign-ups with no website", "Aktivasi: pengguna yang belum menambah website"),
    "telegram": ("Activation: connect the fastest free channel", "Aktivasi: hubungkan Telegram"),
    "downtime_cost": ("Education: what an outage costs", "Edukasi: kerugian saat website down"),
    "defacement": ("Education: keyword check vs. defacement", "Edukasi: cek kata kunci vs. deface/judol"),
    "referral": ("Growth: invite friends", "Growth: ajak teman"),
    "report": ("Proof: their own numbers", "Bukti: angka mereka sendiri"),
    "whatsapp": ("Conversion: Free to Basic", "Konversi: Free ke Basic"),
    "ai_agent": ("Differentiation: MCP for AI agents", "Diferensiasi: MCP untuk AI agent"),
}

C = {
    # 1 ------------------------------------------------------------------ welcome
    "welcome": {
        "en": {
            "subject": "Welcome to diPantau, {first}: your first website in 60 seconds",
            "preheader": "Three small steps and you'll know about downtime before your customers do.",
            "eyebrow": "Welcome aboard",
            "title": "Your websites now have someone watching them, day and night.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "Thanks for joining diPantau. From now on we check your websites around the clock and tell you "
                      "the moment one stops answering, so you hear it from us, not from an angry customer."),
                ("p", "You're on the <b>{plan}</b> plan. Getting set up takes three small steps:"),
                ("steps", [
                    ("Add your website", "Paste the address. We start checking it straight away.", "has_site"),
                    ("Add who should be alerted", "Your e-mail and Telegram (WhatsApp on paid plans).", "has_contact"),
                    ("Send a test alert", "One tap on Alert contacts, so you know what it looks like.", None),
                ]),
                ("cta", "Add my first website", "/app/sites/new"),
                ("box", "info", "How alerts reach you",
                 "We don't wake you up for a 10-second blip. If a site stays down we step up: dashboard at once, "
                 "Telegram after 1 minute, e-mail after 3, WhatsApp after 5."),
                ("p", "Questions? Just reply to this e-mail. A real person reads it."),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Selamat datang di diPantau, {first}: pantau website pertama dalam 60 detik",
            "preheader": "Tiga langkah kecil, dan Anda tahu website down lebih dulu dari pelanggan.",
            "eyebrow": "Selamat datang",
            "title": "Website Anda kini dijaga, siang dan malam.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Terima kasih sudah bergabung dengan diPantau. Mulai sekarang kami cek website Anda terus-menerus "
                      "dan langsung memberi tahu begitu ada yang tidak bisa diakses. Anda tahu dari kami, bukan dari "
                      "pelanggan yang kesal."),
                ("p", "Anda memakai paket <b>{plan}</b>. Persiapannya hanya tiga langkah kecil:"),
                ("steps", [
                    ("Tambahkan website Anda", "Tempel alamatnya. Kami langsung mulai mengecek.", "has_site"),
                    ("Tambahkan siapa yang diberi tahu", "E-mail dan Telegram Anda (WhatsApp di paket berbayar).", "has_contact"),
                    ("Kirim notifikasi tes", "Satu klik di menu Kontak notifikasi, supaya Anda tahu tampilannya.", None),
                ]),
                ("cta", "Tambah website pertama", "/app/sites/new"),
                ("box", "info", "Cara notifikasi sampai ke Anda",
                 "Kami tidak membangunkan Anda untuk gangguan 10 detik. Jika website tetap down, notifikasi naik "
                 "bertahap: dasbor langsung, Telegram setelah 1 menit, e-mail setelah 3 menit, WhatsApp setelah 5 menit."),
                ("p", "Ada pertanyaan? Balas saja e-mail ini. Yang membaca orang sungguhan."),
                ("sign",),
            ],
        },
    },
    # 2 ------------------------------------------------------------------ first_site
    "first_site": {
        "en": {
            "subject": "{first}, nobody is watching your website yet",
            "preheader": "Your account is ready, but there's nothing to monitor. It takes one minute.",
            "eyebrow": "One step left",
            "title": "Your account is ready. Your website isn't being watched yet.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "You created your diPantau account yesterday, but no website has been added, so right now "
                      "nothing is being checked. If your site went down tonight, nobody would tell you."),
                ("img", "empty-state-sites.png", "An empty list of websites", 200),
                ("p", "Adding one takes about a minute:"),
                ("list", ["Open <b>Add website</b> and paste the address, e.g. https://yourshop.co.id",
                          "Give it a name you'll recognise in an alert",
                          "Save. The first check runs within seconds"]),
                ("cta", "Add my website now", "/app/sites/new"),
                ("box", "tip", "Not sure which page to monitor?",
                 "Start with the page that makes you money: your shop's home page, the checkout or the booking form. "
                 "You can monitor up to {site_limit} websites on your plan."),
                ("sign",),
            ],
        },
        "id": {
            "subject": "{first}, website Anda belum ada yang menjaga",
            "preheader": "Akun sudah siap, tapi belum ada yang dipantau. Cukup satu menit.",
            "eyebrow": "Tinggal satu langkah",
            "title": "Akun Anda sudah siap. Website Anda belum dipantau.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Kemarin Anda membuat akun diPantau, tapi belum ada website yang ditambahkan, jadi saat ini "
                      "belum ada yang dicek. Kalau website Anda down malam ini, tidak ada yang memberi tahu."),
                ("img", "empty-state-sites.png", "Daftar website yang masih kosong", 200),
                ("p", "Menambahkannya kira-kira satu menit:"),
                ("list", ["Buka <b>Tambah website</b> lalu tempel alamatnya, misalnya https://tokoanda.co.id",
                          "Beri nama yang mudah Anda kenali di notifikasi",
                          "Simpan. Pengecekan pertama berjalan dalam hitungan detik"]),
                ("cta", "Tambah website sekarang", "/app/sites/new"),
                ("box", "tip", "Bingung halaman mana yang dipantau?",
                 "Mulai dari halaman yang menghasilkan uang: beranda toko, halaman checkout, atau form booking. "
                 "Paket Anda bisa memantau hingga {site_limit} website."),
                ("sign",),
            ],
        },
    },
    # 3 ------------------------------------------------------------------ telegram
    "telegram": {
        "en": {
            "subject": "Get downtime alerts on Telegram within 1 minute",
            "preheader": "E-mail is easy to miss. Telegram buzzes your phone. It's free on every plan.",
            "eyebrow": "Faster alerts",
            "title": "E-mail is easy to miss. Your phone isn't.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "Right now your alerts go to e-mail, and e-mail arrives at step 3 of our ladder, three minutes "
                      "into an outage, in an inbox you may not check until morning."),
                ("p", "Telegram is step 1: <b>one minute</b> after your site goes down, your phone buzzes. "
                      "It's free on every plan, including Free."),
                ("img", "phone-alert.png", "A phone showing a diPantau down alert", 180),
                ("steps", [
                    ("Open our bot", "Search {bot} in Telegram, or tap the button below.", None),
                    ("Press Start", "The bot replies with your chat ID, a number.", None),
                    ("Paste it in diPantau", "Alert contacts → your name → Telegram chat ID → Save, then send a test.", None),
                ]),
                ("cta", "Open {bot}", "tg"),
                ("p", "Already done it? Great. Then just send yourself a test alert from <b>Alert contacts</b>."),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Dapat notifikasi down di Telegram dalam 1 menit",
            "preheader": "E-mail mudah terlewat. Telegram membunyikan HP Anda. Gratis di semua paket.",
            "eyebrow": "Notifikasi lebih cepat",
            "title": "E-mail mudah terlewat. HP Anda tidak.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Saat ini notifikasi Anda masuk lewat e-mail, dan e-mail ada di langkah ke-3: tiga menit setelah "
                      "website down, di inbox yang mungkin baru Anda buka besok pagi."),
                ("p", "Telegram ada di langkah pertama: <b>satu menit</b> setelah website down, HP Anda berbunyi. "
                      "Gratis di semua paket, termasuk Free."),
                ("img", "phone-alert.png", "HP menampilkan notifikasi website down dari diPantau", 180),
                ("steps", [
                    ("Buka bot kami", "Cari {bot} di Telegram, atau klik tombol di bawah.", None),
                    ("Tekan Start", "Bot membalas dengan chat ID Anda, berupa angka.", None),
                    ("Tempel di diPantau", "Kontak notifikasi → nama Anda → Chat ID Telegram → Simpan, lalu kirim tes.", None),
                ]),
                ("cta", "Buka {bot}", "tg"),
                ("p", "Sudah terhubung? Bagus. Tinggal kirim notifikasi tes dari menu <b>Kontak notifikasi</b>."),
                ("sign",),
            ],
        },
    },
    # 4 ------------------------------------------------------------------ downtime_cost
    "downtime_cost": {
        "en": {
            "subject": "What does one hour of downtime cost you? (a 30-second sum)",
            "preheader": "Most outages happen while nobody is looking. Here's how to put a number on it.",
            "eyebrow": "The maths of downtime",
            "title": "The expensive part of an outage is the hours nobody notices.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "A website rarely goes down at a convenient time. It's 1 a.m. on a payday weekend, the hosting "
                      "renewal failed, or a plugin update broke the checkout. Nobody notices until morning."),
                ("h", "A quick sum for your own site"),
                ("calc",),
                ("p", "Do the same sum with your own numbers: <b>orders per day × average order value ÷ 24</b> is what "
                      "one hour offline can cost, before counting ad spend sent to a dead page or customers who "
                      "don't come back."),
                ("h", "Why we alert in steps"),
                ("ladder",),
                ("p", "Short blips stay quiet, real outages get louder the longer they last. That's how you get alerts "
                      "you trust instead of alerts you mute."),
                ("cta", "Check my alert contacts", "/app/contacts"),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Berapa kerugian Anda jika website down 1 jam? (hitungan 30 detik)",
            "preheader": "Gangguan paling sering terjadi saat tidak ada yang melihat. Begini cara menghitungnya.",
            "eyebrow": "Hitung-hitungan downtime",
            "title": "Yang mahal dari website down adalah jam-jam yang tidak disadari.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Website jarang down di waktu yang pas. Bisa jam 1 pagi di akhir pekan gajian, perpanjangan "
                      "hosting gagal, atau update plugin merusak halaman checkout. Tidak ada yang sadar sampai pagi."),
                ("h", "Hitungan cepat untuk website Anda"),
                ("calc",),
                ("p", "Coba hitung dengan angka Anda sendiri: <b>pesanan per hari × rata-rata nilai pesanan ÷ 24</b> "
                      "adalah kerugian satu jam offline. Itu belum termasuk biaya iklan yang mengarah ke halaman mati "
                      "dan pelanggan yang tidak kembali."),
                ("h", "Kenapa notifikasi kami bertahap"),
                ("ladder",),
                ("p", "Gangguan singkat tidak berisik, gangguan sungguhan makin keras semakin lama berlangsung. "
                      "Hasilnya notifikasi yang Anda percaya, bukan notifikasi yang Anda bisukan."),
                ("cta", "Cek kontak notifikasi saya", "/app/contacts"),
                ("sign",),
            ],
        },
    },
    # 5 ------------------------------------------------------------------ defacement
    "defacement": {
        "en": {
            "subject": "Your website can be \"up\" and still be broken",
            "preheader": "A page that loads isn't always the right page. Here's how keyword checks catch the rest.",
            "eyebrow": "Beyond up or down",
            "title": "\"Online\" doesn't always mean \"OK\".",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "A normal uptime check asks one question: does the server answer? But some of the worst problems "
                      "answer perfectly well:"),
                ("list", ["<b>Defacement and injected spam.</b> Many Indonesian websites, schools, campuses and "
                          "agencies among them, have had online-gambling pages slipped in. The site still loads.",
                          "<b>A blank page or a database error</b> that the server returns with a normal status.",
                          "<b>Your hosting's \"account suspended\" page</b>, served at your address."]),
                ("p", "A <b>keyword check</b> fixes that. You tell us a word that must appear on the page, such as your "
                      "brand name or \"Add to cart\". If it disappears, we treat the site as down and alert you."),
                ("box", "warn", "Don't forget the padlock",
                 "We also warn you {ssl_days} days before your SSL certificate expires, on every plan. An expired "
                 "certificate shows visitors a full-screen security warning."),
                ("p", "{keyword_line}"),
                ("cta", "{keyword_cta}", "{keyword_path}"),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Website Anda bisa \"online\" tapi tetap rusak",
            "preheader": "Halaman yang terbuka belum tentu halaman yang benar. Cek kata kunci menangkap sisanya.",
            "eyebrow": "Lebih dari sekadar up atau down",
            "title": "\"Online\" belum tentu \"aman\".",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Cek uptime biasa hanya bertanya satu hal: apakah server menjawab? Padahal beberapa masalah "
                      "terburuk justru tetap menjawab dengan normal:"),
                ("list", ["<b>Deface dan spam yang disusupkan.</b> Banyak website di Indonesia, termasuk sekolah, kampus, "
                          "dan instansi, pernah disisipi halaman judi online. Websitenya tetap bisa dibuka.",
                          "<b>Halaman kosong atau error database</b> yang dikirim server dengan status normal.",
                          "<b>Halaman \"akun ditangguhkan\" dari hosting</b> yang tampil di alamat Anda."]),
                ("p", "<b>Cek kata kunci</b> mengatasinya. Anda tentukan satu kata yang wajib ada di halaman, misalnya "
                      "nama brand atau \"Tambah ke keranjang\". Jika kata itu hilang, kami anggap website down dan "
                      "memberi tahu Anda."),
                ("box", "warn", "Jangan lupa gemboknya",
                 "Kami juga mengingatkan {ssl_days} hari sebelum sertifikat SSL habis, di semua paket. Sertifikat yang "
                 "kedaluwarsa menampilkan peringatan keamanan satu layar penuh ke pengunjung."),
                ("p", "{keyword_line}"),
                ("cta", "{keyword_cta}", "{keyword_path}"),
                ("sign",),
            ],
        },
    },
    # 6 ------------------------------------------------------------------ referral
    "referral": {
        "en": {
            "subject": "Know someone with a website? You both get more",
            "preheader": "Share your link: they get a bonus, you get extra websites and credit.",
            "eyebrow": "Invite & earn",
            "title": "Help a friend sleep better. Get rewarded for it.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "Every business owner, web developer and agency you know has a website that can go down at 2 a.m. "
                      "Send them your personal link:"),
                ("referral",),
                ("h", "What you both get"),
                ("list", ["<b>Your friend:</b> +{ref_referee_sites} extra websites on Free, or a {ref_trial_days}-day "
                          "trial instead of {trial_days} on a paid plan.",
                          "<b>You:</b> +{ref_referrer_sites} free websites as soon as their first website is being monitored "
                          "(up to +{ref_cap} in total).",
                          "<b>You again:</b> {ref_credit} credit when they pay for a plan. It comes off your next invoice "
                          "automatically."]),
                ("box", "tip", "Agencies and web developers",
                 "Add diPantau to every website you hand over to a client. Your clients see your care, and each one "
                 "who upgrades earns you credit."),
                ("cta", "See my referral page", "/app/referral"),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Kenal yang punya website? Anda berdua dapat bonus",
            "preheader": "Bagikan link Anda: teman dapat bonus, Anda dapat tambahan website dan kredit.",
            "eyebrow": "Ajak teman",
            "title": "Bantu teman tidur lebih nyenyak. Anda dapat hadiahnya.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Setiap pemilik usaha, web developer, dan agensi yang Anda kenal punya website yang bisa down jam "
                      "2 pagi. Kirimkan link pribadi Anda:"),
                ("referral",),
                ("h", "Yang Anda berdua dapatkan"),
                ("list", ["<b>Teman Anda:</b> +{ref_referee_sites} website tambahan di paket Free, atau masa coba "
                          "{ref_trial_days} hari (bukan {trial_days}) di paket berbayar.",
                          "<b>Anda:</b> +{ref_referrer_sites} website gratis begitu website pertama mereka mulai dipantau "
                          "(maksimal +{ref_cap}).",
                          "<b>Anda lagi:</b> kredit {ref_credit} saat mereka membayar paket. Otomatis memotong tagihan "
                          "Anda berikutnya."]),
                ("box", "tip", "Untuk agensi dan web developer",
                 "Pasang diPantau di setiap website yang Anda serahkan ke klien. Klien melihat kepedulian Anda, dan "
                 "setiap klien yang upgrade menambah kredit Anda."),
                ("cta", "Lihat halaman referral saya", "/app/referral"),
                ("sign",),
            ],
        },
    },
    # 7 ------------------------------------------------------------------ report
    "report": {
        "en": {
            "subject": "Your first {days} days with diPantau, in numbers",
            "preheader": "{checks_fmt} checks, {incidents} outage(s) caught, {uptime} uptime.",
            "eyebrow": "Your report",
            "title": "Here's what we've been doing while you were busy.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "Since you joined, we've been checking your websites around the clock. Here are your numbers:"),
                ("stats",),
                ("p", "{report_line}"),
                ("p", "{plan_line}"),
                ("cta", "{report_cta}", "{report_path}"),
                ("sign",),
            ],
        },
        "id": {
            "subject": "{days} hari pertama Anda bersama diPantau, dalam angka",
            "preheader": "{checks_fmt} pengecekan, {incidents} gangguan tertangkap, uptime {uptime}.",
            "eyebrow": "Laporan Anda",
            "title": "Ini yang kami kerjakan selagi Anda sibuk.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Sejak Anda bergabung, kami terus mengecek website Anda tanpa henti. Ini angka-angkanya:"),
                ("stats",),
                ("p", "{report_line}"),
                ("p", "{plan_line}"),
                ("cta", "{report_cta}", "{report_path}"),
                ("sign",),
            ],
        },
    },
    # 8 ------------------------------------------------------------------ whatsapp
    "whatsapp": {
        "en": {
            "subject": "Nobody reads e-mail at 2 a.m. Everybody reads WhatsApp.",
            "preheader": "Basic adds WhatsApp alerts, 1-minute checks and 5 websites for {basic_price}/month.",
            "eyebrow": "Free → Basic",
            "title": "The one alert you'll never sleep through.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "On Free, a real outage reaches you on Telegram after 1 minute and e-mail after 3. That's good. "
                      "But if it's 2 a.m. and Telegram is muted, the ladder stops there."),
                ("p", "<b>Basic</b> adds the step that gets read: <b>WhatsApp, after 5 minutes</b> of real downtime."),
                ("ladder",),
                ("list", ["WhatsApp alerts on top of Telegram and e-mail",
                          "Checks <b>every minute</b> instead of every 5, so outages are caught sooner",
                          "{basic_sites} websites, monthly or yearly (yearly = pay 10 months)",
                          "Pay by bank transfer or QRIS. No credit card needed"]),
                ("box", "info", "{basic_price} a month is about {basic_daily} a day",
                 "Less than a cup of coffee for the alert that can save a night of lost orders."),
                ("cta", "{wa_cta}", "/app/billing"),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Tidak ada yang buka e-mail jam 2 pagi. Semua orang buka WhatsApp.",
            "preheader": "Basic menambah notifikasi WhatsApp, cek tiap menit, dan 5 website, {basic_price}/bulan.",
            "eyebrow": "Free → Basic",
            "title": "Satu notifikasi yang tidak akan terlewat saat Anda tidur.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "Di paket Free, gangguan sungguhan sampai ke Anda lewat Telegram setelah 1 menit dan e-mail "
                      "setelah 3 menit. Itu sudah bagus. Tapi kalau jam 2 pagi Telegram dibisukan, tangganya berhenti di situ."),
                ("p", "<b>Basic</b> menambah langkah yang pasti dibaca: <b>WhatsApp, setelah 5 menit</b> website benar-benar down."),
                ("ladder",),
                ("list", ["Notifikasi WhatsApp, selain Telegram dan e-mail",
                          "Cek <b>setiap menit</b>, bukan 5 menit, jadi gangguan lebih cepat tertangkap",
                          "{basic_sites} website, bulanan atau tahunan (tahunan cukup bayar 10 bulan)",
                          "Bayar via transfer bank atau QRIS. Tanpa kartu kredit"]),
                ("box", "info", "{basic_price} sebulan, sekitar {basic_daily} sehari",
                 "Lebih murah dari secangkir kopi, untuk notifikasi yang bisa menyelamatkan pesanan semalaman."),
                ("cta", "{wa_cta}", "/app/billing"),
                ("sign",),
            ],
        },
    },
    # 9 ------------------------------------------------------------------ ai_agent
    "ai_agent": {
        "en": {
            "subject": "Ask your AI assistant: \"is my website up?\"",
            "preheader": "diPantau has an MCP server. Connect it to Claude, ChatGPT or your own agents.",
            "eyebrow": "For the AI-curious",
            "title": "Your AI assistant can now look after your websites too.",
            "blocks": [
                ("p", "Hi {first},"),
                ("p", "diPantau is one of the first uptime monitors in Indonesia with an <b>MCP server</b>, the standard "
                      "way AI assistants connect to other tools. Once connected, you can simply ask:"),
                ("list", ["\"Which of my websites were down this week, and for how long?\"",
                          "\"Add monitoring for our new landing page.\"",
                          "\"Pause the staging site checks until Monday.\""]),
                ("p", "It works with Claude, ChatGPT and other MCP-compatible apps and agents, on every plan, Free "
                      "included. You sign in with your diPantau account or use an API key, and you can revoke access "
                      "at any time."),
                ("cta", "Connect an AI assistant", "/app/mcp"),
                ("p", "Not into AI? No problem. Nothing changes unless you connect something."),
                ("sign",),
            ],
        },
        "id": {
            "subject": "Tanya asisten AI Anda: \"website saya aman?\"",
            "preheader": "diPantau punya server MCP. Hubungkan ke Claude, ChatGPT, atau AI agent Anda.",
            "eyebrow": "Untuk yang suka AI",
            "title": "Asisten AI Anda kini bisa ikut menjaga website.",
            "blocks": [
                ("p", "Halo {first},"),
                ("p", "diPantau termasuk monitor uptime pertama di Indonesia yang punya <b>server MCP</b>, standar "
                      "untuk menghubungkan asisten AI ke aplikasi lain. Setelah terhubung, Anda cukup bertanya:"),
                ("list", ["\"Website mana yang down minggu ini, dan berapa lama?\"",
                          "\"Tambahkan pemantauan untuk landing page baru kita.\"",
                          "\"Jeda pengecekan situs staging sampai Senin.\""]),
                ("p", "Bisa dipakai dengan Claude, ChatGPT, dan aplikasi atau agent lain yang mendukung MCP, di semua "
                      "paket termasuk Free. Anda masuk dengan akun diPantau atau memakai API key, dan aksesnya bisa "
                      "dicabut kapan saja."),
                ("cta", "Hubungkan asisten AI", "/app/mcp"),
                ("p", "Tidak tertarik AI? Tidak masalah. Tidak ada yang berubah sampai Anda menghubungkan sesuatu."),
                ("sign",),
            ],
        },
    },
}

# Shared pieces -------------------------------------------------------------------------
UI = {
    "en": {
        "sign": ("Talk soon,", "The diPantau team"),
        "footer_why": "You're getting this because you created a diPantau account with {email}.",
        "unsub": "Unsubscribe from tips and product e-mails",
        "unsub_note": "Downtime alerts and invoices keep arriving.",
        "done": "Done",
        "calc_rows": [("Orders per day", "40"), ("Average order value", "Rp 150.000"), ("Sales per day", "Rp 6.000.000"),
                      ("One hour offline", "≈ Rp 250.000"), ("Down overnight, 8 hours", "≈ Rp 2.000.000")],
        "calc_note": "Example: a small online shop. One unnoticed night can cost as much as four years of diPantau Basic.",
        "ladder_title": "Alert ladder: how long the site has been down",
        "ladder": [("0", "Dashboard", "Immediately"), ("1", "Telegram", "After 1 minute"),
                   ("3", "E-mail", "After 3 minutes"), ("5", "WhatsApp", "After 5 minutes · paid plans")],
        "stats": [("websites", "Websites monitored"), ("checks_fmt", "Checks run"), ("uptime", "Uptime"),
                  ("incidents", "Outages caught")],
        "ref_copy": "Your personal link",
        "share_wa": "Share on WhatsApp", "share_tg": "Telegram", "share_fb": "Facebook", "share_in": "LinkedIn",
        "share_text": "I use diPantau to get a WhatsApp/Telegram alert the minute my website goes down. Try it free: {url}",
        "view_browser": "Trouble reading this? Open your dashboard",
    },
    "id": {
        "sign": ("Salam hangat,", "Tim diPantau"),
        "footer_why": "Anda menerima e-mail ini karena membuat akun diPantau dengan {email}.",
        "unsub": "Berhenti berlangganan tips dan info produk",
        "unsub_note": "Notifikasi down dan tagihan tetap dikirim.",
        "done": "Selesai",
        "calc_rows": [("Pesanan per hari", "40"), ("Rata-rata nilai pesanan", "Rp 150.000"), ("Penjualan per hari", "Rp 6.000.000"),
                      ("Satu jam offline", "≈ Rp 250.000"), ("Down semalaman, 8 jam", "≈ Rp 2.000.000")],
        "calc_note": "Contoh: toko online kecil. Satu malam yang tidak disadari bisa setara biaya 4 tahun diPantau Basic.",
        "ladder_title": "Tangga notifikasi: berapa lama website sudah down",
        "ladder": [("0", "Dasbor", "Langsung"), ("1", "Telegram", "Setelah 1 menit"),
                   ("3", "E-mail", "Setelah 3 menit"), ("5", "WhatsApp", "Setelah 5 menit · paket berbayar")],
        "stats": [("websites", "Website dipantau"), ("checks_fmt", "Pengecekan"), ("uptime", "Uptime"),
                  ("incidents", "Gangguan tertangkap")],
        "ref_copy": "Link pribadi Anda",
        "share_wa": "Bagikan di WhatsApp", "share_tg": "Telegram", "share_fb": "Facebook", "share_in": "LinkedIn",
        "share_text": "Saya pakai diPantau supaya langsung dapat notifikasi WhatsApp/Telegram saat website down. Coba gratis: {url}",
        "view_browser": "Tampilan tidak rapi? Buka dasbor Anda",
    },
}
