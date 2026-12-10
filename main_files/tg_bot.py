from aiogram import Router, F
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender
from sqlalchemy import select, delete

from config import settings
from orm_from_llm import chatHistory, LongMemory, async_session
from eks import llm_ans



router = Router()


#Хэндлер для того, чтобы после команды /start ботом мог пользоваться оперделенный человек, т.к бот публичный им может воспользоваться кто угодно   
@router.message(CommandStart())
async def hi_func(message: Message):
    user_id = message.from_user.id
    if user_id != settings.MY_TG_ID:
        await message.answer("Вы не можете пользоваться этим ботом")
        return
    await message.answer("Привет я Ася, я переехала в телеграм теперь мы можем общаться в здесь")

#Через команду заносим данные которые надо чтобы ии помнил всегда
@router.message(Command("remember_this")) 
async def remember_long_time(message: Message, command: CommandObject):
    user_id = message.from_user.id
    async with async_session() as sess:
        if message.from_user.id != settings.MY_TG_ID:
            return
        if not command.args:
            await message.answer("После команды /remember ничего нет, укажи")
            return
        sess.add(LongMemory(category="user", fact=command.args))
        await sess.commit()
    await message.answer("Запомнила")

#Очистка временной памяти    
@router.message(Command("clear"))
async def clear_short_memory(message: Message):
    if message.from_user.id != settings.MY_TG_ID:
        return
    async with async_session() as sess:
        await sess.execute(delete(chatHistory))
        await sess.commit()
    await message.answer("Короткая память очищена")

#Для вывода фактов о пользователе в виде списка
@router.message(Command("memory"))
async def delete_fact(message: Message, command: CommandObject):
    if message.from_user.id != settings.MY_TG_ID:
        return
    async with async_session() as sess:
        res = await sess.execute(select(LongMemory))
        facts = res.scalars().all()
        if not facts:
            await message.answer("Память пуста.")
            return 
        facts = "\n".join(f"{f.id}. {f.fact}" for f in facts)
        await message.answer(facts)

#Ужаляем конкретный факт о пользователе
@router.message(Command("forget"))
async def forget_fact(message: Message, command: CommandObject):
    if message.from_user.id != settings.MY_TG_ID:
        return
    # command.args это текст после команды: для "/forget 5" будет "5"
    if not command.args or not command.args.isdigit():
        await message.answer("После команды /forget надо указать номер факта")
        return
    fact_id = int(command.args)
    async with async_session() as sess:
        result = await sess.execute(
            delete(LongMemory).where(LongMemory.id == fact_id)
        )
        await sess.commit()
        
        
#rowcount («количество строк») это число строк, которые базе данных пришлось затронуть при выполнении запроса.
#Когда делается DELETE, UPDATE или INSERT, база после выполнения сообщает, сколько строк она изменила. 
#SQLAlchemy кладёт это число в result.rowcount.
    if result.rowcount == 0:
        await message.answer("Факта с таким номером нет.")
    else:
        await message.answer("Факт удалён.")
    
#Сохраняем сообщения в память бота    
async def save_message(role: str, content: str):
    async with async_session() as sess:
        sess.add(chatHistory(role=role, content=content))
        await sess.commit()
        
#Поднимаем последние 30 собщений чтобы ИИ был в курсе диалога
async def get_30_last_messages(limit=30):
    async with async_session() as sess:
        res = await sess.execute(select(chatHistory).order_by(chatHistory.id.desc()).limit(limit))
        messages = res.scalars().all()
        return [{"role": m.role, "content": m.content} for m in reversed(messages)]
    
#Возвращаем все факты из долгой памяти ИИ
async def get_all_facts():
    async with async_session() as sess:
        res = await sess.execute(select(LongMemory))
        messages = res.scalars().all()
        return [x.fact for x in messages]
            
        
#Условие означает что хендлер сработает только на сообщения, где есть текст (F.text) и текст не начинается с / (~ означает «не»).
@router.message(F.text & ~F.text.startswith("/"))
async def chat(message: Message):
    if message.from_user.id != settings.MY_TG_ID:
        return
    async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
        await save_message("user", message.text) #Сохраняем сообщения в базу
        history = await get_30_last_messages(30)
        facts = await get_all_facts()
        answer = await llm_ans(history, facts)   
    if not answer:
        await message.answer("Бесплатные модели могут вернуть пустой ответ, попробуйте еще разок")
        return
    else:   
        await save_message("assistant", "answer")
        await message.answer(answer) #Отправка ответа в тг
    
