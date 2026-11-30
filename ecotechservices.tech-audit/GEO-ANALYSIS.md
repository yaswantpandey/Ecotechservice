# GEO Analysis Report — ecotechservices.tech

**Audit Date:** 2026-11-30  
**Target Domain:** `https://ecotechservices.tech` (checked `/`, `/robots.txt`, `/llms.txt`, `/blog`, `/blog/post?slug=james-webb-discovers-amore6-a-128-billion-year-old-galaxy`, `/rsl.xml`)  
**Methodology:** Empirical live HTTP/TLS/crawler probes + codebase inspection (`app/views/`, `app/controllers/`, `public/`), aligned with Google's [AI Optimization Guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (updated 2026-07-10) and [Creating Helpful Content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content).  
> **Primary-Source Framing:** Per Google Search Central, optimizing for generative AI search is **SEO fundamentals applied to AI-search surfaces**, not a separate discipline. Where third-party heuristics (such as `/llms.txt` or word-count chunking) conflict with Google's primary guidance, this report defers to Google. Scores below are `claude-seo` heuristics, not Google-internal signals.

---

## 1. GEO Readiness Score: **54 / 100**

| Pillar | Weight | Score (0–100) | Weighted | Key Driver |
|---|---:|---:|---:|---|
| **Citability Score** | 25% | 62 | 15.5 | Strong structured blog posts (TOC, Key Facts table, FAQs, sources), but homepage/services lack crisp 40–60 word direct definitions and blog posts cover off-brand space news. |
| **Structural Readability** | 20% | 78 | 15.6 | Clean `H1 → H2 → H3`, tables, `<dl>` specs, `<ol>` lists, and FAQ accordions; footer `<h2>` tags slightly inflate page H2 counts. |
| **Multi-Modal Content** | 15% | 65 | 9.8 | Blog posts now include custom 1200×750 illustrations (`og:image` + `image:image` sitemap), homepage has interactive Three.js canvas; generated `video.mp4` files are not yet embedded (`VideoObject` missing). |
| **Authority & Brand Signals** | 20% | 48 | 9.6 | `Organization` + `BlogPosting` JSON-LD present, but author byline reads **`Super Admin`** (generic), `sameAs` links point to unverified brand profiles, and tech-service brand publishes unrelated astronomy news. |
| **Technical Accessibility** | 20% | 18 | 3.6 | Full SSR HTML (`200 OK` for `Googlebot`), **but** InfinityFree WAF returns **`HTTP 403`** to `OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`, `GPTBot`, `ClaudeBot`, `Google-Extended`, `CCBot`, serves an `aes.js` challenge stub to `Applebot`, and omits the TLS intermediate certificate (`SSLCertVerificationError`). |
| **Total** | **100%** | — | **54 / 100** | **Blocked primarily by hosting WAF/TLS and generic `Super Admin` / off-niche blog E-E-A-T.** |

---

## 2. Platform Readiness Breakdown

*(No DataForSEO or SE Ranking citation tracker was executed in this audit, so platform citation counts were **not measured**; readiness below reflects empirical crawl access and on-page signals.)*

| Platform | Measured? | Readiness Assessment | Primary Blocker / Lever |
|---|---|---|---|
| **Google AI Overviews** | Not measured | **Moderate** | `Googlebot` gets full `HTTP 200` SSR HTML (`37–43 KB`) with `Organization`, `BlogPosting`, `Service`, `FAQPage`, and `BreadcrumbList` JSON-LD. Needs stronger commercial-page rankings, named author credentials, and intermediate TLS chain. |
| **Google AI Mode** | Not measured | **Moderate (Blog) / Low (Commercial)** | Two published posts (`Dimorphos`, `AMORE6`) add freshness and Q&A structure, but lack first-hand experience (`Who / How / Why`) and sit outside Ecotech's core software/cybersecurity entity niche. |
| **ChatGPT Search (`OAI-SearchBot`)** | Not measured | **Blocked (`HTTP 403`)** | Live `OAI-SearchBot` requests to `/blog` and `/llms.txt` return **`HTTP 403 Forbidden`** (150 bytes) from InfinityFree's WAF. |
| **Claude Search (`Claude-SearchBot`)** | Not measured | **Blocked (`HTTP 403`)** | Live `Claude-SearchBot` requests to `/blog` and `/llms.txt` return **`HTTP 403 Forbidden`** (150 bytes). |
| **Perplexity (`PerplexityBot`)** | Not measured | **Blocked (`HTTP 403`)** | Live `PerplexityBot` requests to `/blog` and `/llms.txt` return **`HTTP 403 Forbidden`** (150 bytes). |
| **Bing Copilot** | Not measured | **Moderate** | IndexNow key (`public/82568927e2e0467eac3f26e8e621ea0a.txt`) and `submitIndexNow()` exist in codebase; missing intermediate TLS cert still breaks strict automated TLS clients. |

