import json
import logging
import os
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    CallbackQueryHandler,
    filters,
)

# ================= CONFIG =================
TOKEN = "8295042745:AAFoYAa1BTVZdSYLn_D3_SSLaHsbTezArjI"
ADMIN_ID = 634380596
BOT_USERNAME = "TreasureLink_Bot"

DATA_FILE = "data.json"

# ================= DATA =================
user_refs = {}
referred_by = {}
disqualified_users = set()
awaiting_withdraw = {}

REWARDS = {
    30: "₹20 UPI Cash",
    90: "₹55 UPI Cash",
    500: "₹1000 UPI Cash",
    1000: "₹2500 UPI Cash",
    2000: "₹5000 UPI Cash",
    5000: "Android Phone",
    15000: "Latest iPhone Pro Max (2TB)",
}


# ================= STORAGE =================
def load_data():
    global user_refs, referred_by, disqualified_users
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            user_refs.update({int(k): v for k, v in data.get("user_refs", {}).items()})
            referred_by.update({int(k): v for k, v in data.get("referred_by", {}).items()})
            disqualified_users.update(data.get("disqualified", []))
    except:
        pass


def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(
            {
                "user_refs": user_refs,
                "referred_by": referred_by,
                "disqualified": list(disqualified_users),
            },
            f,
        )


load_data()


# ================= MAIN MENU =================
def main_menu():
    return ReplyKeyboardMarkup(
        [
            ["👥 My Referrals", "🎉 Refer & Win"],
            ["🎁 Withdraw Reward"],
            ["ℹ️ Help", "🛡 Privacy Policy"],
            ["⚙️ Settings"],
        ],
        resize_keyboard=True,
    )


# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id

    if not user.username:
        await update.message.reply_text("❌ Please set a Telegram username first.")
        return

    if user_id not in user_refs:
        user_refs[user_id] = 0

    # Referral Handling
    if context.args:
        try:
            ref_id = int(context.args[0])
            if ref_id != user_id and user_id not in referred_by:
                user_refs.setdefault(ref_id, 0)
                user_refs[ref_id] += 1
                referred_by[user_id] = ref_id
                save_data()

                await context.bot.send_message(
                    ref_id,
                    f"🎉 Referral Completed!\n\n"
                    f"🏆 Total Referrals: {user_refs[ref_id]}\n"
                    "🚀 Keep sharing your link to unlock bigger rewards!"
                )
        except:
            pass

    save_data()

    # Channel Join Buttons (No real checking)
    join_keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📢 Join Channel 1", url="https://t.me/Osmlooters")],
            [InlineKeyboardButton("📢 Join Channel 2", url="https://t.me/+XaANHN4mDqAwNDU1")],
            [InlineKeyboardButton("✅ Verify", callback_data="verify")],
        ]
    )

    await update.message.reply_text(
        "👋 Welcome to Refer & Win Bot!\n\n"
        "🔔 Please join our channels first:\n"
        "After joining, click ✅ Verify.",
        reply_markup=join_keyboard,
    )


# ================= VERIFY BUTTON =================
async def verify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        "✅ Verification Successful!\n\nNow you can start earning rewards 🚀",
        reply_markup=main_menu(),
    )


# ================= USER HANDLER =================
async def handle_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    text = update.message.text

    if user_id in disqualified_users:
        await update.message.reply_text("🚫 You are disqualified.")
        return

    # Await withdrawal details
    if user_id in awaiting_withdraw:
        reward_name = awaiting_withdraw.pop(user_id)

        await context.bot.send_message(
            ADMIN_ID,
            f"📥 Withdrawal Request\n\n"
            f"👤 Username: @{user.username}\n"
            f"🆔 ID: {user_id}\n"
            f"🎁 Reward: {reward_name}\n"
            f"📩 Details:\n{text}"
        )

        await update.message.reply_text("✅ Your request has been sent to admin.")
        return

    # Menu options
    if text == "👥 My Referrals":
        await update.message.reply_text(
            f"🏆 Total Referrals: {user_refs.get(user_id, 0)}"
        )

    elif text == "🎉 Refer & Win":
        link = f"https://t.me/{BOT_USERNAME}?start={user_id}"
        await update.message.reply_text(f"📢 Share your link:\n{link}")

    elif text == "🎁 Withdraw Reward":
        refs = user_refs.get(user_id, 0)
        eligible = [(r, name) for r, name in REWARDS.items() if refs >= r]

        if not eligible:
            await update.message.reply_text("❌ Not eligible yet. Keep referring!")
            return

        buttons = [[name] for _, name in eligible]
        buttons.append(["🔙 Back"])

        await update.message.reply_text(
            "🎁 Choose Reward:",
            reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True),
        )

    elif text in REWARDS.values():
        refs = user_refs.get(user_id, 0)

        for r, name in REWARDS.items():
            if text == name and refs >= r:
                user_refs[user_id] -= r
                save_data()
                awaiting_withdraw[user_id] = name

                # Broadcast if reward >= 1000 referrals
                if r >= 1000:
                    for uid in user_refs:
                        try:
                            await context.bot.send_message(
                                uid,
                                f"🔥 A user just withdrew: {name}!\nKeep referring!"
                            )
                        except:
                            pass

                if "UPI" in name:
                    await update.message.reply_text("💳 Send your UPI ID:")
                else:
                    await update.message.reply_text(
                        "📦 Send Full Address + Phone No + Email:"
                    )
                return

    elif text == "ℹ️ Help":
        await update.message.reply_text("Invite friends using your link & earn rewards!")

    elif text == "🛡 Privacy Policy":
        await update.message.reply_text("We only store referral counts securely.")

    elif text == "⚙️ Settings":
        await update.message.reply_text(f"Your User ID: {user_id}")

    elif text == "🔙 Back":
        await update.message.reply_text("Back to menu", reply_markup=main_menu())

    else:
        await update.message.reply_text("Invalid option.")


# ================= ADMIN COMMANDS =================
async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    uid, pts = int(context.args[0]), int(context.args[1])
    user_refs[uid] = user_refs.get(uid, 0) + pts
    save_data()
    await update.message.reply_text("Referrals added.")


async def remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    uid, pts = int(context.args[0]), int(context.args[1])
    user_refs[uid] = max(0, user_refs.get(uid, 0) - pts)
    save_data()
    await update.message.reply_text("Referrals removed.")


async def disqualify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    uid = int(context.args[0])
    disqualified_users.add(uid)
    save_data()
    await update.message.reply_text("User disqualified.")


async def requalify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    uid = int(context.args[0])
    disqualified_users.discard(uid)
    save_data()
    await update.message.reply_text("User requalified.")


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    msg = " ".join(context.args)
    for uid in user_refs:
        try:
            await context.bot.send_message(uid, msg)
        except:
            pass
    await update.message.reply_text("Broadcast sent.")


# ================= MAIN =================
def main():
    logging.basicConfig(level=logging.INFO)
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("remove", remove))
    app.add_handler(CommandHandler("disqualify", disqualify))
    app.add_handler(CommandHandler("requalify", requalify))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CallbackQueryHandler(verify, pattern="verify"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_user))

    app.run_polling()


if __name__ == "__main__":
    main()
