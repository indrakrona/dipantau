A phishing website is a fake site that copies the look and address of a real one, such as a bank, an online shop, a government agency or your own brand, to steal passwords, OTP codes, card details or money. To spot one, check the domain spelling carefully, don’t treat the padlock icon as proof and be suspicious of any page that asks for secrets.

{{figure src="@media:wp-cover" alt="Illustration of two browser windows with similar login forms, one marked with a green tick and one with a red cross" caption="A fake site can look identical to the real one. Often the only difference is the address." credit="Illustration: diPantau"}}

## What is a phishing website?

A phishing website is a web page built to look like an official site so visitors will hand over their details or make a payment. Scammers usually copy the logo, colours and text of the real site and host it on a domain with a similar name.

Victims rarely type a fake address themselves. They’re led there through links in WhatsApp, SMS, email, ads, social media or search results. For a general guide to phishing tactics, see [what is phishing](/insight/phishing-adalah?lang=en).

For a business owner, the threat cuts two ways:

1. **Your brand gets copied** to scam your customers. Customers who get tricked tend to blame you, not the scammer.
2. **Your website admin accounts get targeted.** Scammers pose as your hosting company, domain registrar or a government agency to ask for admin passwords.

## How common are phishing websites?

Very common, and growing.

- **Globally:** the Anti-Phishing Working Group (APWG) counted 1,241,471 phishing attacks in Q3 2026, the highest since Q2 2024. August 2026 alone saw 448,527. The most-targeted sectors were SaaS and webmail (34.4%), followed by logistics and shipping (26.3%).
- **In Indonesia:** according to detikJatim, PANDI’s Indonesia Domain Abuse Data Exchange (IDADX) flagged 32,535 URLs across 25,815 domains in the first half of 2026. Online gambling dominated with 24,523 reports, followed by phishing with 6,491.

Those are only the ones detected. Many fake sites live for just a few hours, long enough to catch victims before they’re blocked.

## What are recent examples in Indonesia?

A few cases from late December 2026:

| Case | Date | How it worked |
| --- | --- | --- |
| Fake site using the KPP Seruyan tax office name | 30 December 2026 | An unofficial page used the name of the tax office in Seruyan Regency, Central Kalimantan. The tax directorate (DJP) said it wasn’t an official channel and reported it to the communications ministry |
| Fake “ministry” message to a government site admin | 26 December 2026 | A WhatsApp message with the communications ministry’s logo and a PDF letter asked for the username and password of the East Kalimantan Plantation Agency’s website, threatening restricted access within five days |
| Warning after the Astro data breach | Late December 2026 | After its 28 December incident, Astro urged users to watch out for messages, emails and calls claiming to be from Astro |

The second case should worry anyone who runs a website. East Kalimantan’s communications office pointed out the giveaways: the wrong letterhead, a format that looked AI-generated and no official signature. The request for a password was the clearest sign. Legitimate agencies and providers never ask for your password.

The third case shows a common pattern: after customer data leaks, scammers use names, phone numbers and order history to write very convincing fake messages. Read more in [data breaches: what they are and how to prevent them](/insight/kebocoran-data?lang=en).

## How do you spot a fake site copying a brand?

### Check the domain carefully

Most fake sites give themselves away in the address. If your official domain were **yourshop.co.id**, a scammer might use variations like these:

| Trick | Fake address example | What to look for |
| --- | --- | --- |
| Typos (typosquatting) | yourshopp.co.id, y0urshop.co.id | Doubled letters, a zero in place of the letter o |
| Extra words (combosquatting) | yourshop-promo.com, verify-yourshop.id | Words like “promo”, “verify”, “official”, “cs” |
| Different extension | yourshop.shop, yourshop.xyz | An extension that isn’t your real one |
| Misleading subdomain | yourshop.co.id.claim-prize.xyz | The real domain is the right-most part before the first slash |
| Look-alike letters | yourshop with characters from another alphabet | Looks the same, but shows odd codes when copied |

*These examples are made up for illustration.*

### Don’t treat the padlock as proof

The padlock means the connection to the site is encrypted, not that the site belongs to who you think. Anyone, scammers included, can get an SSL certificate for free in minutes. Our [SSL guide](/insight/ssl-adalah?lang=en) explains why.

### Watch for other signs

- It asks for an OTP, PIN or password to “verify” you.
- It pushes urgency: “offer ends in 10 minutes”, “account blocked today”.
- Prices that are too low, or a prize for a contest you never entered.
- A payment account in a person’s name rather than the company’s.
- No contact details you can check, or only a WhatsApp number.

DJP made the same point about the KPP Seruyan case: using an office’s name, logo or photos doesn’t prove a site is official.

## How can you find sites copying your brand sooner?

You can’t stop scammers from building fake sites, but you can find them faster.

{{figure src="@media:wp-langkah" alt="Four numbered icon cards: a magnifying glass, a shield with a red cross, a flag and a megaphone" caption="Four steps for dealing with a fake site: find it, confirm it, report it, then warn your customers." credit="Illustration: diPantau"}}