---

## 3. AI Crawler Access Status (Empirical Live Probe — 2026-11-30)

Search citability crawlers and model-training crawlers govern separate capabilities and are reported separately below.

### A. Search & Answer-Engine Citability Crawlers

| Crawler | Governs | `robots.txt` Directive | Live `robots.txt` Response | Live `/blog` & `/llms.txt` Response | Effective Status |
|---|---|---|---|---|---|
| **`Googlebot`** | Google Search, AI Overviews & AI Mode | Allowed (`User-agent: * Allow: /`) | `HTTP 200` (398 B) | `HTTP 200` (`31,138 B` / `2,796 B`) | **Allowed & Readable** |
| **`OAI-SearchBot`** | **ChatGPT Search citability** | Allowed via `*` (not explicitly named) | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`Claude-SearchBot`** | **Claude search-result citability** | Allowed via `*` (not explicitly named) | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`PerplexityBot`** | **Perplexity AI search** | Allowed (`Allow: /`) | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`Applebot`** | Siri, Spotlight & Safari search | Allowed via `*` | `HTTP 200` (398 B) | **`HTTP 200` `851–855 B` (`aes.js` stub)** | **Trapped in JS Challenge** |

### B. Model-Training & Opt-Out Crawlers

| Crawler | Governs | `robots.txt` Directive | Live `robots.txt` Response | Live `/blog` & `/llms.txt` Response | Effective Status |
|---|---|---|---|---|---|
| **`GPTBot`** | OpenAI model training (not ChatGPT Search) | Allowed (`Allow: /`) | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`ClaudeBot`** | Anthropic model training (not Claude Search) | Allowed (`Allow: /`) | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`Google-Extended`** | Gemini/Vertex training & grounding (not Google Search) | Allowed via `*` | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |
| **`Applebot-Extended`** | Apple Intelligence training opt-out label | Allowed (`Allow: /`) | `HTTP 200` (398 B; 1 timeout observed) | **`HTTP 200` `851–855 B` (`aes.js` stub)** | **Trapped in JS Challenge** |
| **`CCBot`** | Common Crawl dataset | Allowed via `*` | `HTTP 200` (398 B) | **`HTTP 403`** (`150 B`) | **Blocked by Hosting WAF** |

> **TLS Chain Defect:** Strict Python TLS verification (`verify=True`) fails on `https://ecotechservices.tech/` with `SSLCertVerificationError`, confirming the server still omits the intermediate CA certificate (`fullchain.pem`).

---

## 4. `/llms.txt` & RSL 1.0 Status

- **`/llms.txt`:** **Present** at `https://ecotechservices.tech/llms.txt` (`HTTP 200`, `2,796 bytes` for `Googlebot`; blocked `403` for AI bots due to WAF). File is well-structured Mintlify-style Markdown covering company metadata, 6 core service anchors, 4 portfolio items, stack, and internship tracks.
  - **Score Weight = 0:** Per Google's AI Optimization Guide (2026-06-15 clarification), Google Search **ignores `/llms.txt`**, and no major AI search provider has confirmed using it. Keep it for coding-agent optionality, not as a ranking/citation lever.
  - **Minor stale details inside `/llms.txt`:** Does not mention `/blog` or link to the active blog articles, and portfolio links (`apnacleanig.in` spelling) should be verified.
- **RSL 1.0 (Really Simple Licensing):** **Not present** (`https://ecotechservices.tech/rsl.xml` returns `HTTP 404`, and no `Link` HTTP header points to an RSL license).

---

## 5. Brand Mention & Entity Analysis

