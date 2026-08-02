import json
import os
from telegram import Update, ChatPermissions
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==========================================
# ⚙️ SIRF YAHAN APNA BOT TOKEN DAALEIN
# ==========================================
BOT_TOKEN = "8913232032:AAGaw9mZ92sYoPrXfZJt_-QQfIurBdL66-A"
# ==========================================

DATA_FILE = "data.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        default_data = {"welcome_messages": {}, "keywords": {}, "ban_words": {}}
        save_data(default_data)
        return default_data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "ban_words" not in data:
                data["ban_words"] = {}
            return data
    except Exception:
        return {"welcome_messages": {}, "keywords": {}, "ban_words": {}}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


async def is_user_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat = update.effective_chat
    user = update.effective_user

    if chat.type == "private":
        return False

    try:
        member = await chat.get_member(user.id)
        return member.status in ["creator", "administrator"]
    except Exception:
        return False


async def get_target_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.reply_to_message:
        return update.message.reply_to_message.from_user
    return None


# ==========================================
# 🤖 START & HELP COMMANDS
# ==========================================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == "private":
        await update.message.reply_text(
            "👋 Hello! I am your group management & auto-reply bot.\n\n"
            "❌ **I cannot work in private chats or DMs!**\n\n"
            "➕ Please add me to your Telegram group and make me an **Administrator**.",
            parse_mode="Markdown",
        )
    else:
        await update.message.reply_text(
            "🤖 Bot is active and running in this group! Use `/help` to see all available commands.",
            parse_mode="Markdown",
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == "private":
        await update.message.reply_text("❌ I only work inside groups!")
        return

    help_text = (
        "🛠️ **Group Admin Commands List:**\n\n"
        "✨ **Welcome & Auto-Reply:**\n"
        "• `/setwelcomemessage <text>` - Set welcome message\n"
        "• `/delwelcomemessage` - Delete welcome message\n"
        "• `/addkeywords <word> <reply>` - Set keyword reply\n"
        "• `/delkeywords <word>` - Delete a keyword\n\n"
        "🚫 **Banned Words & Filter:**\n"
        "• `/setbanwords word1, word2` - Set restricted words\n"
        "• `/listbanwords` - View all set banned words\n\n"
        "⚡ **Moderation & Bulk Delete:**\n"
        "• `/purge <number>` - Delete specific number of recent messages\n"
        "• `/warnuser <reason>` - Warn a user with reason\n"
        "• `/ban` - Ban user\n"
        "• `/kick` - Kick user\n"
        "• `/mute` - Mute user\n"
        "• `/unmute` - Unmute user\n"
        "• `/pin` - Pin message\n"
        "• `/unpin` - Unpin message\n"
        "• `/info` - Group info\n"
        "• `/help` - Show help"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


# ==========================================
# 🧹 PURGE & MODERATION COMMANDS
# ==========================================

async def purge_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("⚠️ Usage: `/purge <number>` (Example: `/purge 14`)", parse_mode="Markdown")
        return

    count = int(context.args[0])
    if count < 1 or count > 100:
        await update.message.reply_text("⚠️ You can purge between 1 and 100 messages at a time.")
        return

    chat_id = update.effective_chat.id
    current_msg_id = update.message.message_id

    deleted_count = 0
    try:
        await update.message.delete()
    except Exception:
        pass

    for i in range(count):
        msg_id_to_delete = current_msg_id - i
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=msg_id_to_delete)
            deleted_count += 1
        except Exception:
            continue

    notify_msg = await context.bot.send_message(
        chat_id=chat_id,
        text=f"🧹 Successfully deleted {deleted_count} messages."
    )
    import asyncio
    await asyncio.sleep(3)
    try:
        await notify_msg.delete()
    except Exception:
        pass


async def set_ban_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    text = " ".join(context.args)

    if not text:
        await update.message.reply_text("⚠️ Usage: `/setbanwords badword1, badword2, badword3`", parse_mode="Markdown")
        return

    words = [w.strip().lower() for w in text.split(",") if w.strip()]

    data = load_data()
    data["ban_words"][chat_id] = words
    save_data(data)

    await update.message.reply_text(f"✅ Successfully set {len(words)} banned words for this group!")


async def list_ban_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    data = load_data()

    words = data["ban_words"].get(chat_id, [])
    if not words:
        await update.message.reply_text("ℹ️ No banned words are currently set for this group.")
        return

    formatted_words = ", ".join(words)
    await update.message.reply_text(f"🚫 **Banned Words List:**\n\n{formatted_words}", parse_mode="Markdown")


async def warn_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    target_user = await get_target_user(update, context)
    if not target_user:
        await update.message.reply_text("⚠️ Please **reply** to the message of the user you want to warn!", parse_mode="Markdown")
        return

    reason = " ".join(context.args) if context.args else "No reason provided"
    user_mention = f"@{target_user.username}" if target_user.username else f"[{target_user.first_name}](tg://user?id={target_user.id})"

    await update.message.reply_text(
        f"⚠️ {user_mention}, you have been warned!\n📌 **Reason:** {reason}",
        parse_mode="Markdown"
    )


async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    target_user = await get_target_user(update, context)
    if not target_user:
        await update.message.reply_text("⚠️ Please **reply** to the message of the user you want to ban!", parse_mode="Markdown")
        return

    chat = update.effective_chat
    try:
        await chat.ban_member(target_user.id)
        await update.message.reply_text(f"🔨 Successfully banned @{target_user.username or target_user.first_name}!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to ban. Error: {e}")


async def kick_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    target_user = await get_target_user(update, context)
    if not target_user:
        await update.message.reply_text("⚠️ Please **reply** to the message of the user you want to kick!", parse_mode="Markdown")
        return

    chat = update.effective_chat
    try:
        await chat.ban_member(target_user.id)
        await chat.unban_member(target_user.id)
        await update.message.reply_text(f"👢 Successfully kicked @{target_user.username or target_user.first_name}!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to kick. Error: {e}")


async def mute_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    target_user = await get_target_user(update, context)
    if not target_user:
        await update.message.reply_text("⚠️ Please **reply** to the message of the user you want to mute!", parse_mode="Markdown")
        return

    chat = update.effective_chat
    try:
        await chat.restrict_member(target_user.id, permissions=ChatPermissions(can_send_messages=False))
        await update.message.reply_text(f"🔇 @{target_user.username or target_user.first_name} has been muted.")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to mute. Error: {e}")


async def unmute_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    target_user = await get_target_user(update, context)
    if not target_user:
        await update.message.reply_text("⚠️ Please **reply** to the message of the user you want to unmute!", parse_mode="Markdown")
        return

    chat = update.effective_chat
    try:
        await chat.restrict_member(
            target_user.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            ),
        )
        await update.message.reply_text(f"🔊 @{target_user.username or target_user.first_name} has been unmuted.")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to unmute. Error: {e}")


