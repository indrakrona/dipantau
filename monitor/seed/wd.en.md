Websites usually go down because of a server or hosting problem, the domain or DNS, an expired SSL certificate, a faulty code or plugin update, a traffic spike, a cyberattack or an outage at a third-party service. Fixing it starts with finding which layer failed, then working up from the bottom: domain, DNS, server, application and finally the services you depend on.

{{figure src="@media:wd-cover" alt="Illustration of a server rack with a red cross and a heartbeat line that turns into a flat red line" caption="Downtime rarely has a single cause. What matters is knowing fast, then finding the layer that failed." credit="Illustration: diPantau"}}

## What does “website down” mean?

A website is down when visitors can’t open it or the server sends an error page instead of the site. The symptoms vary: a page that never finishes loading, “This site can’t be reached”, a 500 or 503 error, a certificate warning, or a page that loads but is blank or has changed.

It can happen to anyone, including the biggest tech companies. On the afternoon of Monday, 21 December 2026, Google services such as Search, Gmail, Drive and Gemini were hard to reach for users in Indonesia. According to Bisnis.com, the disruption began around 15:30 WIB, Downdetector logged 1,098 reports for Google Search at about 16:26 WIB, and services were reported back to normal around 18:00 WIB. Indonesia’s Ministry of Communication and Digital Affairs said it was still looking into where the problem lay, and at the time of writing the cause had not been confirmed.

{{figure src="@media:wd-lapisan" alt="Six icons in a row: a globe for the domain, a signpost for DNS, a server, application code in red, a padlock for SSL and a traffic spike chart" caption="The layers every visit passes through: domain, DNS, server, application, SSL and traffic capacity. If any one fails, the site is down." credit="Illustration: diPantau"}}

## What causes a website to go down?

Here are the 12 most common causes, grouped from the bottom layer up.

| No | Cause | What you usually see | First step |
| --- | --- | --- | --- |
| 1 | Expired domain | A registrar parking page, or DNS not found | Check the expiry date and renew with your registrar |
| 2 | DNS problems | DNS_PROBE_FINISHED_NXDOMAIN, the site points to an old server | Check A/CNAME records and nameservers |
| 3 | Expired SSL certificate | “Your connection is not private”, NET::ERR_CERT_DATE_INVALID | Renew the certificate, check auto-renewal |
| 4 | Server resources exhausted | Slow, then 503 or 508, full disk | Check CPU, RAM, disk and your hosting plan’s limits |
| 5 | Hosting or cloud provider outage | Many sites on the same provider go down together | Check the provider’s status page and official channels |
| 6 | Code, plugin or theme update | 500 error or white screen right after an update | Roll back to the previous version |
| 7 | Database problems | “Error establishing a database connection” | Check the database service and connection limits |
| 8 | Traffic spike | Slow during a promotion, campaign or viral post | Turn on caching, add temporary capacity |
| 9 | DDoS attack | Traffic surge to one address, 503, timeouts | Turn on CDN protection, call your host |
| 10 | Hacking, malware, ransomware, defacement | Changed pages, redirects to gambling sites, locked files | Isolate the server, restore from a clean backup |
| 11 | Third-party service outage | The site loads but login, payment or maps fail | Check the provider’s status, prepare a fallback |
| 12 | Regional network disruption or blocking | Loads from abroad or on another network | Test from several networks and locations |

## Causes at the domain, DNS and SSL layer

### 1. Expired domain

A domain that isn’t renewed stops pointing to your server. It’s entirely preventable, yet it keeps happening because the reminder emails go to someone who has left the company, or the card on file has expired.

### 2. DNS problems

DNS turns a domain name into a server’s IP address. One wrong or empty record can make a site impossible to find. The impact can be enormous: on 19–20 October 2025, a major AWS outage in us-east-1 was triggered by a race condition in DynamoDB’s DNS management system that left an empty DNS record for the service’s endpoint. Some customers were affected for up to 15 hours.

### 3. Expired SSL certificate

The server is running, but browsers refuse to open the page because the certificate is past its date. The risk is growing as certificate lifetimes shrink: Let’s Encrypt certificates will last 64 days from 10 February 2027. Our article [what is SSL](/insight/ssl-adalah?lang=en) covers it in full.

## Causes at the server and hosting layer

### 4. Server resources exhausted

Hosting plans have limits on CPU, RAM, processes and disk space. Once any of them runs out, the server starts turning requests away. A disk filled up by piling log files or backups is a classic that’s often only noticed once the site is already down.

### 5. Hosting or cloud provider outage

Sometimes the problem isn’t your server but your provider. On 14 December 2026, Biznet Gio Cloud detected suspicious activity on its Object Storage infrastructure, later indicated to be a ransomware attack. Its NEO Lite service only partly recovered on 16 December, more than two days later. Read the full story in our article on [ransomware](/insight/ransomware-adalah?lang=en).

At global scale, Microsoft’s outage on 12 November 2026 left Outlook unusable for almost 24 hours, as covered in [lessons from Microsoft’s 2026 outages](/insight/gangguan-microsoft-2026-dampak-bisnis?lang=en).

## Causes at the application layer

### 6. Code, plugin or theme updates

A WordPress plugin update, a new theme or an untested code release is one of the most common causes. The pattern is easy to spot: the site dies right after a change. So log every change and keep a quick way to roll back.

### 7. Database problems

Dynamic sites depend on a database. If the database service stops, runs out of connections or has corrupted tables, pages can’t be built. In WordPress the symptom is “Error establishing a database connection”.

### 8. Traffic spikes

A big promotion, a newly launched ad or a viral post can bring far more visitors than the server can handle. It’s a “good” problem, but it still hurts because it hits exactly when the most prospects show up.

