A DDoS (distributed denial-of-service) attack tries to knock a website, server or network offline by flooding it with fake traffic from many devices at once. Real visitors can’t get through: pages crawl, return a 503 error or don’t load at all. Most attacks last only a few minutes, which is exactly why they slip by unnoticed without monitoring.

{{figure src="@media:dd-cover" alt="Illustration of dozens of red dots sending traffic at a single server until its heartbeat line turns red" caption="In a DDoS attack, thousands of devices hit one target until the server can no longer serve real visitors." credit="Illustration: diPantau"}}

## What is a DDoS attack?

Cloudflare defines DDoS as a malicious attempt to disrupt the normal traffic of a server, service or network by overwhelming it with internet traffic. The key word is *distributed*: the traffic comes from many sources, usually a botnet, a collection of computers, routers, CCTV cameras and other IoT devices that attackers have taken over without their owners knowing.

A plain DoS attack comes from one machine, so it’s fairly easy to block. A DDoS attack comes from thousands of IP addresses in many countries, which makes it hard to tell apart from genuine visitors.

DDoS doesn’t steal data. Its goal is to make a service unavailable. That still gets expensive fast: an online shop can’t take orders, an app can’t log users in, and customers drift to a competitor.

## How often is Indonesia hit by DDoS attacks?

Data from two DDoS protection providers puts Indonesia among the most targeted countries.

- **Third in the world.** In its DDoS threat report for Q3 2026 (July–September), published on 4 November 2026, Cloudflare ranked Indonesia as the third most attacked location, with 2.93% of all attacks, behind the United States and China. In the same quarter Cloudflare mitigated 18.2 million network-layer DDoS attacks.
- **Up 62%.** StormWall reported that DDoS attacks on organisations in Indonesia rose 62% in Q1 2026 compared with the same quarter a year earlier. About 70% were financially motivated, and 41% of those came with a ransom demand.
- **Who gets hit.** According to StormWall, telecoms received 26% of attack traffic, entertainment 22% and finance 17%.

Read these numbers with care. Cloudflare counts attacks it sees on its own network, and it groups target locations by customers’ billing country. The figures show a trend, not the total number of attacks on Indonesia. For the wider picture, see our [recap of cyberattacks in Indonesia in 2026](/insight/serangan-siber-indonesia-2026?lang=en).

## What are the types of DDoS attack?

Cloudflare sorts DDoS attacks into three broad groups. A single attack can combine several.

| Type | What it exhausts | Examples | What you see on the website |
| --- | --- | --- | --- |
| Volumetric | Bandwidth between the server and the internet | UDP floods, DNS amplification | The site and other services on the same network slow down or drop |
| Protocol | Resources on the server, firewall or load balancer | Floods of connections that are never completed | Frequent timeouts; the server looks busy while page traffic seems normal |
| Application layer (HTTP) | The application’s ability to build pages | Floods of requests to search or login pages | 502, 503 or 504 errors; database and CPU maxed out |

Application-layer attacks are the hardest to spot because each request looks like an ordinary visit. One request to a search page or shopping cart can trigger many database queries, so a few thousand requests per second is enough to take down a small site.

## Why do DDoS attacks so often go unnoticed?

Because most of them are short. In its Q3 2026 report, Cloudflare found that 96% of attacks ended in under 10 minutes and 98% stayed below 1 Gbps. StormWall found that 62% of attacks in Indonesia were over in less than five minutes.

{{figure src="@media:dd-singkat" alt="Two ring charts: 96 percent of attacks end in under 10 minutes and 98 percent stay below 1 Gbps" caption="Left: share of attacks that ended in under 10 minutes. Right: share below 1 Gbps. Data: Cloudflare, Q3 2026." credit="Illustration: diPantau"}}

An attack that short is often over before anyone on the team opens the site. For an online shop or a payment service, though, five minutes offline still means lost transactions. StormWall also saw probing, small attacks that look for weak spots, rise 81%. Repeated small hits are often a warm-up for a bigger one.

## What are the signs your website is under a DDoS attack?

IBM lists several warning signs:

1. The site or service suddenly slows down or becomes completely unavailable.
2. A surge of traffic from a single IP address or IP range.
3. A surge of visitors with similar profiles, such as the same device type or location.
4. A spike in requests to one page or endpoint, such as the login page.
5. Traffic spikes at odd hours, or in a regular pattern such as every five minutes.
6. Unexplained errors or timeouts.
7. Other services on the same network slowing down at the same time.