async def pin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    if not update.message.reply_to_message:
        await update.message.reply_text("⚠️ Please reply to the message you want to pin!")
        return

    try:
        await context.bot.pin_chat_message(
            chat_id=update.effective_chat.id,
            message_id=update.message.reply_to_message.message_id,
        )
        await update.message.reply_text("📌 Message pinned successfully!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to pin message. Error: {e}")


async def unpin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    try:
        await context.bot.unpin_chat_message(chat_id=update.effective_chat.id)
        await update.message.reply_text("🔓 Latest pinned message has been unpinned.")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to unpin message. Error: {e}")


async def group_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat = update.effective_chat
    count = await chat.get_member_count()
    await update.message.reply_text(
        f"📊 **Group Information:**\n\n"
        f"• Group Name: {chat.title}\n"
        f"• Chat ID: `{chat.id}`\n"
        f"• Total Members: {count}",
        parse_mode="Markdown",
    )


# ==========================================
# 📌 WELCOME & KEYWORD COMMANDS
# ==========================================

async def set_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    text = " ".join(context.args)

    if not text:
        await update.message.reply_text("⚠️ Usage: `/setwelcomemessage Welcome {user} to the group!`", parse_mode="Markdown")
        return

    data = load_data()
    data["welcome_messages"][chat_id] = text
    save_data(data)
    await update.message.reply_text("✅ Welcome message successfully set for this group!")


async def del_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    data = load_data()

    if chat_id in data["welcome_messages"]:
        del data["welcome_messages"][chat_id]
        save_data(data)
        await update.message.reply_text("🗑️ Welcome message deleted.")
    else:
        await update.message.reply_text("⚠️ No welcome message set for this group.")