## Causes from cyberattacks

### 9. DDoS attacks

A DDoS attack floods a server with fake traffic from many devices. According to Cloudflare, Indonesia was the third most attacked location in Q3 2026, and 96% of attacks ended in under 10 minutes. Signs and mitigation are covered in our article on [DDoS attacks](/insight/serangan-ddos?lang=en).

### 10. Hacking, malware, ransomware and defacement

Attackers can replace your pages (defacement), inject redirects to online gambling sites or lock files with ransomware. This kind of incident is dangerous because it doesn’t always take the site fully offline: the server answers normally, but the content is no longer yours.

## Causes outside your website

### 11. Third-party service outages

Modern websites rely on many other services: CDNs, payment gateways, login providers, maps and more. On 18 November 2025, Cloudflare’s network began failing to deliver traffic at 11:20 UTC. The cause wasn’t an attack but a database permissions change that doubled the size of a Bot Management configuration file. Core traffic was flowing normally again by about 14:30 UTC, and all systems were back at 17:06 UTC. Thousands of sites with perfectly healthy servers went dark with it.

### 12. Regional network disruption or blocking

Some disruptions are only felt in one country or on one network. When Google services were hard to reach on 21 December 2026, Uzone.id reported that only users in Indonesia were affected, and some got access back by using a VPN to another country. That’s why it matters where your site is checked from: inside Indonesia, where most of your customers are.

## How do you fix a website that’s down?

Follow this order so you aren’t guessing:

1. **Confirm it’s down for everyone.** Open it from another network and use a checker. Our guide on [how to check if a website is down](/insight/cara-cek-website-down?lang=en) has the details.
2. **Write down the symptoms.** Error codes, browser messages and the start time help your developers or host enormously.
3. **Ask what changed last.** A plugin update, code release, DNS change or server move. If there was one, roll it back first.
4. **Check the bottom layers.** Domain expiry, DNS records, then the SSL certificate.
5. **Check the server.** Web and database services, CPU, RAM and disk usage, and the error logs.
6. **Check your providers.** Status pages for your host, CDN and any third-party services you use.
7. **Tell your customers** on social media or WhatsApp Business if the outage lasts more than a few minutes.
8. **Once it’s back, write an incident note.** What caused it, how long it lasted and what you changed so it doesn’t happen again.

:::note
Ads keep running while a site is down, so budget goes to an error page. [Pakar Iklan](https://pakariklan.com/wawasan/), diPantau’s sister company, writes about managing campaigns and landing pages so spend isn’t wasted.
:::

## How do you prevent website downtime?

No site has 100% uptime, but most of the causes above can be prevented or shortened:

- **Auto-renew domains and SSL**, and make sure reminder emails go to a team address, not a personal one.
- **Test updates on staging** before they reach the live site, and keep a way to roll back.
- **Watch server resources** and clear out old logs and backups regularly.
- **Use a CDN and caching** to absorb traffic spikes and DDoS attacks.
- **Keep separate backups** and test restoring them.
- **Monitor from outside, every minute.** Everything above lowers the odds of an outage, but only monitoring tells you when one happens anyway.

diPantau loads your site from Jakarta every minute on Basic and Business, or every five minutes on Free. HTTP errors, timeouts and invalid certificates are recorded as incidents straight away and sent by email, Telegram or WhatsApp. Certificates close to expiry get a warning 14 days ahead. On Business, keyword checks catch pages that change or get defaced even when the server answers normally. Every incident is kept with its duration, so you can see patterns over time. Compare plans on the [pricing page](/?lang=en#pricing).

## Frequently asked questions

### Why is my website suddenly unreachable?

The most common causes are a server or hosting problem, an expired domain or SSL certificate, and a faulty code or plugin update. If the site died right after a change, that change is the prime suspect.

### How can I tell whether the problem is the website or my network?

Open the site from another network, such as mobile data, or use a website checker. If it loads fine elsewhere, the problem is your network or device.

### What does a 503 Service Unavailable error mean?

The server can’t handle requests right now, usually because it’s overloaded, under maintenance or under attack. A 500 error, by contrast, usually comes from the application code.

### How much downtime is acceptable?

It depends on the business. 99.9% uptime means about 43 minutes of downtime a month. For an online shop, even a few minutes at peak time means lost orders.

### Does expensive hosting guarantee my site never goes down?

No. Better hosting lowers the risk at the server layer, but domains, DNS, SSL, code and third-party services can still fail. That’s why you still need monitoring.

Sources: [Bisnis.com: Komdigi on the 21 December Google outage](https://teknologi.bisnis.com/read/20261222/101/2031560/komdigi-buka-suara-soal-gangguan-layanan-google-senin-2112) · [CNN Indonesia: Google Search and Gmail down](https://www.cnnindonesia.com/teknologi/20261222142055-185-1441849/google-search-hingga-gmail-sempat-down-ini-kata-komdigi) · [Uzone.id: Google outage in Indonesia](https://uzone.id/google-sempat-down-search-hingga-gmail-tidak-bisa-diakses-di-ri) · [Cloudflare: 18 November 2025 outage](https://blog.cloudflare.com/18-november-2025-outage/) · [InfoQ: AWS DynamoDB postmortem](https://www.infoq.com/news/2025/11/aws-dynamodb-outage-postmortem) · [Bisnis.com: Biznet Gio Cloud ransomware](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [detikInet: Biznet Gio recovery status](https://inet.detik.com/security/d-8801640/neo-lite-biznet-gio-mulai-pulih-usai-ransomware-ini-status-layanan-lain) · [Cloudflare: DDoS threat report Q3 2026](https://blog.cloudflare.com/id-id/ddos-threat-report-2026-q3)
