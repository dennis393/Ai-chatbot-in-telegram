import asyncio
from aiogram import Bot, Dispatcher
from fastapi import FastAPI
from config import settings
from orm_from_llm import Base, lifespan
from tg_bot import router  

app = FastAPI(lifespan=lifespan)


def main():
    return {"message": "AI chatbot in telegramm"}


dp = Dispatcher()
dp.include_router(router)  

#Основная функция для запуска бота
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
