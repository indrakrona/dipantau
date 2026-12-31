Website monitoring is the automatic, regular checking of a website, usually every one to five minutes, to make sure it loads, responds quickly and shows the right content. When something goes wrong, the system alerts you straight away by email, Telegram or WhatsApp, so you find out before your customers start complaining.

{{figure src="@media:mw-cover" alt="Illustration of a dashboard card with three rows of green check dots, one row with two red dots, and a green tick" caption="Each dot is one check. Website monitoring tells you the moment a red dot appears." credit="Illustration: diPantau"}}

## What is website monitoring?

Website monitoring means keeping a constant eye on a website’s health with an automated tool. The tool visits your site from outside, like an ordinary visitor, and records whether the page loaded, how long it took and whether anything changed.

Google’s *Site Reliability Engineering* book distinguishes two approaches:

- **Black-box monitoring** tests what users see. It answers “what’s broken right now”, such as a site that won’t load or returns a 500 error.
- **White-box monitoring** reads metrics and logs from inside the server or application. It helps answer “why is it broken” and can catch problems on the way, like a disk that’s nearly full.

For most business owners, outside-in monitoring is the most important first step, because that’s what customers experience. Inside-out monitoring is usually a job for the technical team or the hosting provider.

## Why should business owners monitor their website?

Because problems can come from anywhere, and without monitoring you’re usually the last to know. Two incidents in December 2026 show how:

1. **An outage at the hosting provider.** On 14 December 2026, Biznet Gio detected suspicious activity at 06:45 WIB that was later suspected to be ransomware. Many cloud and hosting services were disrupted, including parts of its web hosting. Site owners who hadn’t changed anything were hit too.
2. **An outage felt only in Indonesia.** On 21 December 2026, Google services such as Search and Gmail were hard to reach in Indonesia from about 15:30 to 18:00 WIB. Uzone.id reported that some users could get through over a VPN to another country. A check run from abroad might have shown everything as normal.

Short outages are common, too. Cloudflare found that 96% of DDoS attacks in Q3 2026 ended in under 10 minutes. A blip that brief is easy to miss if you only check by hand now and then, yet every customer who arrives during those minutes sees an error page. See also [12 common causes of website downtime](/insight/penyebab-website-down?lang=en).

## What should you monitor on a website?

A site can be “up” and still be broken, so it pays to watch several layers at once.

{{figure src="@media:mw-lapisan" alt="Five icon cards in a row: a globe, a clock, a padlock, a calendar and a document page, each with a green dot" caption="Five things to monitor: availability, speed, SSL certificate, domain expiry and page content." credit="Illustration: diPantau"}}

| What to monitor | Question it answers | Warning signs |
| --- | --- | --- |
| Availability (uptime) | Does the page load and return a 200 status? | 5xx errors, timeouts, refused connections |
| Response time | How long does the server take to answer? | Response time far above normal |
| SSL certificate | When does the HTTPS certificate expire? | Fewer than 14 days left, or already expired |
| Domain expiry | When must the domain be renewed? | An expired payment card, renewal emails nobody reads |
| Page content | Does the page still show the right content? | Key words missing, gambling spam or a hacker’s message appearing |
| Server resources | Are CPU, memory and disk holding up? | Disk nearly full, memory exhausted |

The first three can be monitored from outside with no server access. Content monitoring also works from outside, by looking for specific words on the page. Server resources need an agent or metrics from your hosting.

For technical teams, Google SRE sums up four golden signals worth watching on any user-facing service: **latency** (time to serve a request), **traffic** (how much demand there is), **errors** (failed requests, including ones that return a 200 but the wrong content) and **saturation** (how “full” the most constrained resource is).

## How does uptime monitoring work?

The general flow looks like this:

1. **The tool requests your URL** from servers outside your network, at a fixed interval.
2. **It records the result:** the HTTP status code, response time and, if configured, whether certain words appear on the page.
3. **It confirms a failure.** A good tool checks again before declaring a site down, so a momentary network glitch doesn’t set off a false alarm.
4. **It sends alerts** to the channels you chose, sometimes in stages: the longer the site stays down, the more channels and people get notified.
5. **It sends a recovery alert** when the site is back, with how long the outage lasted.
6. **It builds reports:** uptime percentage, number of incidents and average response time for each period.

As an example, diPantau’s current standard timing shows an outage on the dashboard at once, then sends a Telegram message after 1 minute, an email after 3 minutes and a WhatsApp message after 5 minutes of downtime. Very short blips are logged on the dashboard without waking the whole team. Business plan customers can set those minutes themselves.

## How often should a website be checked?

