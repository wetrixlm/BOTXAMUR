Python 3.11+. Install: pip install -r requirements.txt
Set environment variables BOT_TOKEN and OWNER_ID (numeric Telegram user ID).
Optional: EXCLUDED_CHATS (comma-separated numeric chat IDs), DB_PATH (persistent SQLite path).
Start: python main.py
Open your bot and send /start before testing. Connect it in Telegram settings, restrict access to consenting test chats first. Test new incoming message, edit, delete. Never publish token or database. SQLite must reside on persistent storage. Media uses Telegram file IDs, not local copies; availability after deletion is not guaranteed. Protected content is skipped. Database retention is 30 days, notifications in Telegram are not automatically deleted. No live API or hosting test performed.