One sign alone doesn’t prove an attack. A successful promotion or a viral post can also send traffic soaring. The difference is that real visitors arrive from sensible places (ads, social media, search) and browse many different pages, while attack traffic usually hammers the same address over and over.

## How do you mitigate a DDoS attack?

No website is fully immune, but you can limit the damage with some preparation.

### Before an attack

1. **Use a CDN or anti-DDoS service.** Services such as Cloudflare, Akamai or your cloud provider’s protection absorb attack traffic on their network before it reaches your server.
2. **Hide your origin IP.** If you use a CDN, make sure the server only accepts traffic from it. If the real IP leaks, attackers can go around the protection.
3. **Rate-limit requests.** Cap the number of requests per IP to heavy pages such as login, search and forms.
4. **Cache as much as you can.** Pages served from cache don’t touch the database.
5. **Ask your host.** Find out whether your plan includes DDoS protection and what happens during an attack: will your server be null-routed to protect other customers?
6. **Write down a plan and emergency contacts.** Note who to call (host, CDN provider, developers) and who is allowed to switch on protection modes.

### During an attack

1. **Confirm it really is an attack.** Check from another network and look at the server logs. Our guide on [how to check if a website is down](/insight/cara-cek-website-down?lang=en) walks through the steps.
2. **Turn on protection mode.** Many CDNs have an emergency mode that challenges visitors before letting them in.
3. **Block obvious patterns.** Block IPs, countries or user agents that dominate the attack traffic, if they don’t matter to your business.
4. **Tell your customers.** A short note on social media beats silence.
5. **Don’t pay a ransom.** Paying doesn’t guarantee the attack stops and marks you as a target that pays. In Indonesia, report the incident to BSSN, the national cyber agency.

### After an attack

Record when the attack started and ended, which pages were hit and how long the site was unreachable. You’ll need this for the post-mortem, SLA claims with your host and reports to management.

:::note
Need help setting up a CDN or web application firewall, or cleaning up a server after an attack? [Krona](https://www.krona.co.id/services/), diPantau’s sister company, handles web development and managed services.
:::

## Where uptime monitoring fits in

Uptime monitoring doesn’t stop an attack. Its job is to tell you as fast as possible, including at midnight or on a weekend, and to keep a record.

diPantau loads your website from Jakarta at your plan’s interval: every five minutes on Free and every minute on Basic and Business. If the site doesn’t answer within 10 seconds or returns an error such as 503, diPantau checks once more to confirm, then alerts you on Telegram and email, plus WhatsApp on paid plans. While the site stays down it is re-checked every 30 seconds, and you hear again when it recovers. Response time is recorded on every check, so a slowdown before a full outage shows up in the charts and reports.

With one-minute checks, a five-minute attack gets caught several times. With manual checks, you would probably never know it happened. Compare plans on the [pricing page](/?lang=en#pricing).

## Frequently asked questions

### What’s the difference between DoS and DDoS?

DoS comes from a single source, so it’s fairly easy to block. DDoS comes from many devices at once, usually a botnet, which makes it harder to separate from real visitors and harder to stop.

### Can a DDoS attack steal data?

Not directly. DDoS aims to make a service unavailable. Attackers sometimes use it as a distraction, though, so check your security logs afterwards.

### How long does a DDoS attack usually last?

Most are short. Cloudflare found that 96% of attacks in Q3 2026 ended in under 10 minutes. A small share go on for hours.

### Can small websites be hit by DDoS?

Yes. Ransom, rivalry or plain mischief don’t only target big companies. Small sites actually fall faster because their servers have less capacity.

### Where do I report a DDoS attack in Indonesia?

Report it to your hosting or CDN provider for technical help, and to BSSN, which handles national cyber incidents. Keep logs and timestamps as evidence.

Sources: [Cloudflare: What is a DDoS attack?](https://cloudflare.com/learning/ddos) · [Cloudflare: DDoS threat report Q3 2026](https://blog.cloudflare.com/id-id/ddos-threat-report-2026-q3) · [TNGlobal: Indonesia ranks third](https://technode.global/2026/10/30/indonesia-third-cloudflare-ddos-target-ranking-q3-2026/) · [IDN Times: StormWall data](https://www.idntimes.com/business/economy/serangan-ddos-di-indonesia-melonjak-62-persen-mayoritas-bermotif-uang-00-bvq5c-9bxnys) · [IBM: What is a DDoS attack?](https://www.ibm.com/think/topics/ddos)