The check interval decides which outages you see. With five-minute checks, a three-minute outage can fall between two checks and never be recorded. Our [UptimeRobot alternatives](/insight/alternatif-uptimerobot?lang=en) article explains this in detail.

| Type of website | Suggested interval | Why |
| --- | --- | --- |
| Online shop, payments, bookings | 1 minute | Every minute down is lost transactions |
| Company site with a lead form | 1 minute | Ads keep running and leads are wasted while it’s down |
| Customer-facing app or API | 1 minute | Customers feel the outage straight away |
| Blog, portfolio, information site | 5 minutes | Short blips have little impact |

## Where should alerts go?

An alert only helps if someone reads it. A few practical rules:

- **Send alerts to the app your team actually opens.** For many Indonesian businesses that’s WhatsApp or Telegram, not email.
- **Name who’s responsible.** One clear owner beats a 30-person group where everyone waits for someone else.
- **Use escalation.** Alert the engineer first, then a manager if the outage drags on.
- **Avoid alert fatigue.** Frequent false alarms teach people to ignore the real ones. Choose a tool that confirms failures before alerting.

The business case for fast alerts is covered in [why business websites need an alerting system](/insight/pentingnya-notifikasi-uptime-website?lang=en).

## How do you get started with website monitoring?

These seven steps are enough to get going in an afternoon:

1. **List every important URL:** the home page, checkout or booking page, login page and any API.
2. **Choose a monitoring tool** that checks from close to your customers. If they’re in Indonesia, checks from Indonesia are more representative.
3. **Set the interval** using the table above.
4. **Set up alert channels and contacts**, then send a test alert to make sure it arrives.
5. **Turn on SSL expiry warnings** and note your domain renewal date. Our [SSL guide](/insight/ssl-adalah?lang=en) explains the basics.
6. **Add keyword checks** on key pages, such as a product name or the “Buy” button, to catch pages swapped out by attackers.
7. **Read the monthly report.** Look at response time trends and outage patterns, such as slowdowns at peak hours.

## Is there free website monitoring?

Yes. Many services have a free plan with limits on the number of sites or the interval. diPantau, for example, offers three plans for businesses in Indonesia, billed in Rupiah:

| Plan | Price | Websites | Interval | Alerts |
| --- | --- | --- | --- | --- |
| Free | Free, no time limit | 1 | 5 minutes | Email and Telegram |
| Basic | Rp50,000/month | 5 | 1 minute | Email, Telegram, WhatsApp |
| Business | Rp200,000/month | 25 | 1 minute | Email, Telegram, WhatsApp, 3 contacts, custom escalation, keyword checks |

Every plan monitors from Jakarta, records response time on each check and warns you 14 days before an SSL certificate expires. Uptime and speed reports can be downloaded for any period from a day to a year. Annual plans cost the price of 10 months. For teams using AI assistants, there’s an [MCP server](/mcp-server?lang=en) to check and manage monitoring from Claude or another AI agent.

You should know the limits as well: diPantau monitors web addresses (HTTP and HTTPS), doesn’t yet monitor ports, ping or server resources, and doesn’t offer a public status page yet.

## Frequently asked questions

### What does website monitoring mean?

Website monitoring is the automatic, regular checking of a website’s availability, speed, SSL certificate and content, with alerts when something goes wrong.

### What’s the difference between uptime monitoring and performance monitoring?

Uptime monitoring tells you whether the site loads. Performance monitoring tells you how fast it serves visitors. Watch both, because a very slow site feels just as bad as one that’s down.

### What is the ideal check interval?

One minute for sites that bring in sales or leads, five minutes for blogs and information sites.

### Can website monitoring detect a hack?

Partly. Keyword checks can catch pages that have been replaced or injected with gambling spam, and a site that suddenly goes down can be a sign of an attack. But uptime monitoring doesn’t replace malware scanning or a security audit.

### Do I need monitoring if my host guarantees 99.9% uptime?

Yes. A hosting guarantee usually covers only the provider’s servers and network, not your application, domain or SSL certificate. Outside-in monitoring shows what visitors actually experience.

Sources: [Google SRE Book: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) · [Bisnis.com: ransomware at Biznet Gio Cloud](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412) · [Bisnis.com: Komdigi on the 21 December Google outage](https://teknologi.bisnis.com/read/20261222/101/2031560/komdigi-buka-suara-soal-gangguan-layanan-google-senin-2112) · [Uzone.id: Google outage in Indonesia](https://uzone.id/google-sempat-down-search-hingga-gmail-tidak-bisa-diakses-di-ri) · [Cloudflare: DDoS Threat Report Q3 2026](https://blog.cloudflare.com/id-id/ddos-threat-report-2026-q3)
