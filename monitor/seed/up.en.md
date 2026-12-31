Uptime is the percentage of time a website or service is reachable and working normally over a given period. 99.9% uptime allows roughly 43 minutes of downtime in a 30-day month, or 8 hours 46 minutes a year. Providers usually promise that figure in an SLA, a service level agreement with their customers.

{{figure src="@media:up-cover" alt="Illustration of an almost complete green percentage ring with a small red slice and a heartbeat line in the middle" caption="That small red slice is the downtime budget. At 99.9%, it’s about 43 minutes a month." credit="Illustration: diPantau"}}

## What are uptime and downtime?

**Uptime** is the time a website can be opened and works. **Downtime** is the opposite: time when the site can’t be reached, returns errors or is too slow to use. Both are usually given as percentages, so 99.9% uptime means 0.1% downtime.

The numbers look tiny, but one more digit after the decimal point makes a big difference in hours. We cover the business impact of downtime in [why business websites need an alerting system](/insight/pentingnya-notifikasi-uptime-website?lang=en).

## How much downtime does 99.9% allow?

The table below works out the downtime budget for each uptime level, counting a month as 30 days (43,200 minutes) and a year as 365 days (525,600 minutes).

| Uptime | Per day | Per week | Per month | Per year |
| --- | --- | --- | --- | --- |
| 99% | 14 min 24 s | 1 h 41 min | 7 h 12 min | 3 days 15 h 36 min |
| 99.5% | 7 min 12 s | 50 min 24 s | 3 h 36 min | 1 day 19 h 48 min |
| 99.9% | 1 min 26 s | 10 min 5 s | 43 min 12 s | 8 h 46 min |
| 99.95% | 43 s | 5 min 2 s | 21 min 36 s | 4 h 23 min |
| 99.99% | 8.6 s | 1 min | 4 min 19 s | 52 min 34 s |
| 99.999% | 0.9 s | 6 s | 26 s | 5 min 15 s |

{{figure src="@media:up-batas-en" alt="Red bar chart getting shorter: 432, 216, 43.2, 21.6 and 4.32 minutes for 99, 99.5, 99.9, 99.95 and 99.99 percent uptime" caption="Monthly downtime budget (30 days) in minutes for each uptime level." credit="Illustration: diPantau"}}

Engineers call 99.9% “three nines” and 99.99% “four nines”. Each extra nine cuts the downtime budget tenfold, and the cost of getting there usually rises much faster than that.

## How do you calculate uptime?

The basic formula:

**Uptime (%) = (total time − downtime) ÷ total time × 100**

Example: in a 30-day month (43,200 minutes), a site was down for 90 minutes in total across two outages.

1. Time running normally: 43,200 − 90 = 43,110 minutes.
2. Uptime: 43,110 ÷ 43,200 × 100 = **99.79%**.
3. Against a 99.9% target (a 43-minute budget), that month overshot by more than double.

### Calculating uptime from monitoring checks

Monitoring tools usually calculate uptime from the number of checks rather than from minutes. diPantau, for example, reports the share of successful checks out of all checks in the period.

That means the check interval affects how precise your uptime figure is:

- **Every 5 minutes:** about 8,640 checks in 30 days. One failed check lowers uptime by about 0.012%. An outage that falls between two checks isn’t counted at all.
- **Every minute:** about 43,200 checks in 30 days. One failed check is worth only about 0.002%, and short outages are far more likely to be caught.

If you want to know whether a provider really meets its 99.9% promise, one-minute checks give a much more honest picture.

## What are SLAs, SLOs and SLIs?

Google’s *Site Reliability Engineering* book separates three terms that often get muddled:

| Term | Meaning | Example |
| --- | --- | --- |
| SLI (service level indicator) | A quantitative measure of one aspect of the service | Share of successful checks, response time |
| SLO (service level objective) | A target for that measure | At least 99.9% uptime per month |
| SLA (service level agreement) | An agreement with customers that includes consequences if targets are missed | Service credits if uptime drops below 99.9% |

The book’s easy test: ask “what happens if the target isn’t met?” If there’s no explicit consequence, it’s an SLO, not an SLA.

## What do SLAs from big providers look like?

Two examples from official SLA pages:

| | Amazon EC2 (region level) | Google Workspace |
| --- | --- | --- |
| Monthly uptime promise | 99.99% | 99.9% |
| Counts as downtime when | All your instances across two or more availability zones in a region have no external connectivity | The service’s web interface returns errors for more than 5% of users |
| Tier 1 compensation | 10% credit below 99.99% down to 99.0% | 3 extra days below 99.9% down to 99.0% |
| Tier 2 compensation | 30% credit below 99.0% down to 95.0% | 7 extra days below 99.0% down to 95.0% |
| Tier 3 compensation | 100% credit below 95.0% | 15 extra days below 95.0% |

Three lessons from this table:

