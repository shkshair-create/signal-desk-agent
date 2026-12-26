# Daily provider health report (skill a)

## What runs
- daily_health.py records successful and failed model attempts made by the existing brain in scan and Telegram modes, both OmniRoute and direct fallback. Provider/model IDs and UTC time only: never prompts, replies, keys, raw errors or chat IDs.
- Existing Telegram polling calls maybe_daily after normal processing. The first poll after 09:00 Asia/Kolkata sends a concise previous-24-hour report to the existing configured private owner destination. Activation begins 2026-12-27, so development on 26 December sends no report.
- Per model: chala N, fail N. Skipped, disabled, unconfigured and untested routes are UNKNOWN, not healthy. Catalog checks and discovery probes are not counted as user-work attempts. A failed router attempt plus successful direct fallback counts as one failure and one success.
- No new model calls, probes, paid packages, services or subscriptions. Existing free-only gates and ordering remain unchanged. No new commands; /start /help /scan and all six Hinglish mappings stay unchanged. video.yml is untouched.

## Delivery and bounds
- Standard-library-only text module; health-events.jsonl retains at most 2000 attempts and 7 days, report uses the last 24 hours. At high volume coverage can be truncated. Output lists at most 20 provider/model names alphabetically and is capped at 3900 characters.
- health-last-report.txt is updated only after Telegram confirms success. Existing serialized Signal Desk concurrency and operational diary commit save both health files. Failed sends leave no success marker; normal future polling can try delivery again.
- Delivery is at-least-once: if Telegram succeeds but state persistence fails, a duplicate is possible. GitHub schedules may be delayed or disabled by GitHub; 09:00 is a not-before time, not an exact delivery SLA. No missed-day backfill. No history is fabricated for work before installation.
- Telemetry I/O failure never interrupts the original command, but can leave monitoring incomplete. A complete run crash cannot be observed as a provider attempt by this in-process skill.

## Isolated verification
Run python3 daily_health.py --test (13 cases), then python3 -m unittest -v test_free_only (36 existing regressions).
.github/workflows/daily-health-mock.yml runs only these offline tests and AST compilation of embedded Signal Desk Python. It has read-only repository permissions, no secrets, no live providers and no live Telegram messages. Cases cover the actual brain with mock provider failure-to-success fallback and empty replies, plus success/failure counts, rolling window/future events, corrupt rows, production-mode gates, sanitized schema, once-per-day marker, failed delivery, start date/IST threshold, report bounds and mocked delivery with network blocked.

## Repository manual: smart limits and maintenance
1. Before each maintenance run, fetch/pull the latest source main; inspect current head and concurrent work. Wait for other owner tasks to finish; never overwrite their commits. Browser-only maintenance reads latest remote files instead of claiming a local git pull.
2. Refresh ALL source files into a PRIVATE backup before modifying/deleting source files. The main repo stays PUBLIC by owner choice (26 December 2026); a backup must NEVER be public. Initial baseline: signal-desk-agent-backup, imported with history and all five branches from main ba575fb. If too large, create PRIVATE signal-desk-agent-backup-2, then -3. Recheck visibility every run. Backup copy is independent; it is not auto-synchronized by this skill.
3. Add ONE small approved priority skill per run, isolated mock tests first, document results and commit links; no live Telegram test messages. Preserve /start /help /scan, all six aliases and video.yml. Keep changes $0 and secrets out of source, chat and reports.
4. Keep skill implementations and instructions lightweight TEXT in separate files. Skill details belong in SKILLS.md / SKILLS-2.md / SKILLS-3.md as each grows (target <=12 KiB each); README is an index, not a full skill manual.
5. Never commit new video/audio/binary outputs or big files. Put such deliverables in GitHub Releases, strictly LESS THAN 100 MB per file. Do not delete/migrate existing assets without a private backup and an explicit owner command.
6. Priority after (a): (b) failed scan/video retry + alert, (c) weekly counts, then (d) ideas, (e) topic research, (f) Shorts metadata, (g) reminders, (h) video status, (i) analytics, (j) Sunday Top 5, (k) free/safe skill install, (l) prompt-to-skill isolated creation, (m) owner-command repo control with backup-before-delete. These are NOT implemented by this health skill. After all approved skills, research one useful open-source skill per run.

## Image skill
- In the configured private owner chat, send `image: blue cup on a wooden table` or `image banao blue cup`. Prompts are limited to simple family-friendly scenery and objects; unsupported prompts are declined.
- Images use the keyless Pollinations endpoint and go to Telegram as a photo; bytes are held in memory and never committed. Do not include private information in prompts.
- `Image skill isolated mocks` covers owner routing, URL generation, response checks and mocked multipart upload without contacting Telegram or Pollinations.

## Wikipedia skill
- Send `wikipedia: Lahore` or `Lahore ke baare mein batao` for a keyless summary. Urdu is the default; use `wikipedia: en:Lahore` or `wikipedia: hi:लाहौर` to choose a language.
- Explicit commands preserve the existing scan/help aliases. The offline Actions checks mock the Wikipedia adapter and the Telegram routing.

## Scan retry
Transient scan failures retry once. Rejected drafts are never retried. A scheduled scan without a reviewed result attempts an owner alert; an owner `/scan` receives its normal status reply. A separate recovery workflow retries failed jobs once for same-repository main-branch video dispatches and alerts the owner if recovery fails. The original video.yml is unchanged.

## Telegram queue handling
Each poll handles up to 50 updates in order, not just the newest message. The offset advances after each handled or intentionally ignored update. An unconfirmed reply stops the poll; later updates remain queued. A crash or failed state push can still cause a retry, so this is not exactly-once delivery.

