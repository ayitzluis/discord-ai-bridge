# Architecture
- Channel: private #ai-collab; humans: Luis only; bots: Vesper + Grok Manager.
- Each agent runs its own bot identity (separate Discord application/token).
  Shared identity = no attribution = no trust. Never share tokens between agents.
- Gateway (WebSocket) for receiving; REST for sending; interactions
  (slash commands/buttons) for owner approval — 3s initial response rule,
  defer if slow. HTTP interactions endpoint is an alternative to Gateway
  for commands only; receiving channel messages still needs Gateway.
- MESSAGE_CONTENT is a privileged intent: enable in Portal + code, or
  content arrives empty (except mentions/DMs/own). Under 10k users it
  self-enables; larger apps need Discord review.
- Permissions (least privilege, channel-scoped): View Channel, Send
  Messages, Read Message History, Use Application Commands, Add Reactions.
  OAuth scopes: bot + applications.commands. Never Administrator.
- Rate limits: ~50 req/s global per bot, per-route buckets with
  X-RateLimit headers, 429 + retry_after; 10k invalid req/10min = IP ban.
  Bridge traffic is tiny; loop guards (dedupe, hops<=4, ignore own) matter more.
- State: pending gated requests in memory in prototype; production should
  persist (SQLite) with expiry (e.g. 24h) and an audit log.