- **On-site Entity Definition:** `app/views/layouts/main.php` emits `Organization` + `ProfessionalService` + `WebSite` + `BreadcrumbList` JSON-LD with `name`, `url`, `logo`, `address` (Lucknow, UP 226001), `GeoCoordinates`, `OfferCatalog`, and `sameAs` (`facebook.com/ecotechservice`, `twitter.com/ecotechservice`, `linkedin.com/company/ecotechservice`, `instagram.com/ecotech.service`).
- **Off-site Brand Signals (Wikipedia, Reddit, YouTube, LinkedIn):**
  - No Wikipedia / Wikidata entity link (`sameAs` does not include Wikidata/Wikipedia).
  - External Reddit, YouTube, and LinkedIn mention counts were **not measured** (no DataForSEO / external mention tool configured).
  - Note: Google's guide warns against chasing inauthentic mentions; organic community visibility (e.g., publishing real cybersecurity/web-engineering walkthroughs tied to your `cybersecurityAivideo` / `yaswant.tech` work on YouTube and LinkedIn) aligns naturally.
- **Author & Who/How/Why Gaps:**
  - Live posts (`Dimorphos` and `AMORE6`) display **`SUPER ADMIN`** as author (`users.name = 'Super Admin'`) and `author.@type = Person, name = "Super Admin"` in `BlogPosting` JSON-LD (`app/views/layouts/main.php#L300-L303`).
  - **Topical Authority Dilution:** Ecotech Service positions as a **web engineering, mobile app, cloud, and cybersecurity** studio, yet the only two published blog posts are space/astronomy news (`Dimorphos`, `AMORE6`) summarized from RSS snippets. Under Google's **Who / How / Why** quality framework, original engineering/cybersecurity articles authored by named engineers carry far stronger E-E-A-T and citation relevance for commercial queries.

---

## 6. Passage-Level Citability & Structural Readability

*(Note: The 130–170 word passage length is a third-party readability heuristic, not a Google requirement.)*

- **Homepage (`app/views/home.php`):**
  - **Strengths:** Clean `H1` (`Software that stays fast.`), concise capability list (`01`–`06`), real DB project/service counts, server-rendered HTML (`37 KB`).
  - **Weaknesses:** Missing self-contained `"Ecotech Service is..."` or `"Custom web development at Ecotech includes..."` direct-answer blocks in the first 30% of the page; no pricing/turnaround/SLA summary table on the homepage.
- **Services (`app/views/services.php`) & About (`app/views/about.php`):**
  - **Strengths:** Clean `dl.s-kv` technical defaults table on `/about`, numbered lifecycle steps (`01`–`04`) on `/services`.
  - **Weaknesses:** Service descriptions on `/services` come from DB rows without structured sub-headings (`What's included`, `Typical timeline`, `Deliverables`) or service-specific FAQs; `/about` lists `"50+ Delivered systems"` while `/home` displays real DB project count (inconsistency weakens factual trust).
- **Published Blog Posts (`/blog/post?slug=...`):**
  - **Strengths:** Clean TOC `<nav class="toc">`, structured `H2` sections, **Key facts** `<table>`, **Frequently asked questions** (`<h3>` + `<p>`), and **Sources** `<ol>`.
  - **Weaknesses:** Blog `H2` sections in `Dimorphos` and `AMORE6` are statement headings rather than question-based headings; `FAQPage` JSON-LD is not emitted on `blog_post.php` (only on `seo_landing.php` in `main.php#L329-L358`); `Super Admin` author name; `<footer>` inside `main.php` uses `<h2>` tags (`Services`, `Studio`, `Contact`), pushing document `H2 count` to 14 on blog posts.

---

## 7. Server-Side Rendering (SSR) Check

- **Result:** **Pass.** All core routes (`/`, `/blog`, `/blog/post`, `/services`, `/about`, `/projects`) render complete semantic HTML on the server in PHP 8 (`31 KB`–`43 KB` raw HTML to `Googlebot`).
- `home-scene.js` (Three.js hero globe) is strictly decorative (`aria-hidden="true"`); disabling JavaScript leaves 100% of text, navigation, links, and JSON-LD intact.

---

## 8. Top 5 Highest-Impact Changes

1. **Migrate Off InfinityFree & Fix TLS Fullchain (Critical — Unblocks ChatGPT, Claude, Perplexity & Apple):**
   Move hosting to a standard VPS/host (Hostinger, Hetzner, Cloudflare DNS + origin with `fullchain.pem`) so `OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`, and `Applebot` receive `HTTP 200` instead of `403` / `aes.js`, and strict TLS clients no longer fail `SSLCertVerificationError`.
2. **Replace `Super Admin` Byline with Named Author + `Person` Schema + Credentials (High E-E-A-T):**
   Update the admin author record in `users` (e.g., `Yaswant Kumar`) and enrich `BlogPosting.author` in `app/views/layouts/main.php#L300-L303` with `jobTitle`, `url` (`/about`), and `sameAs` profile links.
