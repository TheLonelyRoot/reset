import os
import asyncio
import instaloader
import requests
import re
import json
import sys
import warnings

# Suppress all warnings before any imports
warnings.filterwarnings('ignore')
os.environ['PYTHONWARNINGS'] = 'ignore'

from uuid import uuid4
from dotenv import load_dotenv
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters, ConversationHandler
from datetime import datetime

# Suppress all warnings
warnings.filterwarnings('ignore')

# ✅ Load Environment Variables
script_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path=env_path)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID_STR = os.getenv("ADMIN_CHAT_ID")
AUTHORIZED_USERS_STR = os.getenv("AUTHORIZED_USERS")

# Validate environment variables
if not TOKEN or TOKEN == "YOUR_BOT_TOKEN_HERE":
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("ERROR: Missing BOT_TOKEN")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("\nPlease configure .env file with:")
    print("1. BOT_TOKEN (from @BotFather)")
    print("2. ADMIN_CHAT_ID (from @userinfobot)")
    print("3. AUTHORIZED_USERS (comma-separated IDs)")
    print("\nExample:")
    print("BOT_TOKEN=123456:ABC-DEF...")
    print("ADMIN_CHAT_ID=123456789")
    print("AUTHORIZED_USERS=123456789")
    print("\n")
    sys.exit(1)

if not ADMIN_CHAT_ID_STR or ADMIN_CHAT_ID_STR == "YOUR_ADMIN_ID_HERE":
    print("❌ ADMIN_CHAT_ID not set in .env file!")
    sys.exit(1)

try:
    ADMIN_CHAT_ID = int(ADMIN_CHAT_ID_STR)
    AUTHORIZED_USERS = list(map(int, AUTHORIZED_USERS_STR.split(",")))
except (ValueError, AttributeError):
    print("❌ Invalid ADMIN_CHAT_ID or AUTHORIZED_USERS format!")
    sys.exit(1)

# Conversation states
WAITING_FOR_USERNAME = 1
WAITING_FOR_ACCOUNT_USERNAME = 2

def is_authorized(user_id):
    return user_id in AUTHORIZED_USERS

# ═══════════════════════════════════════════════════════════════
# INSTAGRAM PASSWORD RESET METHODS
# ═══════════════════════════════════════════════════════════════

def reset_method_1(email_or_username):
    """Method 1: Web Account Recovery"""
    url = 'https://www.instagram.com/accounts/account_recovery_send_ajax/'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'https://www.instagram.com/accounts/password/reset/',
        'X-CSRFToken': 'csrftoken'
    }
    data = {
        'email_or_username': email_or_username,
        'recaptcha_challenge_field': ''
    }
    response = requests.post(url, headers=headers, data=data, timeout=10)
    return response

def extract_email(response_text):
    """Extract obfuscated email from response"""
    match = re.search('<b>(.*?)</b>', response_text)
    if match:
        return match.group(1)
    return None

def reset_method_2(username):
    """Method 2: Mobile API with User ID"""
    try:
        username = username.split('@gmail.com')[0].split('@')[0]
    except Exception:
        pass
    
    # Get user ID
    profile_url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
    profile_headers = {
        'accept': '*/*',
        'accept-encoding': 'gzip',
        'accept-language': 'en-US;q=0.9,en;q=0.7',
        'referer': f"https://www.instagram.com/{username}",
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'x-ig-app-id': '936619743392459',
        'x-ig-www-claim': '0',
        'x-requested-with': 'XMLHttpRequest'
    }
    
    try:
        profile_response = requests.get(profile_url, headers=profile_headers, timeout=10).json()
        user_id = profile_response['data']['user']['id']
    except Exception:
        return False, "Failed to retrieve user profile", None
    
    # Send reset request
    reset_url = 'https://i.instagram.com/api/v1/accounts/send_password_reset/'
    reset_headers = {
        'User-Agent': 'Instagram 6.12.1 Android (30/11; 480dpi; 1080x2004; HONOR; ANY-LX2; HNANY-Q1; qcom; ar_EG_#u-nu-arab)',
        'Cookie': 'mid=YwsgcAABAAGsRwCKCbYCaUO5xej3; csrftoken=u6c8M4zaneeZBfR5scLVY43lYSIoUhxL',
        'Cookie2': '$Version=1',
        'Accept-Language': 'ar-EG, en-US',
        'X-IG-Connection-Type': 'MOBILE(LTE)',
        'X-IG-Capabilities': 'AQ==',
        'Accept-Encoding': 'gzip'
    }
    reset_data = {
        'user_id': user_id,
        'device_id': str(uuid4())
    }
    
    try:
        reset_response = requests.post(reset_url, headers=reset_headers, data=reset_data, timeout=10).json()
        obfuscated_email = reset_response.get('obfuscated_email')
        if obfuscated_email:
            return True, "Password reset sent successfully", obfuscated_email
        else:
            return False, "No response from Instagram", None
    except Exception as e:
        return False, f"Request failed: {str(e)[:50]}", None

