A website that goes down rarely announces it. No alarm rings in the office, no red light flashes. What usually happens is a customer sends a message: "Hi, your website won't open?" By the time someone reads it, the site may have been down for over an hour.

This article explains the difference between uptime and downtime, what downtime really costs a business, and why an automatic alert system decides how long an outage lasts.

{{img:al-owner}}

## What are uptime and downtime?

**Uptime** is the time your website or app is reachable and working normally. **Downtime** is the opposite: the site won't load, shows an error, is extremely slow, or loads but doesn't work (a failing checkout, for example).

Uptime is usually expressed as a percentage. The numbers look high, but small differences add up:

| Uptime | Allowed downtime per month (30 days) |
|---|---|
| 99% | about 7 hours 12 minutes |
| 99.5% | about 3 hours 36 minutes |
| 99.9% | about 43 minutes |
| 99.99% | about 4 minutes |

So a host that "guarantees 99%" can, in theory, be down for more than seven hours every month.

## What does downtime actually cost?

Global research shows downtime is not just a technical problem but a financial one.

- Splunk's **The Hidden Costs of Downtime 2026**, based on a survey of 2,000 executives at Global 2000 companies, puts the total cost of downtime at **US$600 billion a year**, up 50% in two years. Organisations average 60 disruptions a year, and share prices fall 3.4% on average after a single incident ([Splunk](https://www.splunk.com/en_us/blog/cio-office/ai-downtime-risks-resilience.html)).
- An earlier study by Oxford Economics for Splunk (2024) put the average cost at **US$9,000 per minute** of downtime for Global 2000 companies ([Splunk/Oxford Economics](https://www.splunk.com/en_us/pdfs/gated/ebooks/the-hidden-costs-of-downtime.pdf)).
- Uptime Institute's Annual Outage Analysis 2026 found 57% of respondents said their most recent major outage cost more than US$100,000, and one in five said it cost more than US$1 million ([Uptime Institute via BusinessWire](https://www.businesswire.com/news/home/20260513289344/en)).

Your business is probably much smaller than a Global 2000 company. But the formula is the same, and the proportions can hurt more.

### A quick way to estimate your own loss

Use this simple formula:

> **Loss per hour = (daily online revenue ÷ trading hours) + wasted ad spend per hour + the cost of the team handling the outage**

Example: an online shop making Rp24 million a day over 12 active hours loses about **Rp2 million an hour** in sales alone. Add paid ads that keep sending visitors to an error page, and support staff answering complaints. Two hours of downtime at a busy time can easily cost more than a year of monitoring.

## The losses that don't show up in the accounts

Lost sales are the easiest part to count. Three other effects are often more expensive.

### 1. Customer trust

A PwC survey of 15,000 consumers in 12 countries found **32% of customers would walk away from a brand they love after just one bad experience** ([PwC](https://www.pwc.com/us/en/services/consulting/library/consumer-intelligence-series/future-of-customer-experience.html)). A website that won't load just as a customer wants to buy is one of the clearest bad experiences there is.

Customers are impatient, too. Google research found 53% of mobile visits are likely to be abandoned if a page takes longer than three seconds to load ([Google](https://blog.google/products/admanager/the-need-for-mobile-speed/)). If slow pages lose visitors, a dead one loses them all.

### 2. Search rankings

Google explains that when a server returns 5xx errors, its crawler slows down. URLs that **persistently** return server errors are eventually dropped from the index ([Google Search Central](https://developers.google.com/search/docs/crawling-indexing/http-network-errors)). An occasional, quickly fixed outage is usually fine. A long outage you don't notice is a real risk to organic traffic.

### 3. Pressure on your team

Splunk's 2026 report found 90% of technology leaders see higher customer-support demand after an incident ([Splunk](https://www.splunk.com/en_us/blog/cio-office/ai-downtime-risks-resilience.html)). Every minute of downtime means more chats, calls and refund requests to handle.

## Why alerts decide how long an outage lasts

{{img:chart-alert}}

An outage has two parts: **the time it takes to notice** and **the time it takes to fix**. Most businesses focus on the second, yet the first is often much longer.

Without monitoring, you find out when someone tells you, whether a customer, a colleague, or you happening to open the site. That could be an hour or a whole night. With automatic one-minute monitoring you know within a minute or two, often before the first customer notices.

The illustration above shows the difference: the same problem and the same fix time, but 150 minutes of downtime versus 20, simply because of who found out first.

## What should you monitor?

Good monitoring asks more than "does the site load?". It also checks:

- **HTTP status:** does the page return 200 OK, or an error such as 500, 502 or 503?
- **Response time:** to a visitor, a very slow site is as bad as a dead one.
- **Keywords on the page:** confirm key content (your brand name or a "Buy" button) is still there. This also catches defacement and error pages that still return 200.
- **SSL certificate expiry:** an expired certificate makes browsers show a red security warning.
- **Important pages, not just the home page:** checkout, login, contact forms and APIs.

## What makes an alert system effective

1. **Fast.** One-minute checks for any website that makes money.
2. **Reaches the right person.** In Indonesia WhatsApp is almost always read faster than email. Keep Telegram or email as a backup.
3. **Not noisy.** Re-check before alerting so the team doesn't learn to ignore false alarms.
4. **Tells you when it's fixed.** A "back online" alert with the outage duration helps your review.
5. **Keeps a history.** Incident logs and uptime percentages help you judge your host and negotiate SLAs.

## The stakes keep rising

Indonesia's digital economy is projected to reach **US$119 billion** in gross merchandise value (GMV) in 2026, with e-commerce contributing about US$85 billion, up 16% year on year, according to the e-Conomy SEA 2026 report by Google, Temasek and Bain & Company ([Indonesia Business Post](https://indonesiabusinesspost.com/7809/markets-and-finance/indonesia-s-digital-economy-reaches-us-119-billion-with-e-commerce-growing-16-in-2026)). The more sales move online, the more every minute offline costs.

## Start simple

You don't need complex infrastructure to stop being the last to know your website is down. [diPantau.com](/signup?lang=en) checks your website every 5 minutes on the Basic plan or every minute on Business, alerts you by WhatsApp, Telegram and email, reminds you before your SSL certificate expires, and keeps a record of your uptime. Try it free for 14 days.

## Frequently asked questions

**What is the difference between uptime and downtime?**
Uptime is the time a website is reachable and working normally. Downtime is the time it can't be reached, returns errors, or doesn't work as it should.

**What uptime is good for a business website?**
At least 99.9%, which allows about 43 minutes of downtime a month. For online shops and critical services, aim higher and monitor it yourself so you can prove the figure.

**Does downtime affect SEO?**
Short outages usually have little effect. But according to Google, URLs that keep returning server errors are crawled less often and can eventually be dropped from the index.

**How often should a website be checked?**
Every minute for websites that drive sales or leads. Every five minutes is usually enough for a company profile site.

**Why are WhatsApp alerts more effective than email?**
Because almost everyone in Indonesia opens WhatsApp many times a day, so alerts get read faster, including outside working hours.

## Sources

- Splunk, "Beyond the $600 Billion Cost of Downtime" (summary of The Hidden Costs of Downtime 2026), 19 May 2026. [Link](https://www.splunk.com/en_us/blog/cio-office/ai-downtime-risks-resilience.html)
- Splunk & Oxford Economics, "The Hidden Costs of Downtime" (2024). [Link](https://www.splunk.com/en_us/pdfs/gated/ebooks/the-hidden-costs-of-downtime.pdf)
- Uptime Institute, "Uptime Announces Annual Outage Analysis Report 2026", BusinessWire, 13 May 2026. [Link](https://www.businesswire.com/news/home/20260513289344/en)
- PwC, "Experience is everything: Here's how to get it right" (Future of Customer Experience). [Link](https://www.pwc.com/us/en/services/consulting/library/consumer-intelligence-series/future-of-customer-experience.html)
- Google, "The need for mobile speed", 2016. [Link](https://blog.google/products/admanager/the-need-for-mobile-speed/)
- Google Search Central, "How HTTP status codes, and network and DNS errors affect Google Search". [Link](https://developers.google.com/search/docs/crawling-indexing/http-network-errors)
- Indonesia Business Post, "Indonesia's digital economy reaches US$119 billion, with e-commerce growing 16% in 2026" (citing e-Conomy SEA 2026). [Link](https://indonesiabusinesspost.com/7809/markets-and-finance/indonesia-s-digital-economy-reaches-us-119-billion-with-e-commerce-growing-16-in-2026)

*Photos: Christian Wiediger and Vitaly Gariev on Unsplash (Unsplash License). Chart: diPantau.com.*
