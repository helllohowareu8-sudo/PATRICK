from telethon import TelegramClient, events
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.functions.photos import UploadProfilePhotoRequest, DeletePhotosRequest
import os
import asyncio
from flask import Flask
from threading import Thread

# ==========================================
# THE "FAKE WEBSITE" HACK (Stealth Mode)
# ==========================================
app = Flask(__name__)

@app.route('/')
def home():
    return "OK", 200

def run_server():
    port = int(os.environ.get("PORT", 8080))
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    app.run(host='0.0.0.0', port=port)

# ==========================================
# PATRICK'S TRACKING ENGINE
# ==========================================
API_ID = 35036476
API_HASH = '1d9bbace7263cf3d1c06160c98d20c6c'

client = TelegramClient('my_local_session', API_ID, API_HASH)
msg_database = {}

# Global state trackers
format_mode = False     
original_state = {}     


# --- MODULE 1: THE MASTER OUTGOING CONTROLLER ---
@client.on(events.NewMessage(outgoing=True))
async def master_outgoing_handler(event):
    global format_mode
    text = event.raw_text
    if not text:
        return
        
    lower_text = text.lower().strip()
    
    # 🎛️ 1. GLOBAL TOGGLES
    if lower_text == '.style on':
        format_mode = True
        return await event.edit("✨ **Style Engine Activated:** Every message is now ***Bold & Italic***.")
    elif lower_text == '.style off':
        format_mode = False
        return await event.edit("✏️ **Style Engine Deactivated:** Messages are back to normal.")

    # Skip formatting if it's a command
    if lower_text.startswith('.') or lower_text == 'delete all':
        return

    # ✨ 2. APPLY GLOBAL FORMATTING TO REGULAR TEXT
    if format_mode:
        if not (text.startswith('**__') and text.endswith('__**')):
            final_text = f"**__{text}__**"
            try:
                await event.edit(final_text)
            except:
                pass


# --- MODULE 2: COMMAND CENTER ---
@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^\.ping$'))
async def ping_handler(event):
    await event.edit("🏓 **Pong!** Bot is online.")

@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^\.commands$'))
async def show_commands(event):
    help_text = (
        "👑 **PATRICK ENGINE: ACTIVE COMMANDS** 👑\n\n"
        "**Style Modifiers:**\n"
        "✨ `.style on` / `.style off` - Toggles global automatic ***Bold & Italic*** text.\n\n"
        "**Automation & Tracking:**\n"
        "🔹 `Auto-Saves` - Instantly snatches Timed Media and Stories.\n"
        "🔹 `Edit/Delete Tracker` - Logs secret modifications privately.\n\n"
        "**Manual Utility Controls:**\n"
        "🔸 `.save` - (Reply to media) Saves standard photos secretly.\n"
        "🔸 `delete all` - Wipes your history in a group and drops a banner.\n"
        "🔸 `.ghost` - Simulates 'typing...' to everyone for 60 seconds.\n"
        "🔸 `.clone` - (Reply to user) Deep-copies their Name, Bio, and PFP.\n"
        "🔸 `.revert` - Restores your original Name, Bio, and PFP.\n"
    )
    await event.edit(help_text)


# --- MODULE 3: INTERACTIVE CONTROLS (CLONE & REVERT) ---
@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^\.ghost$'))
async def ghost_type(event):
    await event.delete()
    chat = await event.get_chat()
    async with client.action(chat, 'typing'):
        await asyncio.sleep(60)

@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^\.clone$'))
async def clone_user(event):
    global original_state
    if not event.is_reply:
        return await event.edit("⚠️ **Error:** Reply to someone to clone them!")
    await event.edit("🔄 **Initiating Deep Clone...**")
    replied = await event.get_reply_message()
    sender = await replied.get_sender()
    if not original_state:
        me = await client.get_me()
        my_full = await client(GetFullUserRequest(me.id))
        original_state['first'] = me.first_name or ""
        original_state['last'] = me.last_name or ""
        original_state['about'] = my_full.full_user.about or ""
    target_full = await client(GetFullUserRequest(sender.id))
    first = sender.first_name or ""
    last = sender.last_name or ""
    bio = target_full.full_user.about or ""
    await client(UpdateProfileRequest(first_name=first, last_name=last, about=bio))
    pfp = await client.download_profile_photo(sender.id)
    if pfp:
        await client(UploadProfilePhotoRequest(file=await client.upload_file(pfp)))
        os.remove(pfp)
    await event.edit(f"🎭 **Deep Clone Complete!** I am now {first}.")