def reset_method_3(username_or_email):
    """Method 3: Advanced Web API with FXCAL Flow"""
    url = 'https://www.instagram.com/api/v1/web/accounts/account_recovery_send_ajax/'
    
    cookies = {
        'csrftoken': 'umwHlWf6r3AGDowkZQb47m',
        'datr': '_D1dZ0DhNw8dpOJHN-59ONZI',
        'ig_did': 'C0CBB4B6-FF17-4C4A-BB83-F3879B996720',
        'mid': 'Z109_AALAAGxFePISIe2H_ZcGwTD',
        'wd': '1157x959'
    }
    
    headers = {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.5',
        'content-type': 'application/x-www-form-urlencoded',
        'origin': 'https://www.instagram.com',
        'priority': 'u=1, i',
        'referer': 'https://www.instagram.com/accounts/password/reset/?source=fxcal&hl=en',
        'sec-ch-ua': '"Brave";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'x-csrftoken': 'umwHlWf6r3AGDowkZQb47m',
        'x-ig-app-id': '936619743392459',
        'x-ig-www-claim': '0',
        'x-instagram-ajax': '1018880011',
        'x-requested-with': 'XMLHttpRequest'
    }
    
    data = {
        'email_or_username': username_or_email,
        'flow': 'fxcal'
    }
    
    try:
        response = requests.post(url, cookies=cookies, headers=headers, data=data, timeout=10)
        result = response.json()
        
        if result.get('status') == 'fail':
            if result.get('error_type') == 'rate_limit_error':
                return False, 'Rate limited - Try VPN', None
            elif 'message' in result:
                return False, result.get('message', 'Unknown error'), None
            else:
                return False, 'Request failed', None
        elif result.get('status') == 'ok':
            return True, result.get('message', 'Reset link sent'), None
        else:
            return False, f'Unexpected response', None
    except Exception as e:
        return False, f'Error: {str(e)[:30]}', None

# ═══════════════════════════════════════════════════════════════
# BOT UI HANDLERS
# ═══════════════════════════════════════════════════════════════

async def notify_admin(application: Application):
    """Send startup notification to admin"""
    try:
        await application.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"""
━━━━━━━━━━━━━━━━━━━━━━━━━
BOT ONLINE
━━━━━━━━━━━━━━━━━━━━━━━━━

Status: Operational
Admin: `{ADMIN_CHAT_ID}`
Authorized Users: {len(AUTHORIZED_USERS)}
Time: `{datetime.now().strftime('%H:%M:%S')}`

━━━━━━━━━━━━━━━━━━━━━━━━━
Instagram Reset Bot v2.0
Developed by @mrnol
""",
            parse_mode='Markdown'
        )
    except Exception as e:
        pass

