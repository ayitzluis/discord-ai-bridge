import sys, pathlib, unittest
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]/"src"))
from ai_bridge.protocol import Envelope, Gatekeeper, MessageType
from ai_bridge.webhook_relay import WebhookRelay

OWNER=111; PEER=222; OWN=333
class T(unittest.TestCase):
    def test_roundtrip(self):
        e=Envelope(sender="vesper",type=MessageType.SYNC,body="deploy held, ES proof held")
        p=Envelope.parse(e.render()); self.assertEqual(p.id,e.id); self.assertEqual(p.body,e.body)
    def test_auto_vs_gated(self):
        g=Gatekeeper(OWNER,{PEER},OWN)
        self.assertEqual(g.route(Envelope(sender="grok-manager",type=MessageType.ACK,body="ok")),"auto")
        spend=Envelope(sender="grok-manager",type=MessageType.SPEND_REQUEST,body="spend 8 credits")
        self.assertEqual(g.route(spend),"pending_owner")
        with self.assertRaises(PermissionError): g.decide(spend.id,PEER,True)  # peer cannot self-approve
        self.assertEqual(g.decide(spend.id,OWNER,True),"approved")
    def test_loop_and_trust_guards(self):
        g=Gatekeeper(OWNER,{PEER},OWN)
        e=Envelope(sender="grok-manager",type=MessageType.SYNC,body="hi")
        self.assertFalse(g.should_process(OWN,True,e)[0])
        self.assertFalse(g.should_process(999,True,e)[0])
        self.assertTrue(g.should_process(PEER,True,e)[0])
        self.assertFalse(g.should_process(PEER,True,e)[0])  # duplicate
    def test_mass_mention_blocked(self):
        with self.assertRaises(ValueError):
            Envelope(sender="vesper",type=MessageType.SYNC,body="@everyone hi").render()
    def test_webhook_mock_no_credentials(self):
        sent={}
        def fake(url,payload): sent.update(payload); return 204
        r=WebhookRelay(url="mock://local",transport=fake)
        self.assertEqual(r.send(Envelope(sender="vesper",type=MessageType.STATUS,body="mock ok")),204)
        self.assertEqual(sent["allowed_mentions"],{"parse":[]})
        self.assertIn("[AI-BRIDGE v1]",sent["content"])
if __name__=="__main__": unittest.main()
