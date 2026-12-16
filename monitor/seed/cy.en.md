In October 2026 a senior Japanese politician said his country was in *"a state of emergency in cyber space"*. A month later in Jakarta, Indonesia's Ministry of Communication and Digital Affairs (Komdigi) sent three urgent advisory letters to government bodies after the national cyber agency, BSSN, issued a security warning. Two countries, two months, one pattern: attacks are getting faster and more automated, and they target anything connected to the internet, ordinary business websites included.

This article sums up what happened in Japan and Indonesia in 2026, what the two have in common, and the concrete steps a website owner can take.

{{img:cy-tokyo}}

## Japan: from data leaks to a "cyber emergency"

Japan was long thought to be shielded by its "language barrier". 2026 showed that idea is out of date. Japan's National Police Agency logged **123 ransomware incidents in the first half of 2026**, the highest for any six-month period since it began tracking ([Insurance Journal](https://www.insurancejournal.com/news/international/2026/09/11/884766.htm)). Forescout found Japan had climbed to the 14th most targeted country for ransomware groups in January to April 2026, up from 28th two years earlier ([Forescout](https://www.forescout.com/blog/japans-2026-cyber-threat-landscape-risks-threats-and-guidance/)).

The peak came in the third quarter and October. Recorded Future's Insikt Group listed a run of major incidents ([Recorded Future](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)):

- **EPARK** (July): a reservation platform, roughly 33 million records leaked.
- **Times Car** (September): about 6.6 million car-sharing accounts affected.
- **IDC Frontier** (7 October): ransomware at a SoftBank cloud subsidiary that disrupted **495 companies and local governments**.
- **Sourcenext** (13 October): abuse of a member-information API that reached about 22.5 million customer records.

The IDC Frontier attack shows supply-chain risk in action. Nissui Logistics' system stopped at 17 sites and Ibaraki Prefecture's websites went offline ([The Next Web](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)). Those organisations were not attacked directly; their cloud provider was.

### How Japan's government responded

Japan's Active Cyber Defense law took effect on 1 October 2026, making incident reporting mandatory for designated critical-infrastructure operators. JPCERT/CC flagged four techniques: exploiting unpatched or misconfigured systems, attacking APIs (sometimes with stolen credentials), abusing a critical flaw in Metabase, and planting web shells on servers ([Recorded Future](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)).

Experts disagree on the role of AI. GMO Cybersecurity by Ierae reported that an AI penetration-testing tool was used against about 80 Japanese companies, while experts quoted by The Japan Times said there is no firm evidence AI guided the attacks ([The Next Web](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)). What everyone agrees on: launching an attack keeps getting cheaper.

## Indonesia: attacks nearly doubled

{{img:chart-cyber}}

In Indonesia the scale shows in the volume. AwanPintar.id's Digital Threat Report for the first half of 2026 counted **257.98 million cyberattacks** from January to June, up 93.33% on the same period of 2025, or about 16 attacks every second ([Fortune Indonesia](https://www.fortuneidn.com/tech/riset-serangan-siber-ke-ri-tembus-258-juta-naik-93-dalam-6-bulan-00-4pj81-66kn5y)). The most common type was attempts to gain administrator access, meaning taking over systems rather than just looking around.