def get_main_menu():
    """Create main keyboard menu for users"""
    keyboard = [
        [KeyboardButton("🔄 Reset")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_admin_menu():
    """Create admin keyboard menu"""
    keyboard = [
        [KeyboardButton("🔄 Reset")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user = update.effective_user
    user_id = user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text(
            "━━━━━━━━━━━━━━━━━━━━━━━\n"
            "ACCESS REQUIRED\n"
            "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "You need approval to use this bot.\n\n"
            f"Your ID: `{user_id}`\n"
            f"Username: @{user.username if user.username else 'None'}\n\n"
            "Use /request to request access.",
            parse_mode='Markdown'
        )
        return
    
    is_admin = user_id == ADMIN_CHAT_ID
    
    welcome_message = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━
INSTAGRAM RESET BOT
━━━━━━━━━━━━━━━━━━━━━━━━━

Welcome, {user.first_name}

Your Profile:
- ID: `{user_id}`
- Status: {'Admin' if is_admin else 'Authorized'}

━━━━━━━━━━━━━━━━━━━━━━━━━
Developed by @mrnol
"""
    
    keyboard = get_admin_menu() if is_admin else get_main_menu()
    
    await update.message.reply_text(
        welcome_message,
        reply_markup=keyboard,
        parse_mode='Markdown'
    )

async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle keyboard button presses"""
    text = update.message.text
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        return
    
    if text == "🔄 Reset":
        await update.message.reply_text("📧 Enter username/email:")
        return WAITING_FOR_USERNAME

async def process_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process password reset request"""
    username = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Show processing message
    progress_msg = await update.message.reply_text("⏳ Processing...")
    
    results = []
    emails = []
    
    # Method 1
    try:
        response = reset_method_1(username)
        if response.status_code == 200:
            email = extract_email(response.text)
            if email:
                results.append(('✅', 'Method 1', f'Sent to {email}'))
                emails.append(email)
            else:
                results.append(('✅', 'Method 1', 'Sent successfully'))
        else:
            results.append(('❌', 'Method 1', 'Failed'))
    except Exception as e:
        results.append(('❌', 'Method 1', str(e)[:30]))
    
    await asyncio.sleep(0.5)
    
    # Method 2
    try:
        success, message, email = reset_method_2(username)
        if success:
            display_msg = f'Sent to {email}' if email else message
            results.append(('✅', 'Method 2', display_msg))
            if email:
                emails.append(email)
        else:
            results.append(('❌', 'Method 2', message))
    except Exception as e:
        results.append(('❌', 'Method 2', str(e)[:30]))
    
    await asyncio.sleep(0.5)
    
    # Method 3
    try:
        success, message, _ = reset_method_3(username)
        if success:
            results.append(('✅', 'Method 3', message))
        else:
            results.append(('❌', 'Method 3', message))
    except Exception as e:
        results.append(('❌', 'Method 3', str(e)[:30]))
    
    # Calculate success
    success_count = sum(1 for status, _, _ in results if status == '✅')
    
    # Build result message
    if success_count > 0:
        if emails:
            result_message = f"✅ Done! Check email: {emails[0]}"
        else:
            result_message = f"✅ Done! Check your email inbox"
    else:
        result_message = "❌ Failed: No methods worked"
    
    await progress_msg.edit_text(result_message)
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel conversation"""
    user_id = update.effective_user.id
    is_admin = user_id == ADMIN_CHAT_ID
    menu = get_admin_menu() if is_admin else get_main_menu()
    
    await update.message.reply_text(
        "❌ Operation cancelled\n\nUse /start to see the menu again.",
        reply_markup=menu
    )
    return ConversationHandler.END

# ═══════════════════════════════════════════════════════════════
# ADMIN COMMANDS
# ═══════════════════════════════════════════════════════════════

async def account_info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Account info command for admin"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /accountinfo <username>")
        return
    
    username = context.args[0].strip()
    
    loading_msg = await update.message.reply_text(
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "SEARCHING\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Username: `{username}`\n"
        "Fetching profile data...\n\n"
        "Please wait...",
        parse_mode='Markdown'
    )
    
    loader = instaloader.Instaloader()
    try:
        profile = instaloader.Profile.from_username(loader.context, username)
        
        bio = profile.biography or 'No bio'
        if len(bio) > 100:
            bio = bio[:97] + '...'
        
        details = f"""
┏━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  👤 *PROFILE INFO*  
┗━━━━━━━━━━━━━━━━━━━━━━━━┛

👤 *Username:* @{profile.username}
✨ *Name:* {profile.full_name or 'N/A'}
{'✓ *Verified*' if profile.is_verified else ''}

━━━━━━━━━━━━━━━━━━━━━━━━━
📝 *Bio:*
{bio}

━━━━━━━━━━━━━━━━━━━━━━━━━
📊 *Statistics:*
├ 👥 Followers: *{profile.followers:,}*
├ 🔔 Following: *{profile.followees:,}*
└ 📸 Posts: *{profile.mediacount:,}*

🔒 *Account:* {('🔓 Public' if not profile.is_private else '🔒 Private')}
💼 *Type:* {'Business' if profile.is_business_account else 'Personal'}

━━━━━━━━━━━━━━━━━━━━━━━━━
⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        await loading_msg.delete()
        await update.message.reply_photo(
            photo=profile.profile_pic_url,
            caption=details,
            parse_mode='Markdown'
        )
    except instaloader.exceptions.ProfileNotExistsException:
        await loading_msg.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
            "┃  ❌ *NOT FOUND*  \n"
            "┗━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"🎯 Username: `{username}`\n"
            "❌ Profile does not exist\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💡 Check spelling and try again",
            parse_mode='Markdown'
        )
    except Exception as e:
        await loading_msg.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
            "┃  ⚠️ *ERROR*  \n"
            "┗━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            "❌ Failed to fetch profile\n"
            "🔄 Please try again later\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📝 Error: `{str(e)[:50]}`",
            parse_mode='Markdown'
        )

async def add_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add user command"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /adduser <user_id>")
        return
    
    try:
        new_user_id = int(context.args[0])
        if new_user_id in AUTHORIZED_USERS:
            await update.message.reply_text(f"User {new_user_id} is already authorized.")
        else:
            AUTHORIZED_USERS.append(new_user_id)
            await update.message.reply_text(
                f"✅ User added successfully!\n\n"
                f"User ID: `{new_user_id}`\n"
                f"Total authorized: {len(AUTHORIZED_USERS)}",
                parse_mode='Markdown'
            )
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")

async def remove_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove user command"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /removeuser <user_id>")
        return
    
    try:
        user_id = int(context.args[0])
        if user_id not in AUTHORIZED_USERS:
            await update.message.reply_text(f"User {user_id} is not authorized.")
        elif user_id == ADMIN_CHAT_ID:
            await update.message.reply_text("❌ Cannot remove admin user.")
        else:
            AUTHORIZED_USERS.remove(user_id)
            await update.message.reply_text(
                f"✅ User removed successfully!\n\n"
                f"User ID: `{user_id}`\n"
                f"Total authorized: {len(AUTHORIZED_USERS)}",
                parse_mode='Markdown'
            )
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")

async def list_users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List users command"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    users_list = "━━━━━━━━━━━━━━━━━━━━━━━\n"
    users_list += "AUTHORIZED USERS\n"
    users_list += "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    
    for idx, user_id in enumerate(AUTHORIZED_USERS, 1):
        role = " (Admin)" if user_id == ADMIN_CHAT_ID else ""
        users_list += f"{idx}. `{user_id}`{role}\n"
    
    users_list += f"\n━━━━━━━━━━━━━━━━━━━━━━━\n"
    users_list += f"Total: {len(AUTHORIZED_USERS)} users"
    
    await update.message.reply_text(users_list, parse_mode='Markdown')

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast command"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return
    
    message = " ".join(context.args)
    success = 0
    failed = 0
    
    for user_id in AUTHORIZED_USERS:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"📢 Broadcast from Admin:\n\n{message}"
            )
            success += 1
        except Exception:
            failed += 1
    
    await update.message.reply_text(
        f"✅ Broadcast complete!\n\n"
        f"Sent: {success}\n"
        f"Failed: {failed}"
    )

async def request_access(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """User requests access"""
    user = update.effective_user
    user_id = user.id
    
    if is_authorized(user_id):
        await update.message.reply_text("✅ You already have access!")
        return
    
    # Send request to admin
    try:
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"🔔 *NEW ACCESS REQUEST*\n\n"
                 f"User: {user.first_name}\n"
                 f"Username: @{user.username if user.username else 'None'}\n"
                 f"ID: `{user_id}`\n\n"
                 f"To approve: `/approve {user_id}`\n"
                 f"To deny: `/deny {user_id}`",
            parse_mode='Markdown'
        )
        await update.message.reply_text(
            "✅ Request sent to admin!\n\n"
            "You will be notified when approved."
        )
    except Exception as e:
        await update.message.reply_text("❌ Failed to send request. Try again later.")

async def approve_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin approves user access"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /approve <user_id>")
        return
    
    try:
        user_id = int(context.args[0])
        
        if user_id in AUTHORIZED_USERS:
            await update.message.reply_text(f"User {user_id} is already authorized.")
            return
        
        AUTHORIZED_USERS.append(user_id)
        
        # Notify user
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text="✅ *ACCESS APPROVED*\n\n"
                     "You can now use the bot!\n"
                     "Send /start to begin.",
                parse_mode='Markdown'
            )
        except Exception:
            pass
        
        await update.message.reply_text(
            f"✅ User approved!\n\n"
            f"User ID: `{user_id}`\n"
            f"Total authorized: {len(AUTHORIZED_USERS)}",
            parse_mode='Markdown'
        )
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")

async def deny_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin denies user access"""
    if update.effective_user.id != ADMIN_CHAT_ID:
        await update.message.reply_text("Admin only.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /deny <user_id>")
        return
    
    try:
        user_id = int(context.args[0])
        
        # Notify user
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text="❌ *ACCESS DENIED*\n\n"
                     "Your request was not approved.\n"
                     "Contact admin for more info.",
                parse_mode='Markdown'
            )
        except Exception:
            pass
        
        await update.message.reply_text(f"❌ User {user_id} denied.")
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")

# ═══════════════════════════════════════════════════════════════
# MAIN BOT SETUP
# ═══════════════════════════════════════════════════════════════

def main():
    """Run the bot"""
    application = Application.builder().token(TOKEN).concurrent_updates(True).post_init(notify_admin).build()
    
    # Conversation handler for password reset
    reset_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🔄 Reset$"), handle_button)],
        states={
            WAITING_FOR_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_reset)]
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("request", request_access))
    application.add_handler(CommandHandler("approve", approve_user))
    application.add_handler(CommandHandler("deny", deny_user))
    application.add_handler(CommandHandler("accountinfo", account_info_command))
    application.add_handler(CommandHandler("adduser", add_user_command))
    application.add_handler(CommandHandler("removeuser", remove_user_command))
    application.add_handler(CommandHandler("listusers", list_users_command))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    application.add_handler(reset_conv)
    
    print("Bot started successfully!")
    
    # Start polling
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
