A data breach is when personal or confidential data ends up in the hands of people who shouldn’t have it, whether through hacking, a misconfiguration or an insider’s mistake. In Indonesia, the company responsible must tell the people affected and the supervisory authority within 3 × 24 hours under the Personal Data Protection Law. Prevention starts with accounts, access and monitoring.

{{figure src="@media:kb-cover" alt="Illustration of a cracked database cylinder with red blocks leaking out and a red cross" caption="Data breaches are rarely visible from outside. What usually shows first is the fallout: scams sent in your company’s name." credit="Illustration: diPantau"}}

## What is a data breach?

A data breach (often called a data leak) happens when data that should be protected can be viewed, copied or taken by someone who isn’t authorised. That might be customers’ names and phone numbers, ID card numbers, transaction history, passwords or internal company documents.

Indonesian law calls it a “personal data protection failure”, and the definition is getting wider. According to PwC Indonesia’s summary of Government Regulation 33 of 2026, a failure now also covers data that is altered, corrupted, lost or made inaccessible without authorisation. So a ransomware attack that locks data, or an accidental deletion, can count even if nothing is published online.

Two things often get mixed up:

- **A breach:** data is exposed to, or moves to, someone who isn’t authorised.
- **Recirculated old data:** data from leaks years ago is collected again, combined with public information and passed around as if it were a fresh breach.

Both are dangerous for the people whose data it is, but they call for different responses.

## What are recent examples of data breaches in Indonesia?

Three events in the past few months show how different they can look.

| Event | Date | What happened |
| --- | --- | --- |
| Astro shopping app | Confirmed 28 December 2026 | Unauthorised access to systems. Names, phone numbers and emails of all customers affected; for some, delivery addresses, order history, encrypted ID numbers and partly masked payment card numbers too |
| Ransomware at Biznet Gio Cloud | From 14 December 2026 | Many cloud and hosting services went down. Biznet Gio said some customer data might be lost, but the scope wasn’t confirmed at the time |
| Personal data circulating online | 5 October 2026 | Indonesia’s cyber agency BSSN concluded from initial analysis that it wasn’t a new breach, but open-source information mixed with data from earlier leaks |

### The Astro case: what was exposed?

According to CNBC Indonesia, PT Astro Technologies Indonesia confirmed a cyber security incident on 28 December 2026. The company said it had closed the gap, stopped the unauthorised access and strengthened its platform, and that it had reported the incident to the Ministry of Communication and Digital Affairs.

The affected data falls into three groups:

1. **All customers:** name, phone number and email address, if registered.
2. **Some customers:** order and payment history, voucher use, referral codes, device IDs, delivery addresses and recipient details, encrypted ID card (KTP) numbers, hashed account PINs, and payment card information with the number partly masked.
3. **A small number of customers:** account balance and points, bank account numbers for withdrawals, IP addresses and device locations, and customer service chat history.

There’s an important lesson here. “Just” a name, phone number and order history is enough to write a very convincing scam message. That’s why Astro urged users to be wary of suspicious messages, emails and calls, including ones claiming to come from Astro.

### Old data, recirculated

On 5 October 2026, Antara reported a statement from Sulistyo, BSSN’s Deputy for Government and Human Development Cyber and Crypto Security. Initial analysis showed that the data circulating at the time wasn’t from a new breach but a mix of open information and older leaked data gathered up again. He warned that old data can still be misused if it is resold.

## What causes data breaches?

IBM’s 2026 *Cost of a Data Breach* report gives a clear global picture:

1. **Malicious attacks** caused 55% of breaches, human error 23% and IT failures 22%.
2. **Phishing** was the most common way in for the fourth year running. One employee tricked into giving up a password can open the door to many systems. See our guide to [phishing](/insight/phishing-adalah?lang=en).
3. **Abuse of valid accounts** and **supply chain attacks** (through vendors or third-party apps) are among the most frequent routes.
4. **Ransomware** was involved in 39% of incidents this year, up from 34% the year before. Modern ransomware gangs usually copy data before they encrypt it. Read [how ransomware works](/insight/ransomware-adalah?lang=en).
5. **Unencrypted data.** IBM found 53% of breached organisations hadn’t encrypted sensitive data at rest or in transit.

