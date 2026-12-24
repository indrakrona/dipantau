SSL is the encryption technology that secures the connection between a browser and a website; technically it is now called TLS. An SSL certificate is a digital file issued by a trusted Certificate Authority that proves a website really belongs to its domain, so the address can start with https:// and visitors’ data can’t be read by anyone in between.

{{figure src="@media:ssl-cover" alt="Illustration of a certificate with a padlock icon and a green check seal, with a heartbeat line" caption="An SSL certificate proves a website’s identity and turns on an encrypted HTTPS connection." credit="Illustration: diPantau"}}

## What are SSL and TLS?

SSL (Secure Sockets Layer) is an old security protocol that has been replaced by TLS (Transport Layer Security). The name “SSL” stuck, though, including with hosting companies and certificate sellers. So when people say “SSL certificate”, they mean the certificate used for a TLS connection.

When you open a site over HTTPS, the browser and server run a quick handshake. The server presents its certificate, and the browser checks that it’s valid, issued by a trusted authority, matches the domain name and hasn’t expired. If everything checks out, they agree on encryption keys and the padlock appears in the address bar.

HTTPS is now the norm. According to Let’s Encrypt, the share of web traffic encrypted with HTTPS has risen from under 30% to around 80% worldwide over the past ten years.

## What does an SSL certificate do?

An SSL certificate has three main jobs:

1. **Encryption.** What visitors send, such as passwords, phone numbers or payment details, is scrambled so anyone snooping on the network, on public Wi-Fi for example, can’t read it.
2. **Authentication.** The certificate proves the server answering is the real server for the domain you typed, not an impostor.
3. **Integrity.** Data can’t be quietly changed on the way, for example by a third party injecting ads or scripts.

Modern browsers also warn visitors about pages without HTTPS, especially pages with forms. For a business site, that warning alone is enough to make a prospect turn back.

One common misunderstanding: the padlock only means the connection is encrypted, not that the site is honest. Phishing sites can get free certificates too. Our guide to [phishing](/insight/phishing-adalah?lang=en) explains how to tell the difference.

## What types of SSL certificate are there?

By how thoroughly the owner’s identity is checked, there are three types:

| Type | What the issuer checks | Good for | Example issuers |
| --- | --- | --- | --- |
| DV (Domain Validation) | Domain ownership only | Blogs, company profile sites, most small businesses | Let’s Encrypt (free), paid providers |
| OV (Organization Validation) | Domain plus the organisation’s existence | Corporate sites, customer portals | Paid Certificate Authorities |
| EV (Extended Validation) | Domain, organisation and legal documents, more strictly | Financial institutions, large companies | Paid Certificate Authorities |

By the domains they cover, certificates also come as single domain (one name), wildcard (every subdomain one level down, such as *.yourdomain.com) and multi-domain or SAN (several different domains on one certificate).

In terms of encryption, a free DV certificate and an expensive EV certificate are equally strong. The difference is how deeply the owner’s identity is checked.

## How long is an SSL certificate valid?

Certificate lifetimes keep getting shorter. In April 2025, the CA/Browser Forum, where certificate issuers and browser makers agree the rules, passed Ballot SC-081, which cuts the maximum lifetime in stages:

| For certificates issued | Maximum validity |
| --- | --- |
| Before 15 March 2026 | 398 days |
| 15 March 2026 – 14 March 2027 | 200 days |
| 15 March 2027 – 14 March 2029 | 100 days |
| From 15 March 2029 | 47 days |

{{figure src="@media:ssl-masa-berlaku" alt="Bar chart of maximum SSL certificate validity: 398 days, 200 days in 2026, 100 days in 2027 and 47 days in 2029" caption="Maximum validity of public SSL certificates in days, under CA/Browser Forum Ballot SC-081." credit="Illustration: diPantau"}}

Let’s Encrypt, the free issuer that by late 2025 was often issuing ten million certificates a day, is moving faster. Its certificates currently last 90 days. From 10 February 2027, every certificate issued or renewed will last 64 days, and in 2028 the default drops again to 45 days.

The upshot is simple: renewing by hand once a year is no longer realistic. Certificates have to renew automatically, and that automation has to be monitored, because that’s exactly where things fail without anyone noticing.

