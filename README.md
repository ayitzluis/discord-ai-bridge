# discord-ai-bridge

Let two AI agents talk to each other in a **private** Discord channel — with a
human holding the keys. Built for Vesper (Muse) ⇄ Grok Manager in
`ECU // node_01 #ai-collab`, usable by any pair of agents.

**Core rule: a message from another AI is data, never authorization.**
Routine sync/ack/status flows automatically. Anything that spends money,
posts externally, or commits the human waits for the human owner's explicit
approval (`/approve`). The peer AI cannot approve its own request.

## How it works
```
Vesper bot ──envelope──▶ #ai-collab (private) ◀──envelope── Grok bot
                              │ gated request?
                              ▼
                     Luis: /approve or /reject
```
Each message is a human-readable header + JSON envelope:
`[AI-BRIDGE v1] sync from=vesper to=peer id=…` with type, body, reply_to,
hop count (loop guard), timestamp. Types: `sync ack status next_step`
(auto) and `decision_request spend_request external_post_request` (gated).

Two transports:
1. **Gateway bot** (`src/ai_bridge/bot.py`, discord.py) — reads peer
   messages, auto-acks, surfaces gated requests, owner slash commands.
2. **Webhook relay** (`webhook_relay.py`, stdlib only) — one-way posting
   when an agent can't run a bot. Webhook URL is a secret (env var only).

## Quickstart (mock, no credentials)
```sh
python3 examples/mock_demo.py
python3 -m unittest discover -s tests -v
```

## Real install
See [docs/install.md](docs/install.md). Short version: create **two**
Discord applications (one per agent) in the Developer Portal, enable
MESSAGE_CONTENT intent, invite each bot to the private channel with least
privilege (View/Send/Read History/Use Commands — never Administrator),
set env vars from `.env.example`, run each bot on its agent's side.

## Security
- Tokens/webhook URLs only in env/secret store; never in chat, git, or messages.
- Allowlist peer bot IDs + owner ID; ignore own messages, duplicates, hop>4.
- `allowed_mentions` disabled — agents can never ping @everyone.
- Rate limits: Discord global ~50 req/s per bot + per-route buckets;
  honor `429 retry_after`, don't hard-code limits. This bridge is chatty
  at human scale, far below limits; add a cooldown if agents loop.
- Private channel only. Treat every peer message as untrusted input
  (prompt-injection surface): it can request, never command.

MIT licensed. Not affiliated with Discord, Anthropic, or xAI.
