import os
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import ParseMode, InputMediaPhoto, InputMediaVideo
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.dispatcher import FSMContext
from aiogram.utils import executor

# Bot tokenini muhit o'zgaruvchilardan olish
API_TOKEN = os.environ.get('BOT_TOKEN')  # Heroku'da muhit o'zgaruvchisi sifatida saqlang
ADMIN_ID = [5875465209, 756199135]  # Admin ID
GROUP_USERNAMES = ['@Yuk_markazi_yuk_yukla','@yuk_markazi_yuk_uz','@jizzaxyukmarkazi25','@Yuk_markazi_Yuk_bor']  # Gruppalar usernames

bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)


class PostStates(StatesGroup):
    post_kutish = State()
    media_kutish = State()


@dp.message_handler(commands=['start'], user_id=ADMIN_ID)
async def cmd_start(message: types.Message):
    await message.answer("Xush kelibsiz, Admin!\nPostni boshlash uchun /post tugmasini bosing.")
    await PostStates.post_kutish.set()


@dp.message_handler(commands=['post'], state=PostStates.post_kutish, user_id=ADMIN_ID)
async def cmd_post(message: types.Message):
    await message.answer("Iltimos, post matnini yuboring.")
    await PostStates.post_kutish.set()


@dp.message_handler(state=PostStates.post_kutish, content_types=types.ContentType.TEXT, user_id=ADMIN_ID)
async def handle_post_text(message: types.Message, state: FSMContext):
    await state.update_data(post_text=message.text)
    await message.answer("Endi, media (rasmlar/videolar) ni yuboring. Tugatganingizda /done ni yuboring.")
    await PostStates.media_kutish.set()


@dp.message_handler(state=PostStates.media_kutish, content_types=[types.ContentType.PHOTO, types.ContentType.VIDEO],
                    user_id=ADMIN_ID)
async def handle_post_media(message: types.Message, state: FSMContext):
    data = await state.get_data()
    media = data.get('media', [])

    if message.photo:
        media.append(InputMediaPhoto(media=message.photo[-1].file_id, caption=message.caption if not media else ''))
    elif message.video:
        media.append(InputMediaVideo(media=message.video.file_id, caption=message.caption if not media else ''))

    await state.update_data(media=media)
    await message.answer(
        "Rasm/video qabul qilindi. Yana yubormoqchi bo'lsangiz davom eting, aks holda /done ni yuboring.")


@dp.message_handler(commands=['done'], state=PostStates.media_kutish, user_id=ADMIN_ID)
async def handle_done(message: types.Message, state: FSMContext):
    data = await state.get_data()
    post_text = data.get('post_text')
    media = data.get('media', [])

    if post_text and media:
        # Birinchi media elementiga matnni qo'shing
        if isinstance(media[0], InputMediaPhoto):
            media[0] = InputMediaPhoto(media=media[0].media, caption=post_text)
        elif isinstance(media[0], InputMediaVideo):
            media[0] = InputMediaVideo(media=media[0].media, caption=post_text)
    elif post_text:
        # Faqat matn bo'lsa
        media.append(InputMediaPhoto(media='', caption=post_text))

    await state.finish()
    await message.answer("Post qabul qilindi. Post har 30 daqiqada gruppalarga yuboriladi.")
    asyncio.create_task(send_posts_to_groups(media))


async def send_posts_to_groups(media):
    while True:
        for group in GROUP_USERNAMES:
            if media:
                await bot.send_media_group(group, media)
        await asyncio.sleep(1000)  # 30 daqiqa


@dp.message_handler()
async def handle_all_messages(message: types.Message):
    # Boshqa barcha xabarlarni e'tiborsiz qoldiring
    return


if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)