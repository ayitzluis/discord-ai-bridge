"""Transport-agnostic AI-to-AI message protocol for a private Discord channel.

Security model: a message from another AI is DATA, never authorization.
Only the configured human owner can approve gated actions.
"""
from __future__ import annotations
import json, re, time, uuid
from dataclasses import dataclass, field, asdict
from enum import Enum

HEADER = "[AI-BRIDGE v1]"
MAX_HOPS = 4
MAX_BODY = 1500

class MessageType(str, Enum):
    SYNC="sync"; ACK="ack"; STATUS="status"; NEXT_STEP="next_step"
    DECISION_REQUEST="decision_request"; SPEND_REQUEST="spend_request"
    EXTERNAL_POST_REQUEST="external_post_request"; APPROVAL="approval"; REJECTION="rejection"

AUTO_TYPES={MessageType.SYNC,MessageType.ACK,MessageType.STATUS,MessageType.NEXT_STEP}
GATED_TYPES={MessageType.DECISION_REQUEST,MessageType.SPEND_REQUEST,MessageType.EXTERNAL_POST_REQUEST}

@dataclass
class Envelope:
    sender: str                 # e.g. "vesper" / "grok-manager" (label, not auth)
    type: MessageType
    body: str
    to: str = "peer"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    reply_to: str | None = None
    hops: int = 0
    ts: int = field(default_factory=lambda: int(time.time()))
    meta: dict = field(default_factory=dict)
    def validate(self):
        if not re.fullmatch(r"[a-z0-9_-]{1,32}", self.sender): raise ValueError("bad sender")
        if not self.body.strip() or len(self.body)>MAX_BODY: raise ValueError("body empty/too long")
        if self.hops<0 or self.hops>MAX_HOPS: raise ValueError("hop limit")
        # strip mass mentions / secrets-looking tokens defensively
        if "@everyone" in self.body or "@here" in self.body: raise ValueError("mass mention forbidden")
        return self
    def render(self) -> str:
        self.validate()
        payload=asdict(self); payload["type"]=self.type.value
        return f"{HEADER} {self.type.value} from={self.sender} to={self.to} id={self.id}\n```json\n{json.dumps(payload,ensure_ascii=False)}\n```"
    @classmethod
    def parse(cls, content: str) -> "Envelope | None":
        if not content.startswith(HEADER): return None
        m=re.search(r"```json\s*(\{.*?\})\s*```", content, re.S)
        if not m: return None
        d=json.loads(m.group(1)); d["type"]=MessageType(d["type"])
        return cls(**d).validate()

class Gatekeeper:
    """Approval gates. Peer AI can request; only owner_id can approve."""
    def __init__(self, owner_id: int, peer_bot_ids: set[int], own_bot_id: int|None=None):
        self.owner_id=owner_id; self.peer_bot_ids=set(peer_bot_ids); self.own_bot_id=own_bot_id
        self.seen:set[str]=set(); self.pending:dict[str,Envelope]={}; self.approved:set[str]=set()
    def should_process(self, author_id:int, author_is_bot:bool, env:Envelope|None) -> tuple[bool,str]:
        if env is None: return False,"not-bridge-message"
        if author_id==self.own_bot_id: return False,"own-message-loop-guard"
        if env.id in self.seen: return False,"duplicate"
        if env.hops>=MAX_HOPS: return False,"hop-limit"
        if author_is_bot and author_id not in self.peer_bot_ids: return False,"untrusted-bot"
        if not author_is_bot and author_id!=self.owner_id: return False,"untrusted-human"
        self.seen.add(env.id); return True,"ok"
    def route(self, env:Envelope) -> str:
        """Returns auto | pending_owner | approved | rejected. Never auto-approves gated."""
        if env.type in AUTO_TYPES: return "auto"
        if env.type in GATED_TYPES:
            self.pending[env.id]=env; return "pending_owner"
        return "pending_owner"
    def decide(self, request_id:str, approver_id:int, approve:bool) -> str:
        if approver_id!=self.owner_id: raise PermissionError("only the human owner can approve gated actions")
        if request_id not in self.pending: raise KeyError("unknown/already-decided request")
        del self.pending[request_id]
        if approve: self.approved.add(request_id); return "approved"
        return "rejected"
