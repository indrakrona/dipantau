Ransomware is malware that locks or encrypts a victim’s data and systems, then demands a ransom to restore access. Modern ransomware groups also steal data before encrypting it and threaten to leak it if the ransom isn’t paid. Attacks in Indonesia are rising fast: Cyble counted 56 ransomware attacks on Indonesian organisations from 1 January to 23 November 2026, up from 30 in all of 2025 and 16 in 2024.

## How does ransomware work?

A ransomware attack rarely happens in one step. The usual pattern:

1. **Get in:** through a phishing email, a leaked password, weak remote access (RDP or VPN), or an unpatched software flaw.
2. **Spread:** the attacker moves to other servers and hunts for admin accounts, often for days without being noticed.
3. **Steal data:** important files are copied out as leverage.
4. **Kill the backups:** network-connected backups are deleted or encrypted too.
5. **Lock and extort:** data is encrypted, services stop, and a ransom note appears.

{{youtube id="eizn9TC68E8" title="Protecting Yourself from Ransomware" credit="Video: IBM Technology / YouTube" link="https://www.youtube.com/@IBMTechnology"}}

## Lessons from the attack on Biznet Gio Cloud

The most talked-about recent case hit a local cloud provider. Biznet Gio Cloud’s technical team first detected suspicious activity on its Object Storage infrastructure at 06:45 WIB on Monday 14 December 2026, and an hour later disruption appeared on GIO Enterprise Cloud. The initial investigation pointed to ransomware.

To contain it, Biznet Gio restricted international traffic and isolated the affected infrastructure. The company acknowledged that some customer data may have been lost, brought in Cisometric for a forensic investigation, and promised customers compensation. Its NEO Lite service was only partly restored at 18:05 WIB on 16 December 2026, more than two days after the first disruption.

Lessons for anyone running a website or app:

- **Infrastructure providers get hit too.** An attack on one layer, here object storage, can spread to the services that depend on it.
- **Keep backups separate.** Backups with the same provider and on the same network are at risk too. Keep a copy elsewhere and test restoring it.
- **Recovery can take days.** Plan what happens to your business if the site is down for 48 hours.
- **You need to know first.** A site you monitor yourself tells you about an outage within minutes, instead of your buyers telling you.

## Should you pay the ransom?

Paying doesn’t guarantee you get the data back or that it won’t be leaked, and it funds the next attack. In IBM and the Ponemon Institute’s 2025 Cost of a Data Breach report, 63% of organisations hit by ransomware refused to pay, up from 59% the year before. Law enforcement is also more active: in December 2026 police seized more than 300 servers and domains and about €3 million in an operation against the Akira ransomware group.

## How to prevent and prepare for ransomware

| Step | What to do |
| --- | --- |
| Patch | Update the CMS, plugins, servers and VPNs quickly, especially flaws being exploited |
| Lock down access | Two-step verification for email, hosting panels and remote access |
| 3-2-1 backups | Three copies, two media, one offsite and disconnected |
| Test restores | Practise restoring regularly, not just making backups |
| Limit privileges | Admin accounts only for people who need them |
| Train the team | Recognise phishing, ransomware’s most common way in |
| Monitor 24/7 | Know when the site goes down, changes, or has certificate trouble |

Monitoring doesn’t stop an attack, but it decides how fast you react. diPantau checks your website and apps every minute and alerts your team on WhatsApp, Telegram or email the moment something stops answering. Keyword checks catch pages that suddenly change or get defaced, and the incident history helps you report to management or your insurer.

:::note
Need help restoring or hardening a website after an incident? [Krona](https://www.krona.co.id/services/), diPantau’s sister company, handles web development and managed services.
:::

## Frequently asked questions

### Is ransomware a virus?

Ransomware is malware, the family of harmful software that also includes viruses. What sets it apart is the goal: lock the data and extort the victim.

### What are well-known examples of ransomware?

WannaCry spread to hundreds of thousands of computers worldwide in 2017. More recently, groups such as LockBit and RansomHouse have appeared in threat data on Indonesia from BSSN and Cyble.

### How can I tell a website has been hit by ransomware?

The site suddenly becomes unreachable or shows errors, files are renamed with strange extensions, a ransom note appears on the server, or the hosting panel won’t open. Uptime monitoring tells you within minutes.

### Can data be recovered without paying?

Yes, if you have separate, tested backups. For some older strains, free decryption tools are available on the No More Ransom site.

Sources: [Bisnis.com: Biznet Gio Cloud hit by ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [Bisnis.com: compensation pledge](https://teknologi.bisnis.com/read/20261216/101/2029938/biznet-gio-cloud-janjikan-kompensasi-usai-layanan-lumpuh-akibat-ransomware) · [detikInet: recovery status](https://inet.detik.com/security/d-8801640/neo-lite-biznet-gio-mulai-pulih-usai-ransomware-ini-status-layanan-lain) · [CXO Digital Pulse: customer data](https://www.cxodigitalpulse.com/biznet-gio-cloud-ransomware-attack-exposes-vulnerabilities-in-cloud-resilience-and-business-continuity/) · [Bisnis.com: Cyble data](https://teknologi.bisnis.com/read/20261127/84/2024991/sektor-pemerintahan-paling-sering-terima-serangan-ransomware-november-2026) · [IBM: What is ransomware?](https://www.ibm.com/think/topics/ransomware) · [The Hacker News: Akira takedown](https://thehackernews.com/search/label/ransomware) · [Bisnis.com: BSSN data](https://teknologi.bisnis.com/read/20261111/84/2020282/bssn-serangan-siber-ke-sektor-ketenagalistrikan-sasar-aktivitas-operasional/2) · [Fortune IDN: Cyble data](https://www.fortuneidn.com/tech/56-serangan-ransomware-di-indonesia-00-5mjpg-0rm7x0) · [No More Ransom](https://www.nomoreransom.org/)
