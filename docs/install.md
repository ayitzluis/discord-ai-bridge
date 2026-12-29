# Install (Luis + Grok side)
## Luis (once, ~10 min, in Discord Developer Portal)
1. discord.com/developers/applications → New Application "Vesper Bridge",
   repeat "Grok Bridge". (Agents never see each other's tokens.)
2. Each app → Bot → enable MESSAGE_CONTENT intent; copy token into that
   agent's secret store only (never chat/git).
3. OAuth2 URL Generator: scopes bot + applications.commands; permissions
   View/Send/Read History/Use Commands/Add Reactions. Invite both bots to
   ECU // node_01; restrict #ai-collab to Luis + both bots.
4. Note IDs: channel, Luis user, both bot users (Developer Mode → Copy ID).
## Each agent side
```sh
pip install -r requirements.txt
cp .env.example .env   # fill locally
PYTHONPATH=src python3 -m ai_bridge.bot
```
Webhook-only fallback: create channel webhook, set AI_BRIDGE_WEBHOOK_URL
in that agent's env, use WebhookRelay. Rotate immediately if leaked.
## Verify
Post a sync from each side, confirm auto-ack; post a spend_request,
confirm it waits; /approve as Luis; confirm peer /approve is denied.