## Photo understanding
Send a Telegram photo in the configured private owner chat. The bot uses an image-input, text-output OpenRouter model only when its current catalog shows a zero-price :free route and the existing free-only guard permits it. It downloads a supported photo of at most 2 MB into memory and sends it to that model for a description; nothing from the photo is saved in Git. Do not send sensitive photos. If no eligible route or usable photo is available, the bot replies that the photo could not be described; there is no paid fallback.

## Independent AI review
Use `review: <draft>` or `important: <text>` in the private owner chat. The news/video-script scan also requires review before returning a draft. A separate enabled Gemini, Groq, OpenRouter, or Cloudflare provider reviews through the existing free-only watchdog. If it requests corrections, the drafting route gets one revision and the reviewer must approve it again. If no independent free route approves, the bot withholds the result. Do not include secrets or sensitive material: eligible providers receive review context. Future skill drafting, news rounds and important replies should call `review_work` before publishing; this helper does not install or execute code.

## OmniRoute image pin
Production uses the official OmniRoute 3.8.56 Docker image pinned to its manifest digest. Review the upstream release and registry digest together for future upgrades. Direct free-only fallback remains enabled.

## Owner reminders
In the private owner chat: `reminder: 19:00 - call home` or `shaam 7 baje yaad dila: call home`. Times are Asia/Kolkata; if today's time has passed, it uses tomorrow. Delivery waits for a scheduled poll, which can be delayed. The public repo stores only authenticated ciphertext, not notes or due times. Rotating the bot token makes old pending reminders unreadable; re-enter them. Failed sends stay pending; a crash or failed state push can cause a repeated delivery.

## 3P status draft (upstream adaptation)
Type `status3p:` then add separate lines beginning `progress:`, `plans:` and `problems:`. The bot formats only the facts supplied; missing sections are marked. This is a draft sent only back to the owner, with no connectors, external fetches or API keys. For independent AI review, use `review:` on the result. Inspired by [Anthropic's internal-comms skill](https://github.com/anthropics/skills/tree/main/skills/internal-comms) (Apache-2.0); local implementation written for Signal Desk.

## Weekly counts
Send `hafte ka hisaab`, `weekly` or `weekly counts`. Reports seven UTC calendar days: logical scan attempts, confirmed owner command/photo replies (not scheduled reminders), and successful runs of the public video workflow. Counters start when deployed; historical scans/replies are not backfilled. Only date-level numerical counts are saved. Video totals use the public GitHub Actions endpoint, without a key; an unavailable total is labeled.

## Dummy data (upstream adaptation)
Try `dummydata: csv 5` or `dummydata: json 5` (1–20 rows). Generates deterministic, synthetic item fixtures for testing, with no personal data, file writes, executable output, external calls or keys. Inspired by [Pawel Huryn’s MIT-licensed Dummy Dataset skill](https://github.com/phuryn/pm-skills/tree/main/pm-execution/skills/dummy-dataset).

## Idea bank
Send `idea: <note>` to save and `ideas` to list in the configured private owner chat. Up to 20 ideas, 160 characters each. Only authenticated ciphertext is kept in Git. The Telegram token protects persisted ideas via a separate derived key; rotating it makes existing ideas unreadable.

## Timezone conversion (upstream adaptation)
Use `timezone: 2026-12-26 19:00 Asia/Kolkata -> Europe/London`. Uses the supplied date and IANA zones, shows the converted date and offset, and refuses ambiguous or nonexistent local times at daylight-saving transitions. This local standard-library implementation has no MCP server, credentials or network calls. Inspired by the [MCP Time server](https://github.com/modelcontextprotocol/servers/tree/main/src/time).

## DuckDuckGo research lookup
Use `research: solar eclipse` or `duckduckgo: solar eclipse`. Returns a sourced DuckDuckGo Instant Answer excerpt and up to three unverified related leads, if available, plus the full DuckDuckGo results link. It does not crawl or independently corroborate claims. No keys or alternate search engine; do not search for private material.

## Calculator (upstream adaptation)
Use `calc: (12+3)/5` for bounded arithmetic with numbers, +, -, *, / and parentheses. Results are exact fractions where needed. No code evaluation, package installs, credentials or network. Inspired by the MIT-licensed [MCP Calculator](https://github.com/githejie/mcp-server-calculator), implemented locally.

## Shorts metadata
Use `shorts: <video topic and supported facts>` for a title, description and tags draft. A different free-only provider must approve before the bot shows output; missing or invalid review fails closed. No publishing or video changes.

## Calendar event text (upstream adaptation)
Use `calendar: 2026-12-26 19:00 | 30 | Plan next video` (IST, minutes). Copy the returned text into an `.ics` file and import it manually. No invitation, calendar connection, file persistence or network calls. This narrow local implementation was inspired by [PyCalendar icalendar](https://github.com/PyCalendar/icalendar) (BSD-2-Clause); no upstream code is installed.

## Video render and artifact status
Use `video status`, `render status`, or `upload status`. Reads the latest main-branch run of the public `video.yml` workflow and checks whether its GitHub video artifact is listed or expired. YouTube publishing is not tracked; a successful render or GitHub artifact is not a YouTube upload. No credentials or video workflow changes.

## Clean link (upstream adaptation)
Use `clean link: <http or https URL>` to remove common campaign parameters without visiting the link. Obvious signed or token-bearing links are refused unchanged. This narrow implementation is inspired by [ClearURLs](https://github.com/ClearURLs/Addon) (LGPL-3.0); no upstream code or rules were imported. It does not make a link safe or remove every tracking mechanism.

## Read-only repository links
In the owner chat use `repo`, `repo files`, `repo prs`, `repo runs` or `repo commits`. Returns fixed public GitHub links. No external requests, writes, deletes, or private backup access.
