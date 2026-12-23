The quickest way to check whether a website is down is to open it from another network (mobile data, for example) and then run it through a checker such as downforeveryoneorjustme.com. If it won’t load from anywhere, the site is down for everyone, not just for you. The next step is to find which layer failed: the domain, DNS, the server, or the SSL certificate.

{{figure src="@media:cek-website-alur" alt="Website check flow: address, DNS, server response, then an alert" caption="The order of checks: address, DNS, server response, then an alert to the team." credit="Illustration: diPantau"}}

## What does “website down” mean?

A website is down when visitors can’t open it, or when the server returns an error page instead of the site. Visitors may see a blank page, “This site can’t be reached”, a 500 or 503 error, or a “Your connection is not private” warning because the SSL certificate has expired.

There are two different situations to tell apart: the site is down for everyone, or it just won’t open on your device. The second is usually your internet connection, a stale DNS cache, or an office network block.

## How to check if a website is down in 5 steps

### 1. Try another network and device

Turn off Wi-Fi and open the site over mobile data, or ask a colleague in another city to try. If it loads elsewhere, the problem is your network, not the website.

### 2. Use a “down for everyone” checker

Services such as downforeveryoneorjustme.com or isitdownrightnow.com test the site from their own servers. They answer one simple question: is this site down for everyone?

### 3. Check DNS and the domain

If the browser shows “DNS_PROBE_FINISHED_NXDOMAIN” or “server IP address could not be found”, the domain no longer points to a server. Common causes are an expired domain or changed DNS records. On a computer, run `nslookup yourdomain.com`; if no IP address comes back, the problem is DNS or the domain.

### 4. Read the HTTP status code

The status code is the server’s answer to the browser. In a terminal, `curl -I https://yourdomain.com` shows it on the first line.

| Code | Meaning | What to check |
| --- | --- | --- |
| 200 | OK, page delivered | Nothing wrong on the server |
| 301 / 302 | Redirected elsewhere | Make sure the redirect target is right |
| 403 | Forbidden | Firewall, file permissions, IP blocks |
| 404 | Not found | Broken link or deleted page |
| 500 | Application error | Code, plugins or database |
| 502 / 504 | Gateway got no answer | App server down or too slow |
| 503 | Temporarily unavailable | Overloaded server or maintenance |

### 5. Inspect the SSL certificate

If the browser warns that the connection isn’t secure, click the icon next to the address and check the certificate dates. Let’s Encrypt certificates, for example, last 90 days today and drop to 64 days from 10 February 2027. The shorter the lifetime, the more often renewal has to work. If automatic renewal fails, visitors get a red warning even though the server is running.

## The most common causes of downtime

- **Hosting or server problems:** a full disk, out-of-memory errors, or an outage at the hosting provider.
- **Expired domain or SSL:** a missed renewal invoice, or a failed automatic renewal.
- **Code or plugin changes:** a WordPress plugin update or a new release that breaks the app.
- **Traffic spikes:** an ad campaign or sale that brings more visitors than the server can handle.
- **Attacks:** DDoS floods, or a hack that replaces the page content (defacement).

## Why manual checks aren’t enough

The steps above help once you already suspect a problem. But sites often go down when nobody is looking: at night, at weekends, or during a meeting. Customers find out first, and most of them don’t report it. They simply go to a competitor.

Uptime monitoring turns that around. A service such as diPantau checks your site every minute from Jakarta. When the site stops answering, returns an error, or its SSL certificate is about to expire, your team is alerted on WhatsApp, Telegram or email, and alerted again when it recovers. Every incident is logged, so you know how long the site was down and how often.

:::note
Site keeps going down and you need a team to fix the server or code? [Krona](https://www.krona.co.id/services/), diPantau’s sister company, handles web development and managed services.
:::

## Frequently asked questions

### How do I check if a website is down for everyone?

Use a service such as downforeveryoneorjustme.com, or open the site from another network such as mobile data. If it fails everywhere, the site is down.

### What’s the difference between a website being down and a server being down?

A server outage means the machine or service running the site has stopped. “Website down” is broader: the cause can be the server, but also the domain, DNS, the SSL certificate or an application error.

### How often should a website be checked?

For a business website, every minute is the common standard. At that interval an outage is caught before most customers notice.

### Can I check website uptime for free?

Yes. Manual checks can use the free services above. For automatic monitoring, diPantau’s Free plan watches one website every five minutes with Telegram and email alerts.

Sources: [MDN Web Docs: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) · [Let’s Encrypt: 64-Day Certificate Lifetimes Coming Feb 2027](https://letsencrypt.org/2026/10/07/64-day-certs.html)
