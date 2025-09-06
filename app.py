import os
import logging
import re
from aiogram import Bot, Dispatcher, types, executor
from aiogram.dispatcher.filters import Text
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from dotenv import load_dotenv

# Загружаем переменные окружения (для локальной разработки)
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота и диспетчера
bot = Bot(token=os.getenv(8363480463:AAHpf7CUsWLYex2NEi2FzkqvKUrGo0EPTd4))
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# Простая "база данных" в памяти (в реальном проекте нужно заменить на Redis или БД)
user_data_store = {}

# --- Машина состояний (FSM) для обработки шагов ---
class SolveProblem(StatesGroup):
    waiting_for_problem = State()
    waiting_for_solution = State()

# --- БАЗА ЗНАНИЙ: Текстовые шаблоны и объяснения ---
main_menu_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
main_menu_keyboard.row("📚 Новые темы", "🔄 Повторить тему")
main_menu_keyboard.row("✍️ Решить задачу", "✅ Проверить решение")
main_menu_keyboard.row("🧠 Решить за меня")

topics_keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
topics_keyboard.row("Линейные уравнения", "Системы уравнений")
topics_keyboard.row("Разложение на множители", "Степень с натуральным показателем")
topics_keyboard.row("◀️ Назад")

explanations = {
    "Линейные уравнения": 
        """
📖 **Тема: Решение линейных уравнений вида a*x + b = c**

**Алгоритм решения:**
1. Перенесите слагаемое без `x` (число `b`) в правую часть уравнения с противоположным знаком.
   `{a}x {b_sign} {b_abs} = {c}` -> `{a}x = {c} {b_sign_reversed} {b_abs}`
2. Посчитайте правую часть: `{a}x = {right_side}`
3. Разделите обе части уравнения на коэффициент перед `x` (на число `{a}`).
   `x = {right_side} / {a}`
4. Запишите ответ: `x = {answer}`

**Пример:**
Решим уравнение `2x + 6 = 12`.
1. Переносим 6: `2x = 12 - 6`
2. Считаем: `2x = 6`
3. Делим на 2: `x = 6 / 2`
4. Ответ: `x = 3`
        """,
    # ... (остальные темы можно оставить пока без изменений)
}

# --- НОВЫЕ ФУНКЦИИ ДЛЯ РАБОТЫ С УРАВНЕНИЯМИ ---

def parse_linear_equation(equation_text):
    """
    Пытается распарсить простое линейное уравнение вида ax + b = c.
    Возвращает коэффициенты a, b, c или None, если не удалось.
    Обрабатывает варианты: 2x+5=13, 3*x - 4 = 2, x + 1 = 0 и т.д.
    """
    # Приводим к одному формату: убираем пробелы, заменяем * на пустоту, обрабатываем ±
    eq_clean = equation_text.replace(" ", "").replace("*", "").replace("–", "-")
    
    # Основной regex pattern для поиска ax + b = c
    # pattern = r"([-\d]*)x([+\-]\d+)=([-\d]+)"
    pattern = r"([-\d]*)x([+\-]\d+)=([-\d]+)"
    match = re.search(pattern, eq_clean)
    
    if not match:
        # Пробуем паттерн для случаев типа x + 2 = 5 (где a=1) или -x + 3 = 1
        pattern_alt = r"([-\d]*)x([+\-]\d+)=([-\d]+)"
        match = re.search(pattern_alt, eq_clean)
        if not match:
            return None

    a_str, b_str, c_str = match.groups()
    
    # Обрабатываем коэффициент a
    if a_str == "":
        a = 1
    elif a_str == "-":
        a = -1
    else:
        a = int(a_str)
    
    # Коэффициенты b и c
    b = int(b_str)
    c = int(c_str)
    
    return a, b, c

def solve_linear_equation(a, b, c):
    """
    Решает уравнение ax + b = c.
    Возвращает корень и пошаговое решение в виде строки.
    """
    steps = []
    # Шаг 1: Переносим b в правую часть
    right_side = c - b
    sign = "+" if b >= 0 else ""
    steps.append(f"1. Переносим число в правую часть:\n`{a}x {sign}{b} = {c}` → `{a}x = {c} - {b}`\n")

    # Шаг 2: Вычисляем правую часть
    steps.append(f"2. Вычисляем:\n`{a}x = {right_side}`\n")

    # Шаг 3: Делим на коэффициент a
    if a == 1:
        answer = right_side
        steps.append(f"3. Делим на {a}:\n`x = {right_side}`")
    elif a == -1:
        answer = -right_side
        steps.append(f"3. Делим на {a}:\n`x = {right_side} / ({a}) = {answer}`")
    else:
        answer = right_side / a
        steps.append(f"3. Делим на {a}:\n`x = {right_side} / {a} = {answer}`")

    return answer, "\n".join(steps)

# --- ОБРАБОТЧИКИ КОМАНД И СООБЩЕНИЙ ---

@dp.message_handler(commands="start")
async def cmd_start(message: types.Message):
    await message.answer(f"Привет, {message.from_user.first_name}! Я твой помощник по алгебре 7 класса. 🤖\nВыбери, что хочешь сделать:", reply_markup=main_menu_keyboard)

@dp.message_handler(Text(equals="◀️ Назад"))
async def back_to_menu(message: types.Message):
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard)

@dp.message_handler(Text(equals=["📚 Новые темы", "🔄 Повторить тему"]))
async def choose_topic(message: types.Message):
    await message.answer("Выбери тему для изучения:", reply_markup=topics_keyboard)

