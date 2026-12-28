import os, sqlite3, time, asyncio, logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, BusinessMessagesDeleted
from aiogram.filters import CommandStart

TOKEN=os.environ['9256164765:AAH7s1I9T2mTqzrjwjGufIkVkJVEucNsM8E']
OWNER=int(os.environ['1094406951'])
EXCLUDED={int(x) for x in os.getenv('EXCLUDED_CHATS','').split(',') if x.strip()}
bot=Bot(TOKEN)
dp=Dispatcher()
db=sqlite3.connect(os.getenv('DB_PATH','guardian.sqlite3'))
db.execute('CREATE TABLE IF NOT EXISTS messages (connection TEXT, chat INTEGER, mid INTEGER, sender TEXT, body TEXT, kind TEXT, media TEXT, ts INTEGER, PRIMARY KEY(connection,chat,mid))')
db.commit()
async def allowed(connection, chat):
    if chat in EXCLUDED: return False
    c=await bot.get_business_connection(connection)
    return c.is_enabled and c.user.id==OWNER

def extract(m):
    kind=''; media=''
    if m.photo: kind='photo'; media=m.photo[-1].file_id
    else:
        for k in ('video','voice','video_note','document','audio','animation','sticker'):
            v=getattr(m,k,None)
            if v: kind=k; media=v.file_id; break
    return (m.text or m.caption or '',kind,media)

def save(m):
    body,kind,media=extract(m)
    sender=m.from_user.full_name if m.from_user else str(m.chat.id)
    db.execute('INSERT OR REPLACE INTO messages VALUES (?,?,?,?,?,?,?,?)',(m.business_connection_id,m.chat.id,m.message_id,sender,body,kind,media,int(time.time())))
    db.commit()

@dp.message(CommandStart())
async def start(m:Message):
    if m.from_user and m.from_user.id==OWNER:
        await m.answer('Guardian работает. Подключите бота к личным чатам в настройках Telegram.')

@dp.business_message()
async def incoming(m:Message):
    if not m.from_user or m.from_user.id==OWNER or m.has_protected_content: return
    if await allowed(m.business_connection_id,m.chat.id): save(m)

@dp.edited_business_message()
async def edited(m:Message):
    if not m.from_user or m.from_user.id==OWNER or m.has_protected_content: return
    if not await allowed(m.business_connection_id,m.chat.id): return
    old=db.execute('SELECT body FROM messages WHERE connection=? AND chat=? AND mid=?',(m.business_connection_id,m.chat.id,m.message_id)).fetchone()
    save(m)
    if old and old[0] != (m.text or m.caption or ''):
        await bot.send_message(OWNER,f'✏️ Изменено сообщение\nОт: {m.from_user.full_name}\nБыло: {old[0][:1700]}\nСтало: {(m.text or m.caption or "")[:1700]}')

@dp.deleted_business_messages()
async def deleted(e:BusinessMessagesDeleted):
    if not await allowed(e.business_connection_id,e.chat.id): return
    for mid in e.message_ids:
        key=(e.business_connection_id,e.chat.id,mid)
        row=db.execute('SELECT sender,body,kind,media FROM messages WHERE connection=? AND chat=? AND mid=?',key).fetchone()
        if not row: continue
        sender,body,kind,media=row
        await bot.send_message(OWNER,f'🗑 Удалено сообщение\nОт: {sender}\n{body[:3500]}')
        if kind and media:
            try: await getattr(bot,'send_'+kind)(OWNER,**{kind:media})
            except Exception: await bot.send_message(OWNER,'Медиа недоступно для повторной отправки.')
        db.execute('DELETE FROM messages WHERE connection=? AND chat=? AND mid=?',key); db.commit()

async def cleanup():
    while True:
        db.execute('DELETE FROM messages WHERE ts < ?',(int(time.time())-30*86400,)); db.commit()
        await asyncio.sleep(3600)

async def main():
    logging.basicConfig(level=logging.INFO)
    task=asyncio.create_task(cleanup())
    try: await dp.start_polling(bot)
    finally: task.cancel(); db.close()

if __name__=='__main__': asyncio.run(main())
