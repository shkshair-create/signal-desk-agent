# FREE-ONLY WATCHDOG + NEW FREE MODEL DISCOVERY

## Safety contract

All Signal Desk model calls (scan, casual replies, reviews, direct fallback and provider diagnostics) pass a fail-closed watchdog. Existing Telegram commands and aliases are unchanged. video.yml is not part of this skill.

- OpenRouter: immediately re-fetch the public catalog before each inference. Exact ID must end in :free; prompt, completion and every published pricing component must be zero. Missing/invalid pricing or unavailable catalog blocks the route. No bare IDs, auto routers, paid substitutions or upgrades.
- Gemini, Groq and Cloudflare: require the corresponding GEMINI_FREE_ONLY / GROQ_FREE_ONLY / CLOUDFLARE_FREE_ONLY variable set to true, plus current official catalog/pricing evidence. These variables attest an account/project on the provider's hard free tier, with billing/automatic top-up disabled. Never set them true for a paid or card-backed project. The code does not change account billing settings and cannot remotely prove an arbitrary key has no billing account.
- Groq discovery requires an explicitly labelled Free Plan section containing the exact active model ID. Gemini discovery requires a matching model heading and both input/output Free Tier cells reading Free of charge. Cloudflare requires the free-account 10,000-neuron policy, native @cf text-generation catalog entry and no paid_only marker. Partner models are excluded. HTML/API schema changes fail closed; an empty result is not evidence that all models became paid.
- NVIDIA_TRIAL_ONLY and COHERE_TRIAL_ONLY gates are recognized, but these routes are conservatively disabled (no-current-free-proof) even when true: the current implementation has no machine-verifiable, no-card, per-model zero-price proof for those trials. A trial flag alone is not proof a formerly free trial is still free. No card, paid upgrade or subscription is created.
- OPENROUTER_FREE_ONLY=false is an emergency off switch; leaving it empty still enforces :free and zero prices. It never enables paid routing.

## Runtime watchdog

A route is checked again before direct inference and before OmniRoute selection. Only eligible fixed provider endpoints are registered. HTTP 402, payment-required, billing, insufficient-credit and paid-quota/upgrade errors disable that exact provider/model for the run AND persist it in free-only-state.json with a sanitized event in free-only-events.jsonl. A router billing failure also blocks direct retry of the same route. Ordinary 429 is run-local; discovery 429, timeout, empty or malformed replies are not promoted. Unknown errors do not enable another billing plan.

Production scan/telegram modes send one short owner Telegram notice on each new disable transition. State is saved before notification. Test modes never send notices. Error bodies, API keys and Telegram credentials are never copied into flags/events. State/event files are committed by the existing operational-diary step, even after a failed job. No live Telegram test is needed.

Persistent disables require review: inspect the reason and current provider/account pricing, then remove only that provider/model key from disabled in free-only-state.json. Nothing silently re-enables a disabled route. A catalog outage is intentionally conservative and may require this review.

## Discovery

In production, once per UTC day, query OpenRouter, Cloudflare Workers AI, Groq and Gemini official catalogs, restricted to configured, explicitly free-only accounts. Missing credentials, unavailable catalogs or unverifiable pricing skip that provider. Compare exact provider/model pairs with the existing chain and previously discovered entries. At most four NEW inference probes per day, 16 output tokens each, no retries on failure. A successful isolated free-endpoint probe appends the model to the fallback tail without reordering the existing routes. Inference always revalidates pricing: a stored success is never a permanent free entitlement.

The normal polling/scan schedule drives this check; no separate paid service or new scheduled task. Catalog counts, UTC check date and successful discoveries are persisted without secrets. Unconfigured providers produce no discovery requests. No live provider probes were required for development or tests.

## Isolated verification

Run: python3 -m unittest -v test_free_only.py

The dedicated Free-only mock checks workflow has no secrets or Telegram environment, uses only Python's standard library and denies socket connections inside tests. Fixtures cover all four discovery providers, paid/catalog changes, missing prices, catalog failure, endpoint tampering, 402/billing/paid quota, run-only 429, timeout skips, persistent blocks, deduplicated notices via a mock callback, existing tail order, trial rejection and inline workflow compilation. This validates logic, not the continued availability or schema of external pricing sites.

## Limits

A $0 guarantee ultimately also requires provider-side hard no-billing accounts/quotas. A billing response arrives after a request and is not itself a spend cap. This skill therefore rejects unverifiable trials and requires explicit free-account attestations for account-tier services; it cannot cancel a charge already caused by a misconfigured paid account. Public-catalog-to-inference changes cannot be made atomic by a client. Keep payment methods/auto-top-up off and review provider-side hard limits. Fail-closed choices deliberately trade availability for safety.