Ransomware rose sharply too. Security firm Cyble recorded **56 ransomware attacks** on Indonesian organisations from 1 January to 23 November 2026, up from 30 in 2025 and 16 in 2024 ([Bisnis.com](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026)). Government and law enforcement were hit most often, followed by financial services and energy. Cyble also found hacktivist defacement, DDoS and data leaks affecting more than 1,900 Indonesian domains ([Katadata](https://katadata.co.id/amp/digital/teknologi/6b0d0f6fb9321/serangan-hacker-ransomware-ke-ri-melonjak-pemerintah-dan-bank-jadi-sasaran)).

### November 2026: warnings from BSSN and Komdigi

{{img:cy-jakarta}}

On 8 November 2026 BSSN issued a Security Advisory, and the next day Komdigi sent three advisory letters to users of the National Data Centre, government domain administrators and all public electronic system operators ([Katadata](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah); [Komdigi press release](https://infopublik.id/kategori/siaran-pers/996648/siaran-pers-waspada-ancaman-serangan-siber-kemkomdigi-perkuat-kesiapsiagaan-layanan-digital-pemerintah)). They asked for stronger administrator authentication, software updates, better DDoS protection, closer network monitoring, and working backups and service-recovery plans.

Around the same time, the FortiGuard Labs dashboard showed about 2.2 million attack attempts on Indonesia in 24 hours, the highest in Southeast Asia, with the financial sector the main target. BSSN stressed that the threats circulating on social media had not been verified, but still asked everyone to stay alert.

One more finding stands out. A Vaksincom scan as of 23 October 2026 found that 96.7% of the readable PHP versions on *.go.id* websites no longer received official security updates ([Katadata](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah)). The same problem is very likely on business websites that haven't been updated in a while.

## The common thread: your website is both front door and target

Draw a line from Tokyo to Jakarta and the pattern is similar:

1. **Internet-facing systems are hit first.** Websites, admin panels, VPNs and APIs are favourite entry points.
2. **Outdated software opens the door.** Flaws that have been public for months are still exploited because many owners haven't patched them.
3. **Third parties decide your fate too.** When a cloud or hosting provider is attacked, your website can go down without being touched.
4. **The damage often shows up as downtime.** DDoS makes a website unreachable; defacement changes how it looks or injects content. BSSN's 2024 Cyber Security Report counted 4,071 of 5,780 suspected web defacement cases as online-gambling content injections ([GoodStats, citing BSSN](https://data.goodstats.id/statistic/iklan-judi-online-ramai-masuk-situs-pemerintahan-ini-datanya-q4F5z)).

## A checklist for website owners

You don't need a bank-sized security team to close most of the gaps. Start here:

- **Update everything regularly:** your CMS (WordPress, for example), plugins, themes, PHP and hosting panel. Remove plugins you don't use.
- **Turn on multi-factor authentication (MFA)** for website admin, hosting, domain and email accounts.
- **Automate backups and test restoring them.** A backup you've never restored may not work.
- **Add a protective layer** such as a CDN or web application firewall to absorb DDoS and common attacks.
- **Monitor your website from the outside, every minute.** Know straight away if it can't be reached, if the SSL certificate is about to expire, or if page content changes without your say-so.
- **Prepare emergency contacts:** who to call in your team and at your hosting provider, and how you'll update customers.

## Why content checks matter for catching defacement

A defaced website often stays "up", because the server still answers normally. A basic check that only asks whether the site loads won't catch it. That's where keyword checks help: the monitor confirms a specific piece of text (your brand name, say) is still on the page, and alerts you if it disappears or changes.

[diPantau.com](/signup?lang=en) checks your website as often as every minute from outside your network, reminds you before your SSL certificate expires and, on the Business plan, checks for keywords on the page. Alerts go out by WhatsApp, Telegram or email, so you can act before customers or search engines notice.

## Frequently asked questions

**How many cyberattacks hit Indonesia in 2026?**
AwanPintar.id counted 257.98 million attacks in the first half of 2026, up 93.33% on the first half of 2025. Separately, BSSN recorded more than 3.3 billion traffic anomalies in 2026, though an anomaly is not necessarily a successful attack.

**Why did Japan declare a "cyber emergency" in October 2026?**
Because of a string of attacks, including ransomware against cloud provider IDC Frontier that disrupted 495 companies and local governments, and data leaks affecting millions of customers at several large companies.

**Are small business websites targets too?**
Yes. Most attacks are automated and scan the whole internet for outdated software or weak passwords, regardless of the size of the business.

**What are the signs of a defaced website?**
The design changes, unfamiliar content such as gambling ads appears, or visitors are redirected to another site. Keyword monitoring helps catch it automatically.

## Sources

- Recorded Future (Insikt Group), "Behind Japan's Warnings of a Cyber Crisis", 22 October 2026. [Link](https://www.recordedfuture.com/blog/japan-cyber-crisis-warnings)
- The Next Web, "Japan steps up cyber warnings as data leaks hit millions of customers", 12 October 2026. [Link](https://thenextweb.com/news/japan-cyberattacks-warning-data-leaks)
- Insurance Journal, on Japan's record ransomware count in H1 2026, 11 September 2026. [Link](https://www.insurancejournal.com/news/international/2026/09/11/884766.htm)
- Forescout, "Japan's 2026 Cyber Threat Landscape". [Link](https://www.forescout.com/blog/japans-2026-cyber-threat-landscape-risks-threats-and-guidance/)
- Fortune Indonesia, on AwanPintar.id's H1 2026 Digital Threat Report, 19 August 2026. [Link](https://www.fortuneidn.com/tech/riset-serangan-siber-ke-ri-tembus-258-juta-naik-93-dalam-6-bulan-00-4pj81-66kn5y)
- Bisnis.com, on Cyble's Indonesia ransomware data, 27 November 2026. [Link](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026)
- Katadata, on Indonesia's ransomware surge, 30 November 2026. [Link](https://katadata.co.id/amp/digital/teknologi/6b0d0f6fb9321/serangan-hacker-ransomware-ke-ri-melonjak-pemerintah-dan-bank-jadi-sasaran)
- Katadata, on Komdigi's three advisory letters, 10 November 2026. [Link](https://katadata.co.id/digital/teknologi/6af3052abb008/komdigi-terbitkan-tiga-surat-imbauan-antisipasi-serangan-hacker-ke-pemerintah)
- InfoPublik, Komdigi press release, 10 November 2026. [Link](https://infopublik.id/kategori/siaran-pers/996648/siaran-pers-waspada-ancaman-serangan-siber-kemkomdigi-perkuat-kesiapsiagaan-layanan-digital-pemerintah)
- GoodStats, online-gambling defacement data from BSSN's 2024 Cyber Security Report. [Link](https://data.goodstats.id/statistic/iklan-judi-online-ramai-masuk-situs-pemerintahan-ini-datanya-q4F5z)

*Photos: Mika Baumeister, Louie Martinez and Eko Herwantoro on Unsplash (Unsplash License). Chart: diPantau.com.*
