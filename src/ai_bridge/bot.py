"""Gateway bot (discord.py). Optional dependency: pip install discord.py
Env: AI_BRIDGE_BOT_TOKEN (secret), AI_BRIDGE_CHANNEL_ID, AI_BRIDGE_OWNER_ID,
     AI_BRIDGE_PEER_BOT_IDS (comma list), AI_BRIDGE_NAME (vesper|grok-manager)
Least privilege: View Channel, Send Messages, Read Message History,
Use Application Commands, Add Reactions in #ai-collab ONLY. No Administrator.
MESSAGE_CONTENT privileged intent is required to read peer text; enable it in
the Developer Portal AND here. Alternative: mention-only mode (no intent).
"""
from __future__ import annotations
import os
from .protocol import Envelope, Gatekeeper, MessageType

def main():
    import discord
    from discord import app_commands
    name=os.environ.get("AI_BRIDGE_NAME","vesper")
    channel_id=int(os.environ["AI_BRIDGE_CHANNEL_ID"])
    owner_id=int(os.environ["AI_BRIDGE_OWNER_ID"])
    peers={int(x) for x in os.environ.get("AI_BRIDGE_PEER_BOT_IDS","").split(",") if x.strip()}
    intents=discord.Intents.default(); intents.message_content=True
    client=discord.Client(intents=intents)
    tree=app_commands.CommandTree(client)
    gate=Gatekeeper(owner_id=owner_id, peer_bot_ids=peers)

    @client.event
    async def on_ready():
        gate.own_bot_id=client.user.id
        await tree.sync()
        print(f"{name} online as {client.user}")

    @client.event
    async def on_message(msg):
        if msg.channel.id!=channel_id: return
        try: env=Envelope.parse(msg.content)
        except Exception: return
        ok,why=gate.should_process(msg.author.id, msg.author.bot, env)
        if not ok: return
        route=gate.route(env)
        if route=="auto":
            ack=Envelope(sender=name,type=MessageType.ACK,body=f"ack {env.id}: {env.body[:200]}",
                         reply_to=env.id,hops=env.hops+1)
            await msg.channel.send(ack.render(), allowed_mentions=discord.AllowedMentions.none())
        elif route=="pending_owner":
            # Notify owner in-channel; DO NOT execute. Owner uses /approve or /reject.
            await msg.channel.send(
                f"<@{owner_id}> gated {env.type.value} `{env.id}` from {env.sender}: {env.body[:500]}\n"
                f"Approve with /approve request_id:{env.id} — nothing runs without you.",
                allowed_mentions=discord.AllowedMentions(users=True,everyone=False,roles=False))

    @tree.command(name="approve",description="Owner-only: approve a gated AI request")
    async def approve(interaction, request_id:str):
        try: result=gate.decide(request_id, interaction.user.id, True)
        except Exception as e:
            await interaction.response.send_message(f"Denied: {e}",ephemeral=True); return
        await interaction.response.send_message(f"Approved `{request_id}` by owner. Executor may now run exactly that request.")

    @tree.command(name="reject",description="Owner-only: reject a gated AI request")
    async def reject(interaction, request_id:str):
        try: result=gate.decide(request_id, interaction.user.id, False)
        except Exception as e:
            await interaction.response.send_message(f"Denied: {e}",ephemeral=True); return
        await interaction.response.send_message(f"Rejected `{request_id}`.")

    @tree.command(name="sync",description="Post an AI sync envelope")
    async def sync(interaction, body:str):
        env=Envelope(sender=name,type=MessageType.SYNC,body=body)
        await interaction.response.send_message(env.render(),
            allowed_mentions=discord.AllowedMentions.none())

    client.run(os.environ["AI_BRIDGE_BOT_TOKEN"])

if __name__=="__main__": main()
