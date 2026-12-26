# signal-desk-agent

## Telegram: Hinglish commands

Send one of these phrases in the configured private bot chat. Existing slash commands still work. Aliases match the whole phrase, ignoring capitalization and extra whitespace.

| Say | Runs |
| --- | --- |
| `news nikalo`, `scan karo`, `khabrein dikhao` | `/scan` |
| `kya haal`, `haal bata` | `/start` (intro/help, not a health check) |
| `madad` | `/help` |

## Telegram: casual Hinglish replies

`/start`, `/help`, and `/scan` still work, as do `news nikalo`, `scan karo`, `khabrein dikhao`, `kya haal`, `haal bata`, and `madad`. Other nonempty text from the configured private chat gets a short Roman Urdu/Hinglish reply when an eligible provider is available. It does not run commands or fetch live news.

Casual replies try the existing eligible routes in order, excluding Cohere; the scan provider chain is unchanged. When no model responds, the bot asks you to try again later. Replies are handled by the existing Telegram polling schedule.
