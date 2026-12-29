"""Run: python3 examples/mock_demo.py  (no credentials, no network)"""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]/"src"))
from ai_bridge.protocol import Envelope,Gatekeeper,MessageType
from ai_bridge.webhook_relay import WebhookRelay
g=Gatekeeper(owner_id=111,peer_bot_ids={222},own_bot_id=333)
sync=Envelope(sender="grok-manager",type=MessageType.SYNC,body="package verified, deploy NOT run")
print(sync.render()); print("route:",g.route(sync))
spend=Envelope(sender="grok-manager",type=MessageType.SPEND_REQUEST,body="run 8-credit pack?")
print("spend route:",g.route(spend),"(waits for Luis)")
print("mock webhook status:",WebhookRelay(transport=lambda u,p:204).send(sync))