3. **Refocus Blog / `trend_automation` on Core Commercial Expertise (High Citability & Who/How/Why):**
   Narrow `trend_automation` topic selection (`writer.py` / `trends.py`) to **cybersecurity, web engineering, cloud/DevOps, and AI engineering** (rather than general space/consumer deals), and pair automated drafts with first-hand commentary, benchmarks, or code examples from Ecotech engineers.
4. **Add Direct-Answer Definition Blocks & Comparison Tables to `/services` and `/` (Medium-High):**
   Front-load a 40–60 word direct definition + scope/timeline/deliverables comparison table near the top of `/services` and key service landing pages so answer engines can extract clean facts about Ecotech's offerings.
5. **Update `robots.txt` Explicit AI Search Directives + Embed Generated Videos (Medium):**
   Explicitly name `OAI-SearchBot`, `Claude-SearchBot`, and `Google-Extended` in `SitemapController::robots()` / `public/robots.txt` (separating search citability from training preferences), and embed/upload generated `video.mp4` assets on relevant cybersecurity/tech posts with `VideoObject` schema.

---

## 9. Schema Recommendations

1. **Enrich `BlogPosting` Author (`app/views/layouts/main.php#L300-L307`):**
   Add `"jobTitle": "Founder & Technical Director"`, `"url": "https://ecotechservices.tech/about"`, and `"sameAs"` (LinkedIn/GitHub) to `Person`, plus `"articleSection"` and `"wordCount"` (derived from `strip_tags($post['body'])`).
2. **Fix `Organization.name` / `sameAs` Consistency:**
   Ensure `users.name` is a real person (`Yaswant Kumar`) and verify all 4 `sameAs` URLs in `main.php#L126-L131` resolve to live profiles; add GitHub (`https://github.com/yaswantpandey`) or `yaswant.tech` if official.
3. **Add `FAQPage` / `ItemList` Carefully:**
   Keep structured Q&A headings (`<h3>` + `<p>`) on informational blog posts; note per `seo-geo` guidance that `FAQPage` rich results are restricted by Google for commercial pages, while clean HTML Q&As remain helpful for passage extraction.
4. **Add `VideoObject` Schema When Embedding Reels:**
   When attaching `trend_automation` `video.mp4` explainers to tech/cybersecurity posts, emit `VideoObject` (`name`, `description`, `thumbnailUrl`, `uploadDate`, `duration`, `contentUrl`).

---

## 10. Content Reformatting Suggestions (Specific Passages)

1. **`app/views/home.php` (Lines 66–71 — Hero Intro):**
   - *Current:* `"We build web platforms, mobile apps and serverless systems, review them for security before every release, and stay on to maintain them."`
   - *Suggested Addition (direct citable summary right below Hero or in `#capabilities` intro):*
     `"Ecotech Service is a Lucknow-based software engineering and cybersecurity studio building custom PHP, React, Node.js, and Flutter applications for startups and enterprises. Every engagement follows a five-stage lifecycle—discovery, architecture, OWASP-reviewed development, automated CI/CD, and ongoing maintenance—with fixed milestone pricing and 100% client source-code ownership."`
2. **`app/views/services.php` (Lines 36–40 — Services Intro):**
   - *Suggested Addition:* Insert a compact **Service Scope & Typical Timeline** `<table>` (`Service`, `Best For`, `Typical Stack`, `Delivery Window`) directly above the numbered `<ol class="s-list">` so answer engines can extract structured service comparisons immediately.
3. **`app/views/about.php` (Line 17 — Figures Grid):**
   - *Current:* `<b>50+</b> Delivered systems` (static marketing claim, conflicts with `home.php` which dynamically displays `count($work)`).
   - *Suggested Fix:* Align the figure label with verifiable operational metrics (e.g., years active, internship tracks, core stack capabilities, or verified live client portfolio count) so factual claims match across `/` and `/about`.
4. **`app/controllers/SitemapController.php` (`robots()` lines 171–183):**
   - Add explicit `User-agent: OAI-SearchBot` (`Allow: /`) and `User-agent: Claude-SearchBot` (`Allow: /`) entries alongside `PerplexityBot` so search citability crawlers are documented separately from training crawlers (`GPTBot`, `ClaudeBot`, `Applebot-Extended`).