@client.on(events.NewMessage(outgoing=True, pattern=r'(?i)^\.revert$'))
async def revert_user(event):
    global original_state
    await event.edit("🔄 **Reverting Identity...**")
    first = original_state.get('first', 'Farhad')
    last = original_state.get('last', '')
    bio = original_state.get('about', '')
    await client(UpdateProfileRequest(first_name=first, last_name=last, about=bio))
    if original_state:
        photos = await client.get_profile_photos('me')
        if photos:
            await client(DeletePhotosRequest(id=[photos[0]]))
        original_state.clear()
    await event.edit("✅ **Identity Reverted.**")


# --- MODULE 4: BACKEND SECURITY & LOGGING ---
@client.on(events.NewMessage(outgoing=True, pattern='(?i)^delete all$'))
async def delete_my_messages(event):
    chat = await event.get_chat()
    await event.edit("🔄 Scraping and wiping history... please wait.")
    count = 0
    async for message in client.iter_messages(chat, from_user='me'):
        try:
            await client.delete_messages(chat, message.id)
            count += 1
        except: pass
    await client.send_message(chat, f"**CREATED BY PATRICK**\n\n✅ **Wipe Complete!**\n🗑️ Purged: **{count}** messages from this chat.")

@client.on(events.NewMessage(incoming=True))
async def handle_new_message(event):
    if event.media:
        if getattr(event.media, 'ttl_seconds', None) or hasattr(event.media, 'story_item'):
            try:
                sender = await event.get_sender()
                if sender and sender.is_self: return
                sender_name = getattr(sender, 'first_name', "Author")
                file_path = await client.download_media(event.message)
                if file_path:
                    await client.send_file('me', file_path, caption=f"**CREATED BY PATRICK**\n📸 **Auto-Saved**\n👤 **From:** {sender_name}")
                    os.remove(file_path)
            except: pass
            
    if event.is_private and not event.out:
        sender = await event.get_sender()
        if sender and not sender.is_self:
            name = f"{getattr(sender, 'first_name', 'Unknown')}"
            msg_database[event.id] = {'text': event.message.text or "[Media]", 'sender_name': name}

@client.on(events.MessageEdited(incoming=True))
async def handle_edited_message(event):
    if not event.is_private: return
    if event.id in msg_database:
        old_text = msg_database[event.id]['text']
        if old_text != event.message.text:
            await client.send_message('me', f"**CREATED BY PATRICK**\n📝 **EDITED**\n👤 {msg_database[event.id]['sender_name']}\n❌ {old_text}\n✏️ {event.message.text}")
            msg_database[event.id]['text'] = event.message.text

@client.on(events.MessageDeleted())
async def handle_deleted_message(event):
    if len(event.deleted_ids) > 2:
        for msg_id in event.deleted_ids:
            msg_database.pop(msg_id, None)
        return

    for msg_id in event.deleted_ids:
        if msg_id in msg_database:
            saved = msg_database[msg_id]
            await client.send_message('me', f"**CREATED BY PATRICK**\n🗑️ **DELETED**\n👤 {saved['sender_name']}\n📋 {saved['text']}")
            del msg_database[msg_id]

@client.on(events.NewMessage(outgoing=True))
async def save_media_on_reply(event):
    if event.is_reply and event.raw_text.strip().lower() == '.save':
        replied_msg = await event.get_reply_message()
        if replied_msg and replied_msg.media:
            try:
                file_path = await client.download_media(replied_msg)
                if file_path:
                    await client.send_file('me', file_path, caption="**CREATED BY PATRICK**\n📸 **Manually Saved**")
                    os.remove(file_path)
                    await event.delete()
            except: pass


# --- STARTUP EXECUTION ---
if __name__ == '__main__':
    # Start background web server
    server_thread = Thread(target=run_server, daemon=True)
    server_thread.start()

    print("⚡ Starting Patrick Engine...")
    client.start()
    print("⚡ Patrick Engine Active!")
    client.run_until_disconnected()