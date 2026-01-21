import asyncio
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# --- CONFIG ---
TOKEN = "8508955295:AAHJneyRqvBBT2_7gMVQ94iODkCjlcZkkx4"
ADMIN_IDS = [5139930493, 1019731362]  # Изменил имя на ADMIN_IDS (во множественном числе)

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Проверка на админа
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# --- DATABASE ---
db = sqlite3.connect("orders.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    contact TEXT,
    description TEXT,
    material TEXT,
    created_at TEXT
)
""")
db.commit()


@dp.message(Command("clear_orders"))
async def clear_orders_command(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("У вас нет доступа к этой команде.")
        return

    # Создаем клавиатуру подтверждения
    kb = ReplyKeyboardBuilder()
    kb.button(text="✅ Да, очистить все заказы")
    kb.button(text="❌ Нет, отменить")
    kb.adjust(1)

    await message.answer(
        "⚠️ Вы уверены, что хотите очистить ВСЕ заказы?\n"
        "Это действие нельзя отменить!",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )


@dp.message(lambda m: m.text == "✅ Да, очистить все заказы")
async def confirm_clear_orders(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    try:
        cursor.execute("DELETE FROM orders")
        db.commit()
        count = cursor.rowcount

        await message.answer(
            f"✅ База данных очищена. Удалено {count} заказов.",
            reply_markup=main_menu()
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка при очистке: {str(e)}")


@dp.message(lambda m: m.text == "❌ Нет, отменить")
async def cancel_clear_orders(message: types.Message):
    await message.answer("Очистка отменена.", reply_markup=main_menu())
def save_order(name, contact, description, material):
    cursor.execute(
        "INSERT INTO orders (name, contact, description, material, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, contact, description, material, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()

def get_orders():
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    return cursor.fetchall()

# --- FSM ---
class OrderForm(StatesGroup):
    name = State()
    description = State()
    material = State()
    confirm = State()

# --- KEYBOARDS ---
def main_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="🖨 Новый заказ")
    kb.button(text="ℹ️ О студии")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)

def material_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="PLA")
    kb.button(text="PETG")
    kb.button(text="ABS")
    kb.button(text="Другое")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)

def confirm_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="✅ Подтвердить заказ")
    kb.button(text="❌ Отменить")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)

# --- HANDLERS ---
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "Print_Hustle | 3D-печать\n\nВыберите действие:",
        reply_markup=main_menu()
    )

@dp.message(lambda m: m.text == "ℹ️ О студии")
async def about(message: types.Message):
    await message.answer(
        "Print_Hustle — студия 3D-печати.\n"
        "Прототипы, кастомные детали, малые серии.",
        reply_markup=main_menu()
    )

@dp.message(lambda m: m.text == "🖨 Новый заказ")
async def start_order(message: types.Message, state: FSMContext):
    await state.set_state(OrderForm.name)
    await message.answer("Как вас зовут?")

@dp.message(OrderForm.name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(OrderForm.description)
    await message.answer("Кратко опишите заказ:")

@dp.message(OrderForm.description)
async def get_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(OrderForm.material)
    await message.answer("Выберите материал:", reply_markup=material_menu())

@dp.message(OrderForm.material)
async def get_material(message: types.Message, state: FSMContext):
    user = message.from_user

    contact = (
        f"@{user.username}"
        if user.username
        else f"{user.full_name} (id:{user.id})"
    )

    await state.update_data(material=message.text, contact=contact)
    await state.set_state(OrderForm.confirm)

    data = await state.get_data()

    await message.answer(
        "📦 Проверьте заказ:\n\n"
        f"👤 {data['name']}\n"
        f"📞 {contact}\n"
        f"📝 {data['description']}\n"
        f"🧱 {message.text}",
        reply_markup=confirm_menu()
    )

@dp.message(OrderForm.confirm)
async def process_confirm(message: types.Message, state: FSMContext):
    if message.text == "✅ Подтвердить заказ":
        data = await state.get_data()
        await state.clear()

        save_order(
            data["name"],
            data["contact"],
            data["description"],
            data["material"]
        )

        # Отправляем уведомление ВСЕМ админам
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    "📦 Новый заказ Print_Hustle\n\n"
                    f"👤 {data['name']}\n"
                    f"📞 {data['contact']}\n"
                    f"📝 {data['description']}\n"
                    f"🧱 {data['material']}"
                )
            except Exception as e:
                print(f"Ошибка отправки админу {admin_id}: {e}")

        await message.answer(
            "✅ Заказ принят. Мы свяжемся с вами.",
            reply_markup=main_menu()
        )
    elif message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Заказ отменён.", reply_markup=main_menu())

@dp.message(Command("orders"))
async def show_orders(message: types.Message):
    # Используем функцию is_admin для проверки
    if not is_admin(message.from_user.id):
        await message.answer("У вас нет доступа к этой команде.")
        return

    orders = get_orders()
    if not orders:
        await message.answer("Заказов пока нет.")
        return

    text = "📋 Заказы:\n\n"
    for o in orders:
        text += (
            f"#{o[0]} | {o[5]}\n"
            f"Имя: {o[1]}\n"
            f"Контакт: {o[2]}\n"
            f"Описание: {o[3]}\n"
            f"Материал: {o[4]}\n\n"
        )

    await message.answer(text)

# --- RUN ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())