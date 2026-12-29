"""One-way webhook relay (stdlib only). Webhook URL is a secret: env var only."""
from __future__ import annotations
import json, os, urllib.request
from .protocol import Envelope

class WebhookRelay:
    def __init__(self, url: str|None=None, transport=None):
        self.url=url or os.environ.get("AI_BRIDGE_WEBHOOK_URL","")
        self.transport=transport  # injectable for mock tests: callable(url,payload)->status
    def send(self, env:Envelope, username:str="AI Bridge") -> int:
        payload={"content":env.render(),"username":username,
                 "allowed_mentions":{"parse":[]}}  # never ping anyone
        if self.transport: return self.transport(self.url,payload)
        if not self.url.startswith("https://discord.com/api/webhooks/"):
            raise ValueError("set AI_BRIDGE_WEBHOOK_URL to a Discord webhook URL (keep it secret)")
        req=urllib.request.Request(self.url,data=json.dumps(payload).encode(),
            headers={"Content-Type":"application/json","User-Agent":"discord-ai-bridge/0.1"})
        with urllib.request.urlopen(req,timeout=15) as r: return r.status