1. **Definitions of downtime vary.** Your site can feel down to customers without meeting the provider’s definition of downtime.
2. **Compensation comes as service credits,** not payment for lost sales. For a single EC2 instance with no backup in another zone, AWS promises only 99.5%.
3. **There are exclusions,** such as events outside the provider’s control or caused by your own configuration. Claims usually have a deadline, such as 30 days for Google Workspace.

## What does uptime look like in a real incident?

On 21 December 2026, Google services including Search, Gmail and Drive were hard to reach for users in Indonesia. According to Bisnis.com, the disruption began around 15:30 WIB and services were reported back to normal around 18:00 WIB, about two and a half hours.

Purely as an exercise: 150 minutes of disruption in a 30-day month means about 99.65% uptime for affected users, more than three times the 99.9% budget. Whether that counts under an SLA depends on the definitions and the cause, which Indonesia’s communications ministry said it was still looking into at the time. Either way, for a business relying on Gmail or Google Search that afternoon, the number in the SLA wasn’t much help.

## Does 99.9% hosting uptime mean your website is always online?

No. A hosting uptime promise usually covers only the provider’s own servers and network. Your site can still go down because of:

- code or a plugin that breaks after an update,
- a database that fills up or locks,
- a domain nobody remembered to renew,
- an expired SSL certificate,
- a DDoS attack or a hack.

Provider outages can run long, too. When ransomware hit Biznet Gio on 14 December 2026, many cloud and hosting services were disrupted, and the company said it would provide compensation and restitution under its terms. Compensation doesn’t bring back orders lost while a site was down.

So measure your own site’s uptime from outside, the way visitors see it, rather than relying only on the provider’s figure. For more causes, see [12 common causes of website downtime](/insight/penyebab-website-down?lang=en).

## How do you set a realistic uptime target?

1. **Work out the cost of an hour of downtime.** Online revenue per hour, plus ad spend that keeps running and staff time spent on complaints.
2. **Look at when customers are active.** An online shop that’s busiest at night needs different attention from a company site that’s quiet at weekends.
3. **Remember that dependencies multiply.** A site that relies on 99.9% hosting and a 99.9% DNS provider can in theory reach only about 99.8% (0.999 × 0.999). Add a 99.9% payment service and it drops to about 99.7%.
4. **Pick a fitting target.** For many small and medium businesses, 99.9% is realistic. 99.99% usually needs standby servers in another location and a team on call.
5. **Measure and report every month.** A target without measurement is just a hope.

## How can you improve website uptime?

- **Find out sooner.** Downtime depends heavily on how quickly you notice. One-minute monitoring with alerts to WhatsApp or Telegram shortens that gap.
- **Auto-renew your domain and SSL,** and set reminders before they expire.
- **Test updates on staging** before they go to the live site.
- **Keep restorable backups,** and test restoring them.
- **Use a CDN and DDoS protection** for busy sites. Read about [DDoS attacks](/insight/serangan-ddos?lang=en).
- **Log every incident:** cause, duration and fix, so the same mistake doesn’t happen twice.

diPantau records the uptime and response time of every site you monitor from Jakarta and turns them into daily, weekly, monthly, quarterly and yearly reports you can download. The Free plan checks one site every five minutes; Basic and Business check every minute. [Start free](/signup?lang=en) to see your site’s real uptime.

## Frequently asked questions

### What does 99.9% uptime mean?

The site may be down for at most about 43 minutes in a 30-day month, or about 8 hours 46 minutes in a year.

### What is the formula for uptime?

Uptime (%) = (total time − downtime) ÷ total time × 100. Monitoring tools usually divide successful checks by all checks.

### What’s the difference between an SLA and an SLO?

An SLO is an internal target, such as 99.9% uptime. An SLA is an agreement with customers that includes consequences, such as service credits, if that target is missed.

### What is good uptime for a business website?

For most small and medium businesses, 99.9% a month is a realistic target. Payment services and critical apps usually aim for 99.95% to 99.99%.

### Is 100% uptime possible?

In practice it can’t really be guaranteed. Maintenance, updates, network problems and third-party services always carry risk. The realistic goal is to keep downtime low and recover as fast as possible.

Sources: [Amazon Compute Service Level Agreement](https://aws.amazon.com/ec2-sla/) · [Google Workspace Service Level Agreement](https://workspace.google.com/terms/sla/) · [Google SRE Book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) · [Bisnis.com: Komdigi on the 21 December Google outage](https://teknologi.bisnis.com/read/20261222/101/2031560/komdigi-buka-suara-soal-gangguan-layanan-google-senin-2112) · [Bisnis.com: ransomware at Biznet Gio Cloud](https://teknologi.bisnis.com/read/20261215/101/2029740/biznet-gio-cloud-kena-ransomware-sejumlah-layanan-lumpuh-sejak-senin-1412)