@dp.message_handler(Text(equals=["Линейные уравнения", "Системы уравнений", "Разложение на множители", "Степень с натуральным показателем"]))
async def explain_topic(message: types.Message):
    topic = message.text
    if topic == "Линейные уравнения":
        # Улучшенный шаблон с подстановкой знаков
        example_text = explanations[topic].format(
            a=3, b_sign="+", b_abs=5, c=11,
            b_sign_reversed="-", right_side=6, answer=2
        )
        await message.answer(example_text, parse_mode="Markdown")
    else:
        await message.answer(f"Объяснение темы '{topic}' скоро будет добавлено! 🚀")
    await message.answer("Хочешь потренироваться? Нажми '✍️ Решить задачу' в главном меню.", reply_markup=main_menu_keyboard)

# --- ОБРАБОТКА КОМАНДЫ "РЕШИТЬ ЗА МЕНЯ" ---
@dp.message_handler(Text(equals="🧠 Решить за меня"))
async def cmd_solve_for_me(message: types.Message):
    await message.answer("Пришли мне уравнение, и я решу его с пошаговым объяснением. Например: `2x + 5 = 13`", parse_mode="Markdown")
    await SolveProblem.waiting_for_problem.set()

@dp.message_handler(state=SolveProblem.waiting_for_problem)
async def process_problem(message: types.Message, state: FSMContext):
    user_problem = message.text
    user_id = message.from_user.id

    # Сохраняем задачу пользователя в нашу "базу данных"
    user_data_store[user_id] = {"last_problem": user_problem}

    # Пытаемся распарсить линейное уравнение
    coefficients = parse_linear_equation(user_problem)

    if coefficients:
        a, b, c = coefficients
        # Решаем уравнение и получаем ответ и шаги
        answer, solution_steps = solve_linear_equation(a, b, c)
        
        # Сохраняем ответ для последующей проверки
        user_data_store[user_id]["last_solution"] = answer

        # Отправляем пользователю пошаговое решение
        await message.answer(f"🔍 Решаю уравнение: `{user_problem}`\n")
        await message.answer(solution_steps, parse_mode="Markdown")
        await message.answer(f"🎯 **Ответ:** `x = {answer}`\n\nА теперь попробуй решить самостоятельно и пришли мне своё решение для проверки!", parse_mode="Markdown", reply_markup=main_menu_keyboard)

    else:
        # Если не удалось распарсить
        await message.answer("Пока что я умею решать только линейные уравнения вида `ax + b = c`.\nНапример: `2x - 5 = 13` или `x + 10 = 5`. Попробуй еще раз.")

    await state.finish()

# --- ОБРАБОТКА КОМАНДЫ "ПРОВЕРИТЬ РЕШЕНИЕ" ---
@dp.message_handler(Text(equals="✅ Проверить решение"))
async def cmd_check_solution(message: types.Message):
    user_id = message.from_user.id
    # Проверяем, есть ли сохраненная задача у пользователя
    if user_id in user_data_store and "last_problem" in user_data_store[user_id]:
        last_problem = user_data_store[user_id]["last_problem"]
        await message.answer(f"Пришли мне своё решение задачи: `{last_problem}`\n\nПросто напиши по шагам, как ты решал, или пришли окончательный ответ.", parse_mode="Markdown")
    else:
        await message.answer("Пришли мне решение задачи. Например:\n`2x + 5 = 13`\n`2x = 13 - 5`\n`2x = 8`\n`x = 4`", parse_mode="Markdown")
    
    await SolveProblem.waiting_for_solution.set()

@dp.message_handler(state=SolveProblem.waiting_for_solution)
async def check_solution(message: types.Message, state: FSMContext):
    user_solution = message.text
    user_id = message.from_user.id
    feedback = ""

    # Пытаемся извлечь числовой ответ пользователя (самый простой способ проверки)
    # Ищем паттерны типа "x=4", "ответ: 4", "4"
    answer_patterns = [
        r"[xх]\s*[==\:]\s*([-\d\.]+)",  # x=4, х=4, x = 4.5
        r"[оo]твет\s*[=\:\-]\s*([-\d\.]+)",  # ответ=4, ответ:4
        r"^\\s*([-]?\\d+\.?\\d*)\\s*$"  # просто число 4
    ]

    user_answer = None
    for pattern in answer_patterns:
        match = re.search(pattern, user_solution.lower().replace(",", "."))
        if match:
            try:
                user_answer = float(match.group(1))
                break
            except ValueError:
                continue

    # Проверяем, есть ли с чем сравнивать
    if user_id in user_data_store and "last_solution" in user_data_store[user_id]:
        correct_answer = user_data_store[user_id]["last_solution"]
        
        if user_answer is not None:
            # Сравниваем ответы с допустимой погрешностью
            if abs(user_answer - correct_answer) < 0.001:
                feedback = "✅ **Верно!** Отличная работа! Ты правильно решил уравнение!"
            else:
                feedback = f"❌ **Пока неверно.** Твой ответ: `{user_answer}`, а должно быть `{correct_answer}`. Проверь вычисления."
        else:
            feedback = "Я не нашел в твоем решении окончательного ответа. Убедись, что ты записал, чему равен x."
    else:
        feedback = "Спасибо за решение! К сожалению, я не могу найти исходную задачу для проверки. Начни сначала, используя кнопку '🧠 Решить за меня'."

    await message.answer(feedback, parse_mode="Markdown", reply_markup=main_menu_keyboard)
    await state.finish()

# Запуск бота
if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