Beyond the statistics, a few everyday gaps are worth checking in any business: passwords reused across services, admin accounts without two-step verification, and backups or databases left open to the internet by mistake.

## How much does a data breach cost?

IBM puts the global average cost of a breach at US$4.99 million in 2026, a record and 12% higher than the year before. It took an average of 247 days to find and contain a breach. Breaches that took more than 200 days cost US$5.65 million on average, against US$4.32 million for faster ones.

Customer personal data was involved in 52% of cases. For a small business those dollar figures may feel remote. The costs that hit closer to home don’t show up in the accounts: customers scammed in your name, staff time spent answering complaints, and trust that takes a long time to win back.

## What does Indonesia’s data protection law require?

Law No. 27 of 2022 on Personal Data Protection (UU PDP) has been fully in force since 17 October 2024. Its implementing rule, Government Regulation (PP) 33 of 2026, was issued on 16 July 2026 and takes effect on **16 January 2027**, this week.

Article 46 of the law requires the data controller, meaning the company or body that decides what the data is used for, to:

1. Give written notice **within 3 × 24 hours** to the people whose data it is and to the personal data protection authority.
2. State in that notice, at a minimum, what personal data was exposed, when and how, and what it has done to handle the incident and recover.
3. In certain cases, inform the public about the failure.

{{figure src="@media:kb-72jam" alt="Timeline from hour 0 to hour 72 with a red warning mark at the start and a green envelope icon at the end" caption="From the moment a breach is known, there are only 3 × 24 hours to notify the people affected and the authority." credit="Illustration: diPantau"}}

Under Article 57, breaches of the law can lead to administrative sanctions: a written warning, a temporary halt to processing, deletion of data, or a fine of up to 2% of annual revenue related to the violation. PwC Indonesia notes the dedicated data protection authority hadn’t yet been set up when it wrote its summary of PP 33/2026, but the obligations in the law itself have applied since October 2024.

Seventy-two hours is not long. A company that finds out it was breached from a social media post has already lost much of that time. Spotting trouble early matters as much as preventing it.

*This article isn’t legal advice. For a specific case, talk to a lawyer who knows the PDP law.*

## What should a company do after a data breach?

This sequence helps a team avoid panic:

1. **Stop the access.** Revoke API keys, change passwords on the accounts involved, cut off any suspect vendor access and close the gap you found.
2. **Preserve evidence.** Don’t wipe logs or affected servers. Copy access logs, note the times and record what the team saw.
3. **Map the impact.** Which data, whose, how much and since when. That’s exactly what Article 46 says the notice must contain.
4. **Notify within 3 × 24 hours.** Send written notice to the people affected and the relevant authority. For cyber incidents, coordinate with BSSN as well.
5. **Give customers clear steps.** What leaked, what the risks are and what to do, such as changing passwords and being wary of messages in the company’s name.
6. **Prepare for follow-up scams.** Fraudsters often use leaked data to send fake messages from your brand. Publish your official channels and how to tell a genuine message from a fake.
7. **Write a post-incident report.** What caused it, what was fixed and what will be done differently.

## How do you prevent a data breach?

No system is bulletproof, but most breaches can be made much harder with consistent basics.

| Step | Why it matters |
| --- | --- |
| Two-step verification (MFA) on email, hosting, admin panels and cloud | A password stolen by phishing isn’t enough to log in |
| A unique password for every account, kept in a password manager | A breach at one service doesn’t spread to others |
| Least-privilege access, removed when staff or vendors leave | Fewer accounts with access means fewer ways in |
| Encrypt sensitive data and backups | Stolen data can’t be read straight away |
| Keep only the data you need, delete the rest | Data you don’t hold can’t leak |
| Update your CMS, plugins and servers regularly | Old vulnerabilities are the cheapest way in for attackers |
| Train staff to spot phishing | Phishing is the most common entry point |
| Monitor websites and systems from outside | A sudden outage or changed page content can be an early sign of an attack |

