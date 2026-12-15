# Privacy Policy

**Last Updated:** December 15, 2026

Welcome to **Cable Creative Roleplay** (also known as **Cable Network**), available at [https://cablenetwork.online](https://cablenetwork.online) ("we," "us," or "our"). We are committed to respecting your privacy and being transparent about how information is handled when you visit our website and use our tools.

This Privacy Policy explains what data is collected or processed when you use `cablenetwork.online` and its associated API (`cablenetwork-api.jakefarrell.ie`), how that data is used, what third-party services are involved, and what rights you have.

---

## 1. Summary of Our Privacy Practices

- **No user accounts or logins** are required or offered on this website.
- **No tracking or advertising cookies** are set by this website.
- **No payment information** is collected or processed on this website (donations are handled externally via Tebex).
- **Privacy-first analytics:** We use a self-hosted, cookieless Plausible Analytics instance that collects only aggregated, anonymous traffic statistics.
- **Client-side tools:** Our Permission Generator and Sign Generator run entirely in your browser and do not transmit your inputs to our servers.

---

## 2. Information We Collect and Process

### 2.1 Website Analytics (Self-Hosted Plausible Analytics)
To understand general site traffic and improve the website, we use a self-hosted instance of **Plausible Analytics** (`pa.jakefarrell.ie`).

- **What is measured:** Aggregated metrics such as page URLs visited, referring websites, browser type, operating system, device category, and broad geographic region (country).
- **No cookies or persistent tracking:** Plausible does not use cookies, local storage, or cross-site/cross-device tracking.
- **No personal data stored:** Plausible does not store Personally Identifiable Information (PII). IP addresses are never stored; they are processed transiently with a daily rotating cryptographic hash solely to count unique visitors and are immediately discarded.
- **Legal basis (GDPR):** Legitimate interest in understanding aggregated website usage and improving our services.

### 2.2 Server Logs, API Requests, and Rate Limiting
When you browse our website or load dynamic data from our backend API (`cablenetwork-api.jakefarrell.ie`), standard technical data is processed automatically:

- **Web Server & Rate Limiting:** Our web server (Nginx) processes your IP address to enforce request rate limits and protect the website from abuse, spam, or denial-of-service attacks.
- **Backend API Request Logs:** When the website fetches dynamic data (such as server status, economy item prices, workshop mods, leaderboard data, or global search queries via `/api/search`), our API logs the timestamp, a random request ID (`X-Request-Id`), HTTP method, requested URL path and query parameters (such as search terms), HTTP response status code, response time, and client IP address.
- **Sensitive Data Redaction:** Our server logger automatically redacts sensitive fields (such as keys, tokens, secrets, passwords, authorization headers, and cookies) from logs.
- **Purpose & Legal Basis:** Maintaining site reliability, diagnosing technical errors, and preventing abuse (legitimate interest).

### 2.3 Browser Storage & Clipboard Access
- **Local Storage (`theme-preference`):** We store a single functional entry (`theme-preference`) in your browser's `localStorage` to remember whether you selected Light Mode or Dark Mode. This value stays strictly on your device and is never sent to our servers. You can clear it at any time via your browser settings.
- **Clipboard Writes:** Several features allow you to click a button to copy text to your clipboard (the server IP/port on the Server Status banner, `/buy` and `/sell` commands on the Economy page, generated XML in the Permission Generator, and formatted text in the Sign Generator). Clipboard access is write-only and occurs strictly when you explicitly click a copy button. We never read from your clipboard.

### 2.4 Client-Side Tools (Permission Generator & Sign Generator)
- The **Permission Generator** (`/permission-generator`) allows you to enter group names, prefixes, colors, Steam64IDs, and item/vehicle IDs to generate Unturned RocketMod XML.
- The **Sign Generator** (`/sign-generator`) allows you to compose and preview formatted Unturned sign text.
- **No server transmission:** Both tools run 100% locally in your web browser. None of the text, IDs, or configurations you enter are transmitted to, logged by, or stored on our servers.

---

## 3. Publicly Displayed Game Server & Community Data

Certain sections of the website display information originating from our Unturned game server and community:

- **Economy Leaderboard:** Displays the top 12 players by in-game currency balance from our game server database, including each player's Steam display name (filtered for profanity), Steam profile avatar, in-game balance, and internal SteamID reference.
- **Server Statistics:** Displays aggregated, non-identifying statistics from our game server database (total unique players, combined server playtime, live online player count, server uptime, and vote rank).
- **Donators List:** Publicly displays the in-game or community usernames of players who have supported Cable Network to acknowledge their contributions.
- **Staff Page:** Displays staff member usernames, roles, avatars, and links to their public Steam and Discord profiles.
- **Roleplay Groups:** Displays community roleplay group names, descriptions, leader usernames, in-game locations, and links to group Discord servers or application forms.
- **Server Gallery:** Displays community-submitted in-game screenshots from the server (with optional full-resolution downloads).

If your Steam username, avatar, donator credit, or screenshot appears on the website and you would like it updated or removed, please contact us using the details in Section 10.

---

## 4. Third-Party Services and External Connections

### 4.1 Direct Requests Made by Your Browser
To deliver certain website features, your browser connects directly to the following third-party services, which will receive standard request data (such as your IP address and browser user agent) under their own privacy policies:

| Service | Purpose on Our Website | Privacy Policy |
| :--- | :--- | :--- |
| **Discord** (`discord.com`) | Fetches our Discord server widget (`widget.json`) on the home page to show the live number of online Discord members. | [Discord Privacy Policy](https://discord.com/privacy) |
| **GitHub** (`raw.githubusercontent.com`) | Loads Markdown documentation pages (Server Rules, Discord Rules, Commands, Guides, Mod IDs, Unturned IDs) and embedded documentation images directly from our public docs repository. | [GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement) |
| **jsDelivr CDN** (`cdn.jsdelivr.net`) | Used as a fallback content delivery network if a documentation file or image cannot be loaded directly from GitHub. | [jsDelivr Privacy Policy](https://www.jsdelivr.com/terms/privacy-policy-jsdelivr-net) |
| **Valve / Steam CDN** | Serves player avatar images on the Economy Leaderboard and mod preview thumbnails on the Workshop Mods page. | [Valve Privacy Policy](https://store.steampowered.com/privacy_agreement/) |

### 4.2 Server-Side API Integrations
Our backend API (`cablenetwork-api.jakefarrell.ie`) communicates server-to-server with the following services (your browser does **not** connect to them directly for these requests):

- **Steam Web API (`api.steampowered.com`):** Fetches metadata for our server's Steam Workshop mod collection.
- **Unturned-Servers.net API (`unturned-servers.net`):** Fetches live server status, player counts, uptime, and vote rank.
- **GitHub (`raw.githubusercontent.com`):** Periodically indexes our public documentation files to power global site search.

### 4.3 External Links
Our website contains links to external websites and services that we do not operate. Clicking these links will take you off `cablenetwork.online`, and your interactions will be governed by those third parties' policies:

- **Tebex Store (`cable-network.tebex.store`):** All donations and store purchases are processed externally by **Tebex Limited** as Merchant of Record. We never see, collect, or store your credit card, PayPal, or banking details on this website. See the [Tebex Privacy Policy](https://www.tebex.io/terms-creator-agreement/privacy-policy).
- **Discord (`discord.gg`):** Links to the official Cable Network Discord server and community roleplay group Discord servers.
- **Steam & Unturned (`steamcommunity.com`, `steam://`):** Links to launch Unturned and connect to our server, view Steam Workshop items/collections, or view staff Steam profiles.
- **Unturned-Servers.net:** External link to vote for our server.
- **Google Forms (`forms.gle`):** External application forms used by certain official roleplay groups (such as the Seattle Police Department). See the [Google Privacy Policy](https://policies.google.com/privacy).
- **GitHub (`github.com`):** Links to our documentation source and website author's profile.

---

## 5. Data Sharing and Sale

We do **not** sell, rent, or trade your personal data to third parties, and we do not use third-party advertising networks or behavioral tracking. Information is only processed by the infrastructure and third-party services strictly necessary to operate the website as described in this policy, or if required by law.

---

## 6. Data Retention

- **Analytics Data:** Stored only in aggregated, anonymous form within our self-hosted Plausible Analytics instance.
- **Server & API Logs:** Stored only within ephemeral container logs for operational monitoring, troubleshooting, and security, and automatically cleared whenever the website or API containers are recreated during site updates or redeployments.
- **API Memory Cache:** Cached API responses (such as leaderboard snapshots, item prices, and search indexes) are held transiently in server memory (typically 30 seconds to 15 minutes) and cleared upon server restart.
- **Browser Local Storage:** Remains in your browser until you change your theme setting or clear your site data.
- **Game Server Database Records:** In-game statistics and economy data displayed on the site (such as leaderboard entries) are retained as long as the game server database is maintained or until an erasure request is fulfilled where applicable.

---

## 7. Data Security

We take reasonable technical measures to protect our website and infrastructure, including:

- Serving the website and API over encrypted **HTTPS** connections.
- Enforcing **rate limiting** to mitigate automated abuse.
- Automatically **redacting sensitive credentials and headers** from server logs.
- Minimizing data collection by avoiding unnecessary cookies, user accounts, and third-party ad trackers.

No method of internet transmission or electronic storage is 100% secure, and while we strive to protect our systems, we cannot guarantee absolute security.

---

## 8. Your Privacy Rights

Depending on your location (including residents of the **European Economic Area (EEA)**, the **United Kingdom**, and **California**), you may have the following rights regarding personal data we hold about you:

- **Right of Access:** Request confirmation of whether we process your personal data and obtain a copy of it.
- **Right to Rectification:** Request correction of inaccurate or incomplete personal data.
- **Right to Erasure ("Right to be Forgotten"):** Request deletion of personal data we hold about you (for example, requesting removal of your username from the Donators list or leaderboard display, subject to legitimate operational or moderation needs such as active game server bans).
- **Right to Restrict or Object to Processing:** Object to or request restriction of processing based on legitimate interests.
- **Right to Lodge a Complaint:** If you are in the EEA or UK, you have the right to lodge a complaint with your local data protection supervisory authority (such as the Data Protection Commission in Ireland).

To exercise any of these rights, please contact us via the method listed in Section 10.

---

## 9. Children's Privacy

Our website is intended for a general gaming audience and is not directed at children under the age of 13 (or the applicable minimum age of digital consent in your jurisdiction, such as 16 in parts of the EEA). We do not knowingly collect personal information from children through this website. If you believe a child has provided personal data to us, please contact us so we can review and remove it.

---

## 10. Contact Us

If you have any questions about this Privacy Policy, how your data is handled, or if you would like to submit a data access or removal request, please contact the Cable Creative Roleplay staff team:

- **Email:** [cablenetwork@outlook.ie](mailto:cablenetwork@outlook.ie)
- **Discord:** Join our official Discord server at [https://discord.gg/cable-network-702877615136178326](https://discord.gg/cable-network-702877615136178326) and open a support ticket or message Server Management.
- **Staff Directory:** [https://cablenetwork.online/staff](https://cablenetwork.online/staff)

---

## 11. Changes to This Privacy Policy

We may update this Privacy Policy from time to time to reflect changes in our website features, third-party integrations, or legal requirements. When we make changes, we will update the **"Last Updated"** date at the top of this page. We encourage you to review this policy periodically.