async def add_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    args = context.args

    if len(args) < 2:
        await update.message.reply_text("⚠️ Usage: `/addkeywords <keyword> <reply_message>`", parse_mode="Markdown")
        return

    keyword = args[0].lower()
    reply_text = " ".join(args[1:])

    data = load_data()
    if chat_id not in data["keywords"]:
        data["keywords"][chat_id] = {}

    data["keywords"][chat_id][keyword] = reply_text
    save_data(data)
    await update.message.reply_text(f"✅ Keyword `'{keyword}'` added successfully!", parse_mode="Markdown")


async def del_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_admin(update, context):
        await update.message.reply_text("❌ Only group administrators can use this command!")
        return

    chat_id = str(update.effective_chat.id)
    args = context.args

    if not args:
        await update.message.reply_text("⚠️ Usage: `/delkeywords <keyword>`", parse_mode="Markdown")
        return

    keyword = args[0].lower()
    data = load_data()

    if chat_id in data["keywords"] and keyword in data["keywords"][chat_id]:
        del data["keywords"][chat_id][keyword]
        save_data(data)
        await update.message.reply_text(f"🗑️ Keyword `'{keyword}'` deleted successfully!", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"⚠️ Keyword `'{keyword}'` not found.", parse_mode="Markdown")


# ==========================================
# ⚡ MESSAGE & EVENT HANDLERS
# ==========================================

async def handle_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    data = load_data()

    if chat_id in data["welcome_messages"]:
        for member in update.message.new_chat_members:
            if member.id == context.bot.id:
                continue

            user_mention = (
                f"@{member.username}"
                if member.username
                else f"[{member.first_name}](tg://user?id={member.id})"
            )
            welcome_template = data["welcome_messages"][chat_id]
            final_message = welcome_template.replace("{user}", user_mention)

            await update.message.reply_text(final_message, parse_mode="Markdown")


async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    chat = update.effective_chat
    if chat.type == "private":
        return

    chat_id = str(chat.id)
    user = update.effective_user
    raw_message_text = update.message.text.lower()
    data = load_data()

    # 1. Check for Banned Words (Admin messages are exempted)
    if not await is_user_admin(update, context):
        ban_words = data.get("ban_words", {}).get(chat_id, [])
        if ban_words:
            words_in_msg = raw_message_text.split()
            is_banned = any(bword in raw_message_text or bword in words_in_msg for bword in ban_words)
            
            if is_banned:
                try:
                    await update.message.delete()
                    user_mention = f"@{user.username}" if user.username else f"[{user.first_name}](tg://user?id={user.id})"
                    await chat.send_message(
                        f"⚠️ {user_mention} used a banned word that's why your message was deleted.",
                        parse_mode="Markdown"
                    )
                    return
                except Exception:
                    pass

    # 2. Check for Keyword Auto-Replies (Strict Word Matching Fix)
    if chat_id in data.get("keywords", {}):
        group_keywords = data["keywords"][chat_id]
        
        # Message ko saare words me tod lo (punctuation hata ke agar zarurat ho, par split kafi hai)
        import re
        message_words = re.findall(r'\b\w+\b', raw_message_text)

        for keyword, response_text in group_keywords.items():
            # Agar keyword exact ek independent word ki tarah message ke andar maujud hai
            if keyword in message_words:
                await update.message.reply_text(response_text)


# ==========================================
# 🚀 MAIN APPLICATION ENTRY POINT
# ==========================================

def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Error: Pehle file ke upar apna Bot Token daalein!")
        return

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(CommandHandler("purge", purge_messages))
    app.add_handler(CommandHandler("setbanwords", set_ban_words))
    app.add_handler(CommandHandler("listbanwords", list_ban_words))
    app.add_handler(CommandHandler("warnuser", warn_user))

    app.add_handler(CommandHandler("ban", ban_user))
    app.add_handler(CommandHandler("kick", kick_user))
    app.add_handler(CommandHandler("mute", mute_user))
    app.add_handler(CommandHandler("unmute", unmute_user))
    app.add_handler(CommandHandler("pin", pin_message))
    app.add_handler(CommandHandler("unpin", unpin_message))
    app.add_handler(CommandHandler("info", group_info))

    app.add_handler(CommandHandler("setwelcomemessage", set_welcome))
    app.add_handler(CommandHandler("delwelcomemessage", del_welcome))
    app.add_handler(CommandHandler("addkeywords", add_keyword))
    app.add_handler(CommandHandler("delkeywords", del_keyword))

    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, handle_new_member))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_messages))

    print("🤖 Bot is running & made by flamingsaksham!")
    app.run_polling()


if __name__ == "__main__":
    main()
