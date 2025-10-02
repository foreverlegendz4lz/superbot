import os
from telegram import Update, ChatPermissions, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# --- Environment Token ---
TOKEN = os.getenv("TOKEN")

# --- Global Variables ---
welcome_message = " Welcome {mention} to {chat}!"
goodbye_message = " Goodbye {mention}!"
rules_message = " Group rules: No spam, no toxic behavior!"
notes = {}

# --- Check Admin ---
async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    member = await context.bot.get_chat_member(update.effective_chat.id, user_id)
    return member.status in ["administrator", "creator"]

# --- Start & Help ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hello! I'm SuperBot  Ready to help manage this group!")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = f"""
 Command list:
/help - show this message
/rules - show group rules
/setrules <text> - set group rules (admin only)
/notes - show note list with buttons
/save <title> <content> - save a note
/get <title> - get a note
/mute <minutes> - mute a member (reply, admin only)
/unmute - unmute a member (reply, admin only)
/pin - pin a message (reply, admin only)
/unpin - unpin latest message (admin only)
/del - delete a message (reply, admin only)
/setwelcome <text> - set welcome message (admin only)
/setgoodbye <text> - set goodbye message (admin only)

 Created by: —
"""
    await update.message.reply_text(help_text)

# --- Rules ---
async def rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(rules_message)

async def set_rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global rules_message
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can set the rules.")
    if not context.args:
        return await update.message.reply_text(" Usage: /setrules <text>")
    rules_message = " ".join(context.args)
    await update.message.reply_text(" Group rules updated successfully!")

# --- Welcome & Goodbye ---
async def welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for member in update.message.new_chat_members:
        msg = welcome_message.format(
            mention=member.mention_html(),
            chat=update.effective_chat.title
        )
        await update.message.reply_text(msg, parse_mode="HTML")

async def goodbye(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.left_chat_member:
        msg = goodbye_message.format(
            mention=update.message.left_chat_member.mention_html()
        )
        await update.message.reply_text(msg, parse_mode="HTML")

async def set_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global welcome_message
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can set the welcome message.")
    if not context.args:
        return await update.message.reply_text(" Usage: /setwelcome <text>")
    welcome_message = " ".join(context.args)
    await update.message.reply_text(" Welcome message updated successfully!")

async def set_goodbye(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global goodbye_message
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can set the goodbye message.")
    if not context.args:
        return await update.message.reply_text(" Usage: /setgoodbye <text>")
    goodbye_message = " ".join(context.args)
    await update.message.reply_text(" Goodbye message updated successfully!")

# --- Notes with Inline Buttons ---
async def notes_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not notes:
        return await update.message.reply_text(" No notes yet.")
    keyboard = []
    for title in notes.keys():
        keyboard.append([InlineKeyboardButton(title, callback_data=f"note_{title}")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(" Click a note to receive it in PM:", reply_markup=reply_markup)

async def note_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("note_"):
        title = data[5:]
        content = notes.get(title, "No content.")
        try:
            await context.bot.send_message(chat_id=query.from_user.id, text=f" {title}: {content}")
            await query.edit_message_text(text=f" Check your PM for the note '{title}'!")
        except:
            await query.edit_message_text(text=" Unable to send PM. Please start a chat with the bot first.")

async def save_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        return await update.message.reply_text(" Usage: /save <title> <content>")
    title = context.args[0].lower()
    content = " ".join(context.args[1:])
    notes[title] = content
    await update.message.reply_text(f" Note '{title}' saved successfully.")

async def get_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 1:
        return await update.message.reply_text(" Usage: /get <title>")
    title = context.args[0].lower()
    content = notes.get(title)
    if content:
        await update.message.reply_text(f" {title}: {content}")
    else:
        await update.message.reply_text(" Note not found.")

# --- Mute / Unmute ---
async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can mute members.")
    if not update.message.reply_to_message:
        return await update.message.reply_text(" You must reply to the user.")
    
    user_id = update.message.reply_to_message.from_user.id
    until_date = None
    if context.args:
        try:
            minutes = int(context.args[0])
            from datetime import datetime, timedelta
            until_date = datetime.utcnow() + timedelta(minutes=minutes)
        except:
            pass
    
    await context.bot.restrict_chat_member(
        chat_id=update.effective_chat.id,
        user_id=user_id,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=until_date
    )
    await update.message.reply_text(" User has been muted.")

async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can unmute members.")
    if not update.message.reply_to_message:
        return await update.message.reply_text(" You must reply to the user.")

    user_id = update.message.reply_to_message.from_user.id
    await context.bot.restrict_chat_member(
        chat_id=update.effective_chat.id,
        user_id=user_id,
        permissions=ChatPermissions(can_send_messages=True)
    )
    await update.message.reply_text(" User can now speak again.")

# --- Pin / Unpin ---
async def pin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can pin messages.")
    if not update.message.reply_to_message:
        return await update.message.reply_text(" You must reply to the message.")
    await update.message.reply_to_message.pin()
    await update.message.reply_text(" Message pinned successfully.")

async def unpin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can unpin messages.")
    await context.bot.unpin_chat_message(update.effective_chat.id)
    await update.message.reply_text(" Latest pinned message removed.")

# --- Delete Message ---
async def del_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return await update.message.reply_text(" Only admins can delete messages.")
    if not update.message.reply_to_message:
        return await update.message.reply_text(" You must reply to the message to delete.")
    try:
        await context.bot.delete_message(
            chat_id=update.effective_chat.id,
            message_id=update.message.reply_to_message.message_id
        )
        await context.bot.delete_message(
            chat_id=update.effective_chat.id,
            message_id=update.message.message_id
        )
    except Exception as e:
        await update.message.reply_text(f" Failed to delete message: {e}")

# --- Main ---
def main():
    app = Application.builder().token(TOKEN).build()

    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("rules", rules))
    app.add_handler(CommandHandler("setrules", set_rules))
    app.add_handler(CommandHandler("notes", notes_list))
    app.add_handler(CommandHandler("save", save_note))
    app.add_handler(CommandHandler("get", get_note))
    app.add_handler(CommandHandler("mute", mute))
    app.add_handler(CommandHandler("unmute", unmute))
    app.add_handler(CommandHandler("pin", pin))
    app.add_handler(CommandHandler("unpin", unpin))
    app.add_handler(CommandHandler("del", del_msg))
    app.add_handler(CommandHandler("setwelcome", set_welcome))
    app.add_handler(CommandHandler("setgoodbye", set_goodbye))

    # CallbackQueryHandler for notes buttons
    app.add_handler(CallbackQueryHandler(note_button))

    # Event handlers
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome))
    app.add_handler(MessageHandler(filters.StatusUpdate.LEFT_CHAT_MEMBER, goodbye))

    print(" SuperBot is running...")
    app0