1. **Register the most obvious domain variations.** For example, the .id, .com and .co.id versions of your brand name. It’s cheap compared with the damage if a scammer gets them.
2. **Watch Certificate Transparency.** Every SSL certificate issued is recorded in public, searchable logs, for example through crt.sh. Services such as Cloudflare’s Certificate Transparency Monitoring email you when a new certificate is issued for your domain. Cloudflare notes that this won’t catch look-alike domains, so search the logs for your brand name regularly too.
3. **Search for your brand in search engines and ad libraries** to find ads or pages using your name and logo.
4. **Give customers a way to report.** Customers often see fake sites first. Set up a dedicated email address or number and respond quickly.
5. **Monitor your own official website.** Attackers sometimes hack the real site and hide phishing pages or gambling spam inside it.

## What should you do if you find a fake site?

1. **Document it.** Save the full address, screenshots, the time you found it and how it was being spread.
2. **Report it to the registrar and host.** Find out who manages the domain and hosts the site, and send a report to their abuse address.
3. **For .id domains, report to PANDI.** According to PANDI, through IDADX a problematic .id domain can be suspended within 24 hours, as long as it’s under .id management.
4. **Report it to Google Safe Browsing** so browsers such as Chrome warn visitors.
5. **Report it to the communications ministry via aduankonten.id,** as DJP advised for the fake tax site. For wider cyber incidents, coordinate with BSSN.
6. **Warn customers through official channels.** Name the fake address, confirm your real one and remind them you never ask for OTPs or passwords.

Publishing a list of your official channels, as DJP does with pajak.go.id and the Kring Pajak line 1500200, helps customers check for themselves.

## How do you protect website admin accounts?

The fake ministry message shows that website managers are targets too. The basics:

- Turn on two-step verification for your hosting panel, domain registrar, CMS and admin email.
- Never send a password over chat, whoever is asking.
- Keep admin accounts to a minimum and remove access for people who no longer need it.
- Back up the website regularly.
- Verify any “official letter” using a number or website you look up yourself, not one in the message.

For your own official site, diPantau’s Business plan can check for specific words on a page, such as your brand name or the order button. If those words disappear because the page was replaced or injected, you get an alert straight away. To be clear, diPantau doesn’t scan the internet for copycat sites; it makes sure your real site stays online and shows the right content.

:::note
Scammers increasingly use letters that look AI-generated. [Impact ThinkLab](https://impact.id/insights/), an AI research and training institute in the same group as diPantau, writes in its Insights about how teams can recognise and handle AI-driven fraud.
:::

## Frequently asked questions

### What does phishing website mean?

A phishing website is a fake site that copies an official one, such as a bank, online shop or government agency, to steal visitors’ login details, OTPs, card data or money.

### Is a site with a padlock icon always safe?

No. The padlock only means the connection is encrypted. Scammers can get free SSL certificates for their fake sites.

### How can I check whether a website is real or fake?

Check the domain letter by letter, type the official address yourself instead of clicking links in messages, and be suspicious of any page asking for an OTP, PIN or password.

### Where do you report a phishing site in Indonesia?

Report it to the site’s registrar and host, to PANDI for .id domains, to Google Safe Browsing and to the communications ministry via aduankonten.id.

### What should I do if I already entered my details on a fake site?

Change the passwords for the affected accounts at once, call your bank or provider on its official number to block the card or account, turn on two-step verification and report what happened.

Sources: [APWG: Phishing Activity Trends Reports](https://antiphishing.org/trendreports) · [APWG: Q3 2026 report release](https://www.helpareporter.com/news-releases/apwg-q3-2026-report-phishing-reaches-two-year-high.md) · [detikJatim: IDADX data for H1 2026](https://www.detik.com/jatim/berita/d-8558112/waspada-kejahatan-digital-masih-mengintai-pengguna-internet-indonesia) · [PANDI: IDADX](https://domain.id/en/blog/idadx-pandis-new-weapon-to-fight-online-fraud-within-24-hours) · [Kalimantan Post: fake KPP Seruyan site](https://kalimantanpost.com/2026/12/djp-kalselteng-imbau-masyarakat-waspadai-situs-palsu-mengatasnamakan-kantor-pajak-seruyan/) · [Benuanta: phishing in the ministry’s name](https://benuanta.id/pemprov-kaltim-peringatkan-phishing-catut-komdigi-incar-situs-dinas/) · [CNBC Indonesia: Astro breach](https://www.cnbcindonesia.com/tech/20261231084601-37-798624/astro-dibobol-nama-dan-alamat-pengguna-hingga-saldo-bocor) · [Cloudflare: Certificate Transparency Monitoring](https://developers.cloudflare.com/ssl/edge-certificates/additional-options/certificate-transparency-monitoring/) · [Google Safe Browsing: report a site](https://support.google.com/websearch/contact/safe_browsing)