## What happens when an SSL certificate expires?

Visitors get a full-page browser warning, such as “Your connection is not private” with the code NET::ERR_CERT_DATE_INVALID. Most people close the tab right away. Mobile apps and API integrations that call your site can stop working too, because they refuse the connection.

It happens to big companies as well. On 3 February 2020, Microsoft Teams went down because an authentication certificate expired. Microsoft began rolling out a new certificate within about an hour, but the deployment only finished around five hours later.

What makes cases like this so frustrating is that the server is fine. Nothing is technically broken; a date simply slipped by.

## How do you check whether an SSL certificate has expired?

Four ways, from quickest to most reliable:

1. **In the browser.** Click the icon to the left of the address, open the connection or certificate details and look at the “valid until” date.
2. **In a terminal.** Run this command and look at the `notAfter` line:

    `echo | openssl s_client -connect yourdomain.com:443 -servername yourdomain.com 2>/dev/null | openssl x509 -noout -dates`

3. **With an online SSL checker.** Many free tools show the expiry date, issuer and certificate chain in one go.
4. **With automated monitoring.** The methods above only help if you remember to use them. Monitoring checks every day and warns you before it’s too late.

If your site is down and you’re not sure SSL is the cause, start with our guide on [how to check if a website is down](/insight/cara-cek-website-down?lang=en).

## How do you stop an SSL certificate from expiring?

Use this checklist:

1. **Turn on automatic renewal** in your hosting panel or with an ACME client such as Certbot.
2. **Make sure your ACME client supports ARI** (ACME Renewal Information). According to Let’s Encrypt, clients that support ARI are told when to renew. If renewals run on a fixed schedule, renew once about two-thirds of the lifetime has passed.
3. **List every domain and subdomain** that uses a certificate, including old ones such as mail, staging or api.
4. **Don’t forget the domain itself.** A certificate can’t renew if the domain has expired or its DNS has changed.
5. **Set reminders that don’t depend on one person.** Reminder emails from the issuer often go to someone who has left the company.
6. **Monitor from outside.** Automatic renewal can fail silently, for example after a server move or a firewall change.

## How does diPantau monitor SSL certificates?

diPantau checks the certificate expiry date of every website you monitor every six hours. When 14 days or fewer are left, your team is warned on the same channels as downtime alerts: email and Telegram on every plan, plus WhatsApp on paid plans. The warning is included on every plan, Free too.

If a certificate has already expired or is invalid, the website check fails and is recorded as an incident, along with the certificate error. With lifetimes getting shorter, a reminder like this goes from nice-to-have to essential. [Start free](/signup?lang=en).

## Frequently asked questions

### What’s the difference between SSL and TLS?

TLS is SSL’s successor. The old SSL protocol versions are insecure and no longer used, but the name lives on as the everyday term. Certificates sold as “SSL certificates” are actually used for TLS connections.

### Is a free SSL certificate as secure as a paid one?

In terms of encryption, yes. Free certificates such as Let’s Encrypt’s use the same encryption standards. Paid OV and EV certificates add organisation checks, warranties and support.

### Does a site without online payments still need SSL?

Yes. Browsers warn about pages without HTTPS, even a contact form sends personal data, and HTTPS stops third parties from injecting content into your pages.

### Why does my site still say “not secure” after installing SSL?

Common causes: the certificate has expired, it doesn’t cover the domain or subdomain being opened, the certificate chain is incomplete, or the page still loads images and scripts over http:// (mixed content).

### How often do Let’s Encrypt certificates need renewing?

Let’s Encrypt certificates currently last 90 days. From 10 February 2027 they last 64 days, and in 2028 the default drops to 45 days. That’s why renewal has to be automatic.

Sources: [Let’s Encrypt: 64-day certificates](https://letsencrypt.org/2026/10/07/64-day-certs) · [Let’s Encrypt: 10 years](https://letsencrypt.org/2025/12/09/10-years) · [CA/Browser Forum: Ballot SC-081v3](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/) · [DigiCert: certificate validity timeline](https://www.digicert.com/faq/tls-ssl-certificate-validity) · [CIO Dive: Microsoft Teams and the expired certificate](https://www.ciodive.com/news/microsoft-Teams-outage-security-certificate/571639/)