'''
#Тут углубленное изучение aiogram V3
from datetime import datetime
import asyncio  
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InputRichMessage 
from config import settings
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.utils.deep_linking import create_start_link

dp = Dispatcher()


#тут принимается любое сообщение
@dp.message()                            
async def any_message(                   
        message: Message,                
):
    await message.answer("Hello world!")


#Эта функция принимает только текст, например дату и время, два хендлера под другом это ИЛИ, @dp.message(F.text, F.chat.id == 123456) -> И
@dp.message(F.text == "Дата")
@dp.message(F.text == "дата")
async def current_data(message: Message):
    await message.answer(f"У бота сейчас{datetime.now().strftime("%d.%m.%Y")}")

@dp.message(F.text == "Время")
@dp.message(F.text == "время")
async def current_time(message: Message):
    await message.answer(f"У бота сейчас на часах {datetime.now().strftime("%H:%M")}")

#хендлер реагирует на команду и отправляет приветствие
@dp.message(Command("start"))
async def cmd_start( message: Message,):
    await message.answer("Привет и добро пожаловать!")

#CommandObject здесь    
@dp.message(Command("set_timer"))
async def timer(message: Message, command: CommandObject):
    if command.args is None:
        await message.answer("Ошибка, аргуметы не переданы")
        return
    # Пробуем разделить аргументы на две части по первому встречному пробелу
    try:
        delay_time, text_to_send = command.args.split(" ", maxsplit=1)
    # Если получилось меньше двух частей, вылетит ValueError
    except ValueError:
        await message.answer(
            "Ошибка: неправильный формат команды.\n"
            "Правильный формат: /set_timer ВРЕМЯ ТЕКСТ\n"
            "Например: /set_timer 5m таймер на пять минут")
        return
    
    await message.answer(
        "Таймер добавлен!\n"
        f"Время: {delay_time}\n"
        f"Текст: {text_to_send}")

#Диплинк  
@dp.message(Command("help"))
@dp.message(CommandStart(deep_link=True))     
async def cmd_help(message: Message):
    await message.answer("Это сообщение показывается как на команду /help, так и по диплинку t.me/bot?start=help") 

#генерация ссылок, делается автоматически
async def link(message: Message):
    link = await create_start_link(bot, "secretfile_42")   
    await message.answer(link)


@dp.message(Command("answer_and_reply"))
async def cmd_answer_and_reply(message: Message, bot: Bot):
    await message.answer(
        "Отправка сообщения в тот же чат")
    
    await message.reply(
        "Отправка сообщения в тот же чат "
        "как ответ на команду")
    
    await bot.send_message(
        chat_id=-1001234567890,
        text="А это сообщение отправлено в другую группу"
    )    





REPORT_HTML = """\
<h1>Отчёт за квартал</h1>
<p>Небольшой пример того, как <b>Rich Messages</b> держат структуру: здесь есть \
заголовки разного уровня, таблица, формула и сноска<sup><a name="ref-1"></a><a href="#note-1">1</a></sup>.</p>
<h2>Ключевые метрики</h2>
<table bordered striped compact>
<tr><th align="left">Метрика</th><th align="right">Было</th><th align="right">Стало</th></tr>
<tr><td align="left">MRR</td><td align="right">$35k</td><td align="right">$42k</td></tr>
<tr><td align="left">Активные чаты</td><td align="right">1 240</td><td align="right">1 510</td></tr>
<tr><td align="left">Отвалившиеся боты</td><td align="right">12</td><td align="right">7</td></tr>
</table>
<h2>Немного математики</h2>
<p>Прирост считаем по простой формуле:</p>
<tg-math-block>rate = (new - old) / old</tg-math-block>
<blockquote>Это блочная цитата. Внутри неё можно держать <i>курсив</i>, \
<code>код</code> и даже <tg-spoiler>спойлер</tg-spoiler>.</blockquote>

<footer>1. Цифры выдуманы для примера и ничего не отражают. <a name="note-1"></a><a href="#ref-1">↩️</a></footer>



@dp.message(Command("sendrich"))
async def cmd_send_rich(message: Message):
    await message.answer_rich(rich_message=InputRichMessage(html=REPORT_HTML),)    
    
    
async def main():
    token = settings.TG_TOKEN        
    if not token:                        
        error = "No token provided"      
        raise ValueError(error)          
    bot = Bot(token=token)               

    print("Starting bot...")
    try:
        await dp.start_polling(bot)      
    finally:
        print("Bot stopped")


if __name__ == '__main__':
    asyncio.run(main())
    
'''