### Where does website monitoring fit?

To be clear: an uptime monitor such as diPantau doesn’t detect stolen data. But many attacks leave visible traces. Ransomware makes a website or app suddenly unreachable. Attackers who get into a CMS sometimes swap page content or inject online gambling pages.

diPantau loads your website from Jakarta every five minutes on the Free plan and every minute on Basic and Business, and alerts you by email, Telegram or WhatsApp (from Basic) when it stops answering. The Business plan can also check for specific words on the page, so you hear about it if the content changes or the site is defaced. The sooner you know something is wrong, the more of those 72 hours you have left.

:::note
Need help hardening servers, tidying up access or recovering after an incident? [Krona](https://www.krona.co.id/services/), diPantau’s sister company, handles website development and managed services.
:::

## What should you do if your data was leaked?

For individuals, the advice from BSSN and Astro lines up:

- Change passwords on important accounts, especially any you use in more than one place.
- Use a different password for each account and consider a password manager.
- Turn on two-step verification for email, social media and financial services.
- Never give your password, PIN or OTP code to anyone, including people claiming to be from a company or government agency.
- Don’t open links or attachments from senders you don’t know.
- Avoid bots or “data check” services that offer to buy or sell personal data.

For the bigger picture, read our round-up of [cyberattacks in Indonesia in 2026](/insight/serangan-siber-indonesia-2026?lang=en).

## Frequently asked questions

### What does data breach mean?

A data breach is the exposure of personal or confidential data to someone who isn’t authorised, for example through hacking, misconfiguration or negligence. Indonesia’s PDP law calls it a “personal data protection failure”.

### How quickly must a data breach be reported in Indonesia?

Article 46 of the PDP law requires the data controller to notify the people affected and the personal data protection authority in writing within 3 × 24 hours.

### What are the penalties for a company that suffers a breach?

Article 57 of the PDP law sets out administrative sanctions, from a written warning up to a fine of 2% of annual revenue related to the violation. The law also contains criminal provisions for certain acts.

### When does PP 33 of 2026 on personal data protection take effect?

PP 33/2026 was issued on 16 July 2026 and takes effect on 16 January 2027, after a six-month transition period.

### Is recirculated old data still dangerous?

Yes. BSSN stresses that data from old leaks can still be misused, for example in scams that get the victim’s name and phone number exactly right.

Sources: [CNBC Indonesia: Astro breach](https://www.cnbcindonesia.com/tech/20261231084601-37-798624/astro-dibobol-nama-dan-alamat-pengguna-hingga-saldo-bocor) · [Antara: BSSN on circulating data](https://www.antaranews.com/berita/5771816/bssn-sebut-data-pribadi-yang-beredar-kebocoran-lama-tetap-ditelusuri) · [Bisnis.com: ransomware at Biznet Gio Cloud](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [Article 46, Law 27/2022](https://pasal.id/peraturan/uu/uu-no-27-tahun-2022/pasal-46) · [Hukumonline: PDP obligations and sanctions](https://www.hukumonline.com/klinik/a/kewajiban-penting-dalam-uu-pdp-dan-sanksinya-jika-melanggar-lt633abd26570aa) · [detikInet: PDP law fully in force](https://inet.detik.com/law-and-policy/d-7597590/uu-pdp-sudah-berlaku-ini-dampak-pelanggar-kebocoran-data) · [PwC Indonesia: GR 33/2026](https://www.pwc.com/id/en/pwc-publications/services-publications/digital-publications/government-regulation-33-2026-personal-data-protection.html) · [IBM: Cost of a Data Breach 2026](https://newsroom.ibm.com/2026-07-29-ibm-study-one-in-four-malicious-breaches-are-ai-enabled,-costing-companies-6-million-on-average) · [eSecurity Planet: key findings of IBM’s 2026 report](https://www.esecurityplanet.com/cybersecurity/ibm-2026-cost-of-a-data-breach-report-key-findings/)
