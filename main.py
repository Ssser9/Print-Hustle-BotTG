import asyncio
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# --- CONFIG ---
TOKEN = "8508955295:AAHJneyRqvBBT2_7gMVQ94iODkCjlcZkkx4"
ADMIN_IDS = [5139930493, 1019731362]

bot = Bot(token=TOKEN)
dp = Dispatcher()


# Проверка на админа
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# --- DATABASE ---
db = sqlite3.connect("orders.db", check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    contact TEXT,
    description TEXT,
    material TEXT,
    status TEXT DEFAULT 'Новый',
    created_at TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE,
    description TEXT,
    pros TEXT,
    cons TEXT,
    price_per_kg REAL DEFAULT 1000
)
""")

# Добавляем материалы, если их нет
default_materials = [
    ("PLA", "Самый популярный материал для 3D-печати",
     "Экологичный, легкий в печати, минимальная усадка, широкий выбор цветов",
     "Низкая термостойкость, хрупкость",
     800),
    ("PETG", "Прочный и долговечный материал",
     "Высокая прочность, устойчивость к влаге и химикатам, гибкость",
     "Требует более высоких температур печати, может быть липким",
     1200),
    ("ABS", "Прочный промышленный пластик",
     "Высокая термостойкость, ударопрочность, подходит для механических деталей",
     "Выделяет вредные пары, требует подогреваемого стола, высокая усадка",
     1000),
    ("TPU", "Гибкий резиноподобный материал",
     "Эластичность, износостойкость, амортизирующие свойства",
     "Сложная печать, медленная скорость",
     1500),
    ("NYLON", "Высокопрочный инженерный пластик",
     "Высокая прочность, износостойкость, устойчивость к температурам",
     "Требует специальных условий печати, гигроскопичен",
     2000)
]

for material in default_materials:
    try:
        cursor.execute(
            "INSERT OR IGNORE INTO materials (name, description, pros, cons, price_per_kg) VALUES (?, ?, ?, ?, ?)",
            material
        )
    except:
        pass

db.commit()


def save_order(name, contact, description, material):
    cursor.execute(
        "INSERT INTO orders (name, contact, description, material, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, contact, description, material, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    return cursor.lastrowid


def get_orders(status=None):
    if status:
        cursor.execute("SELECT * FROM orders WHERE status = ? ORDER BY id DESC", (status,))
    else:
        cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    return cursor.fetchall()


def get_material_info(material_name):
    cursor.execute("SELECT * FROM materials WHERE name = ?", (material_name,))
    return cursor.fetchone()


def update_order_status(order_id, status):
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    db.commit()


# --- FSM ---
class OrderForm(StatesGroup):
    name = State()
    description = State()
    material = State()
    confirm = State()


# --- MATERIALS INFO ---
MATERIALS_INFO = {
    "PLA": {
        "name": "PLA",
        "description": "Самый простой и популярный материал",
        "usage": "Подходит для декора, прототипов, подарков",
        "temp": "190–220°C",
        "pros": "Лёгкая печать, красивый внешний вид",
        "cons": "Не любит жару и нагрузку",
        "recommend": "Идеально, если вы заказываете 3D-печать впервые"
    },
    "PETG": {
        "name": "PETG",
        "description": "Прочный и универсальный пластик",
        "usage": "Функциональные детали, корпуса, крепления",
        "temp": "230–250°C",
        "pros": "Прочность, влагостойкость",
        "cons": "Чуть сложнее PLA",
        "recommend": "Отличный баланс цены и надёжности"
    },
    "ABS": {
        "name": "ABS",
        "description": "Прочный материал для техники",
        "usage": "Корпуса, автодетали, механизмы",
        "temp": "230–260°C",
        "pros": "Термостойкость, ударопрочность",
        "cons": "Требует правильных условий печати",
        "recommend": "Подходит для технических задач"
    },
    "TPU": {
        "name": "TPU",
        "description": "Гибкий и резиноподобный материал",
        "usage": "Чехлы, прокладки, амортизаторы",
        "temp": "210–230°C",
        "pros": "Гибкость, износостойкость",
        "cons": "Медленная печать",
        "recommend": "Если деталь должна гнуться, а не ломаться"
    },
    "NYLON": {
        "name": "NYLON",
        "description": "Очень прочный инженерный пластик",
        "usage": "Нагруженные и рабочие детали",
        "temp": "240–260°C",
        "pros": "Максимальная прочность",
        "cons": "Требует подготовки",
        "recommend": "Для серьёзных задач и нагрузок"
    }
}



# --- KEYBOARDS ---
def main_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="🖨 Новый заказ")
    kb.button(text="ℹ️ О студии")
    kb.button(text="📚 Материалы")
    kb.button(text="📦 Мои заказы")
    kb.adjust(2, 2)
    return kb.as_markup(resize_keyboard=True)


def material_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="PLA")
    kb.button(text="PETG")
    kb.button(text="ABS")
    kb.button(text="TPU")
    kb.button(text="NYLON")
    kb.button(text="Другое")
    kb.button(text="↩️ Назад")
    kb.adjust(2, 2, 2, 1)
    return kb.as_markup(resize_keyboard=True)


def confirm_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="✅ Подтвердить заказ")
    kb.button(text="✏️ Изменить материал")
    kb.button(text="❌ Отменить заказ")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)


def admin_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="📋 Все заказы")
    kb.button(text="🆕 Новые заказы")
    kb.button(text="🚚 В работе")
    kb.button(text="✅ Завершенные")
    kb.button(text="🧹 Очистить заказы")
    kb.button(text="↩️ Главное меню")
    kb.adjust(2, 2, 2)
    return kb.as_markup(resize_keyboard=True)


def back_to_main():
    kb = ReplyKeyboardBuilder()
    kb.button(text="↩️ Главное меню")
    return kb.as_markup(resize_keyboard=True)


# --- INLINE KEYBOARDS ---
def order_actions_keyboard(order_id):
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ В работу", callback_data=f"status_work_{order_id}")
    builder.button(text="✅ Завершить", callback_data=f"status_done_{order_id}")
    builder.button(text="❌ Удалить", callback_data=f"delete_{order_id}")
    builder.adjust(2, 1)
    return builder.as_markup()


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def get_user_contact(user: types.User) -> str:
    """Получает контакт пользователя"""
    if user.username:
        return f"@{user.username}"
    elif user.first_name:
        name_parts = []
        if user.first_name:
            name_parts.append(user.first_name)
        if user.last_name:
            name_parts.append(user.last_name)
        full_name = " ".join(name_parts)
        return f"{full_name} (id:{user.id})"
    else:
        return f"Пользователь (id:{user.id})"


# --- HANDLERS ---
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "🖨 Print_Hustle | Студия 3D-печати\n\n"
        "Выберите действие:",
        reply_markup=main_menu()
    )


@dp.message(lambda m: m.text == "↩️ Главное меню")
async def back_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu())


@dp.message(lambda m: m.text == "ℹ️ О студии")
async def about(message: types.Message):
    await message.answer(
        "<b>🖨 Print Hustle — студия 3D-печати</b>\n\n"
        "Мы печатаем детали на заказ — от идеи до готового изделия.\n\n"
        "<b>Как это работает:</b>\n"
        "1️⃣ Вы описываете задачу\n"
        "2️⃣ Мы помогаем выбрать материал\n"
        "3️⃣ Считаем цену и сроки\n"
        "4️⃣ Печатаем и отправляем\n\n"
        "<b>Подходит для:</b>\n"
        "• прототипов\n"
        "• деталей и корпусов\n"
        "• подарков и хобби\n\n"
        "⏱ Сроки: 1–3 дня\n"
        "🚚 Доставка по РФ\n\n"
        "<b>Связь:</b>\n"
        "@SShishkin9\n"
        "@TIMCHENKO52",
        parse_mode="HTML",
        reply_markup=main_menu()
    )




@dp.message(lambda m: m.text == "📚 Материалы")
async def show_materials(message: types.Message):
    await message.answer(
        "<b>🧱 Материалы для печати</b>\n\n"
        "Выберите материал — мы покажем, для чего он лучше всего подходит.",
        parse_mode="HTML",
        reply_markup=material_menu()
    )


@dp.message(lambda m: m.text in MATERIALS_INFO.keys())
async def material_detail(message: types.Message, state: FSMContext):
    material = MATERIALS_INFO[message.text]

    response = (
        f"<b>🧱 {material['name']}</b>\n\n"
        f"{material['description']}\n\n"
        f"<b>Подходит для:</b>\n{material['usage']}\n\n"
        f"<b>Плюсы:</b> {material['pros']}\n"
        f"<b>Минусы:</b> {material['cons']}\n\n"
        f"💡 <b>Совет:</b> {material['recommend']}"
    )

    await state.update_data(material=message.text)

    kb = ReplyKeyboardBuilder()
    kb.button(text=f"✅ Выбрать {message.text}")
    kb.button(text="📚 Другие материалы")
    kb.button(text="↩️ Главное меню")
    kb.adjust(1, 2)

    await message.answer(response, parse_mode="HTML", reply_markup=kb.as_markup())



@dp.message(lambda m: m.text.startswith("✅ Выбрать "))
async def select_material(message: types.Message, state: FSMContext):
    material = message.text.replace("✅ Выбрать ", "")

    # Получаем данные из состояния
    data = await state.get_data()
    user = message.from_user

    # Получаем контакт пользователя
    contact = get_user_contact(user)

    # Обновляем данные
    await state.update_data(material=material, contact=contact)
    await state.set_state(OrderForm.confirm)

    # Получаем обновленные данные
    data = await state.get_data()

    material_info = MATERIALS_INFO.get(material, {"name": material})

    await message.answer(
        f"🧱 <b>Выбран материал:</b> {material_info['name']}\n\n"
        f"📦 <b>Детали заказа:</b>\n"
        f"👤 <b>Имя:</b> {data.get('name', 'Не указано')}\n"
        f"📞 <b>Контакт:</b> {data.get('contact', contact)}\n"
        f"📝 <b>Описание:</b> {data.get('description', 'Не указано')}\n\n"
        "Подтвердите заказ:",
        parse_mode="HTML",
        reply_markup=confirm_menu()
    )


@dp.message(lambda m: m.text == "📦 Мои заказы")
async def my_orders(message: types.Message):
    await message.answer(
        "📞 <b>Для проверки статуса заказа</b>\n\n"
        "Свяжитесь с менеджером: @TIMCHENKO52, @SShishkin9\n",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


@dp.message(lambda m: m.text == "🖨 Новый заказ")
async def start_order(message: types.Message, state: FSMContext):
    # Сразу сохраняем контакт пользователя
    user = message.from_user
    contact = get_user_contact(user)
    await state.update_data(contact=contact)

    await state.set_state(OrderForm.name)
    await message.answer("Как вас зовут?")


@dp.message(OrderForm.name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(OrderForm.description)
    await message.answer("Опишите ваш заказ:\n(размеры, назначение, особенности)")


@dp.message(OrderForm.description)
async def get_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(OrderForm.material)

    await message.answer(
        "🧱 <b>Выберите материал:</b>\n\n"
        "Нажмите на материал для подробного описания",
        parse_mode="HTML",
        reply_markup=material_menu()
    )


@dp.message(OrderForm.material)
async def get_material(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderForm.description)
        await message.answer("Введите материал для заказа заново:")
        return

    if message.text in MATERIALS_INFO:
        await material_detail(message, state)
    elif message.text == "Другое":
        await state.update_data(material="Другой материал")
        await process_material_selection(message, state)
    else:
        await message.answer("Выберите материал из списка:", reply_markup=material_menu())


async def process_material_selection(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user = message.from_user
    contact = get_user_contact(user)

    # Убедимся, что контакт есть в данных
    if 'contact' not in data:
        await state.update_data(contact=contact)
        data = await state.get_data()

    await state.set_state(OrderForm.confirm)

    material = data.get('material', 'Не указан')
    material_info = MATERIALS_INFO.get(material, {"name": material})

    await message.answer(
        f"📦 <b>Проверьте заказ:</b>\n\n"
        f"👤 <b>Имя:</b> {data.get('name', 'Не указано')}\n"
        f"📞 <b>Контакт:</b> {data.get('contact', contact)}\n"
        f"📝 <b>Описание:</b> {data.get('description', 'Не указано')}\n"
        f"🧱 <b>Материал:</b> {material_info['name']}\n\n"
        "Всё верно?",
        parse_mode="HTML",
        reply_markup=confirm_menu()
    )


@dp.message(OrderForm.confirm)
async def process_confirm(message: types.Message, state: FSMContext):
    if message.text == "✅ Подтвердить заказ":
        data = await state.get_data()
        user = message.from_user

        # Получаем контакт из данных или создаем новый
        contact = data.get('contact')
        if not contact:
            contact = get_user_contact(user)

        # Проверяем, что все необходимые данные есть
        if not all(key in data for key in ['name', 'description', 'material']):
            await message.answer("❌ Ошибка: не все данные заполнены. Начните заказ заново.",
                                 reply_markup=main_menu())
            await state.clear()
            return

        await state.clear()

        order_id = save_order(
            data["name"],
            contact,
            data["description"],
            data["material"]
        )

        # Отправляем уведомление админам
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    f"📦 <b>НОВЫЙ ЗАКАЗ #{order_id}</b>\n\n"
                    f"👤 <b>Имя:</b> {data['name']}\n"
                    f"📞 <b>Контакт:</b> {contact}\n"
                    f"📝 <b>Описание:</b> {data['description']}\n"
                    f"🧱 <b>Материал:</b> {data['material']}\n\n"
                    f"🕒 <b>Время:</b> {datetime.now().strftime('%H:%M %d.%m.%Y')}",
                    parse_mode="HTML",
                    reply_markup=order_actions_keyboard(order_id)
                )
            except Exception as e:
                print(f"Ошибка отправки админу {admin_id}: {e}")

        await message.answer(
            f"✅ <b>Заказ #{order_id} принят!</b>\n\n"
            "📞 Мы свяжемся с вами как можно раньше (в течение 24 часов).\n"
            "⏳ Примерное время выполнения: 1-3 дня\n\n"
            "Для связи: \n"
            "@SShishkin9\n"
            "@TIMCHENKO52",

            parse_mode="HTML",
            reply_markup=main_menu()
        )

    elif message.text == "✏️ Изменить материал":
        await state.set_state(OrderForm.material)
        await message.answer("Выберите новый материал:", reply_markup=material_menu())

    elif message.text == "❌ Отменить заказ":
        await state.clear()
        await message.answer("Заказ отменён.", reply_markup=main_menu())


@dp.message(lambda m: m.text == "⚙️ Админ-панель")
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("У вас нет доступа.")
        return

    orders_count = len(get_orders())
    new_orders = len(get_orders('Новый'))

    await message.answer(
        f"⚙️ <b>Админ-панель</b>\n\n"
        f"📊 Статистика:\n"
        f"• Всего заказов: {orders_count}\n"
        f"• Новых: {new_orders}\n\n"
        "Выберите действие:",
        parse_mode="HTML",
        reply_markup=admin_menu()
    )


@dp.message(lambda m: m.text in ["📋 Все заказы", "🆕 Новые заказы", "🚚 В работе", "✅ Завершенные"])
async def show_filtered_orders(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    status_map = {
        "📋 Все заказы": None,
        "🆕 Новые заказы": "Новый",
        "🚚 В работе": "В работе",
        "✅ Завершенные": "Завершен"
    }

    status = status_map[message.text]
    orders = get_orders(status)

    if not orders:
        await message.answer(f"Заказов с статусом '{status or 'любым'}' нет.")
        return

    text = f"📋 <b>{message.text}:</b>\n\n"
    for order in orders[:10]:  # Ограничим показ
        text += (
            f"<b>#{order[0]}</b> | {order[6]} | {order[5]}\n"
            f"👤 {order[1]}\n"
            f"📞 {order[2]}\n"
            f"📝 {order[3][:50]}...\n"
            f"🧱 {order[4]}\n\n"
        )

    if len(orders) > 10:
        text += f"<i>... и ещё {len(orders) - 10} заказов</i>"

    await message.answer(text, parse_mode="HTML", reply_markup=admin_menu())


# --- INLINE HANDLERS ---
@dp.callback_query(lambda c: c.data.startswith('status_'))
async def process_status_change(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return

    _, action, order_id = callback.data.split('_')
    status_map = {'work': 'В работе', 'done': 'Завершен'}

    if action in status_map:
        update_order_status(order_id, status_map[action])

        # Обновляем сообщение
        await callback.message.edit_text(
            f"{callback.message.text}\n\n"
            f"🔄 <b>Статус изменен на: {status_map[action]}</b>",
            parse_mode="HTML"
        )
        await callback.answer(f"Статус обновлен на: {status_map[action]}")
    else:
        await callback.answer("Неизвестное действие")


@dp.callback_query(lambda c: c.data.startswith('delete_'))
async def process_delete(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return

    _, order_id = callback.data.split('_')
    cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    db.commit()

    await callback.message.delete()
    await callback.answer(f"Заказ #{order_id} удален")


@dp.message(lambda m: m.text == "🧹 Очистить заказы")
async def clear_orders_prompt(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    kb = ReplyKeyboardBuilder()
    kb.button(text="⚠️ Да, очистить ВСЕ")
    kb.button(text="❌ Нет, отменить")
    kb.adjust(1)

    await message.answer(
        "⚠️ <b>ОПАСНОЕ ДЕЙСТВИЕ</b>\n\n"
        "Вы уверены, что хотите удалить ВСЕ заказы?\n"
        "Это действие нельзя отменить!",
        parse_mode="HTML",
        reply_markup=kb.as_markup()
    )


@dp.message(lambda m: m.text == "⚠️ Да, очистить ВСЕ")
async def confirm_clear_orders(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    try:
        cursor.execute("DELETE FROM orders")
        db.commit()
        count = cursor.rowcount

        await message.answer(
            f"✅ База данных очищена. Удалено {count} заказов.",
            reply_markup=admin_menu()
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")


@dp.message(lambda m: m.text == "❌ Нет, отменить")
async def cancel_clear(message: types.Message):
    await message.answer("Действие отменено.", reply_markup=admin_menu())


@dp.message(Command("help"))
async def help_command(message: types.Message):
    help_text = (
        "🖨 <b>Print_Hustle Bot Help</b>\n\n"
        "📌 <b>Основные команды:</b>\n"
        "/start - Главное меню\n"
        "/help - Эта справка\n"
        "/orders - Просмотр заказов (админы)\n\n"
        "📌 <b>Меню:</b>\n"
        "• 🖨 Новый заказ - Создание заказа\n"
        "• 📚 Материалы - Описание материалов\n"
        "• 📦 Мои заказы - Информация о заказах\n"
        "• ℹ️ О студии - Информация о нас\n"
        "• ⚙️ Админ-панель - Управление (админы)\n\n"
        "📞 <b>Поддержка:</b> @TIMCHENKO52"
    )
    await message.answer(help_text, parse_mode="HTML")


@dp.message(Command("orders"))
async def show_orders_cmd(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("У вас нет доступа.")
        return

    await admin_panel(message)


# Обработчик для админ-кнопки в главном меню
@dp.message()
async def handle_all_messages(message: types.Message):
    # Если пользователь админ и написал что-то необработанное
    if is_admin(message.from_user.id) and message.text not in [
        "🖨 Новый заказ", "ℹ️ О студии", "📚 Материалы", "📦 Мои заказы",
        "↩️ Главное меню", "📋 Все заказы", "🆕 Новые заказы", "🚚 В работе",
        "✅ Завершенные", "🧹 Очистить заказы", "⚠️ Да, очистить ВСЕ",
        "❌ Нет, отменить"
    ]:
        await admin_panel(message)
    else:
        await message.answer("Используйте меню для навигации", reply_markup=main_menu())


# --- RUN ---
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен")
    finally:
        db.close()