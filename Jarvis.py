# подключаю библиотеки
import json
import sys
import sounddevice as sd
import vosk
import datetime
import time
import ctypes
import queue
import webbrowser
import os
import random
import pymorphy3
from rapidfuzz import fuzz, process
import urllib.parse

# Инициализируем морфологический анализатор
morph = pymorphy3.MorphAnalyzer()

# Части речи, которые не нужно нормализовывать
KEEP_ORIGINAL_POS = {'PREP', 'CONJ', 'PRCL', 'INTJ', 'NPRO', 'ADVB'}

def normalize_text(text):
    """Приводит знаменательные части речи к нормальной форме."""
    if not text:
        return ""
    words = text.split()
    normalized_words = []
    for word in words:
        try:
            parsed = morph.parse(word)[0]
            if parsed.tag.POS in KEEP_ORIGINAL_POS:
                normalized_words.append(word)  # служебные не меняем
            else:
                normalized_words.append(parsed.normal_form)
        except:
            normalized_words.append(word)
    return ' '.join(normalized_words)

def print_normalized_info(text, score=100.0):
    """Выводит нормализованную версию текста и процент совпадения."""
    normalized = normalize_text(text.lower())
    print(f"📝 Нормализованный запрос: '{normalized}'")
    print(f"📊 Совпадение: {score:.2f}%")

# Ключевые слова для YouTube (включая возможные варианты распознавания)
YOUTUBE_KEYWORDS_RAW = {
    "ютуб", "ютубе", "ютуба", "ютюб", "ютюбе", "ютюба",
    "ютьюб", "ютьюбе", "ютьюба", "youtube",
    "юту", "ютю"  # короткие оставляем, но будем использовать сортировку
}
# Сортируем по убыванию длины, чтобы сначала искать более длинные совпадения
YOUTUBE_KEYWORDS = sorted(YOUTUBE_KEYWORDS_RAW, key=len, reverse=True)

# Ключевые слова для Google
GOOGLE_KEYWORDS_RAW = {
    "гугл", "гугле", "гуглу", "google", "загугли",
    "в гугле", "в google", "поищи", "за гугле", "загугле",
    "найди", "найти", "поиск"
}
GOOGLE_KEYWORDS = sorted(GOOGLE_KEYWORDS_RAW, key=len, reverse=True)

# Слова-триггеры для активации поиска (включая обращение)
TRIGGER_WORDS = {"включи", "найди", "покажи", "открой", "запусти",
                 "джарвис", "джервис"}

# ========== НАСТРОЙКИ НАМЕРЕНИЙ ==========
config = {
    "intents": {
        "greeting": {
            "examples": [
                "привет", "здравствуй", "добрый день", "добрый вечер", "доброе утро",
                "джарвис", "здарова", "салют", "здорово", "приветствовать", "хай",
                "слушать", "эй джарвис", "джарвис привет", "компьютер", "бот",
                "джарвис включись", "джарвис запустись"
            ],
            "keywords": ["привет", "здравствуй", "джарвис"],
            "responses": lambda: print("Здравствуй, хозяин")
        },
        "time": {
            "examples": [
                "время", "сколько время", "сколько времени", "который час",
                "час который", "сказать время", "который сейчас час", "точное время",
                "часы", "сколько на часах", "времянка", "скажи время", "который час сейчас"
            ],
            "keywords": ["время", "часы", "час"],
            "responses": lambda: print(f"Сейчас: {time.localtime().tm_hour}:{time.localtime().tm_min:02d}")
        },
        "date": {
            "examples": [
                "дата", "какой сегодня число", "сегодняшний дата", "число сегодня",
                "какой сегодня день", "сегодня", "день неделя", "какой число",
                "сегодняшнее число", "какое сегодня"
            ],
            "keywords": ["дата", "число", "сегодня"],
            "responses": lambda: print(f"Сегодня: {datetime.date.today()}")
        },
        "block": {
            "examples": [
                "код красный", "режим роскомнадзор", "блокировать", "блокировка",
                "блок", "заблокировать компьютер", "заблокировать экран", "экран заблокировать",
                "красный код", "режим блокировка", "заблокируй", "блокировка компьютера"
            ],
            "keywords": ["блок", "код красный", "блокировка"],
            "responses": lambda: ctypes.windll.user32.LockWorkStation()
        },
        "penis": {
            "examples": [
                "пенис большой", "большой пенис", "у меня пенис большой",
                "пенни большой", "большой член", "у меня большой член",
                "пенис огромный", "огромный пенис", "у меня пенис огромный",
                "пенис большой очень", "очень большой пенис",
                "включи пенис большой", "джарвис включи пенис большой",
                "включи большой пенис", "включи у меня пенис большой",
                "включи пенис большой очень", "включи член большой"
            ],
            "keywords": ["пенис", "пенни", "член"],
            "responses": lambda: webbrowser.open_new_tab("C:/Jarvis_V0/penis.mp3")
        },
        "insult": {
            "examples": [
                "ты тупой", "тупой", "дурак", "глупый", "идиот", "лох",
                "ты дурак", "ты глупый", "тупая программа", "дурацкий бот",
                "плохой джарвис", "ты дебил", "дебил"
            ],
            "keywords": ["тупой", "дурак", "идиот", "лох", "дебил"],
            "responses": lambda: print("Сам дурак!")
        },
        "exit": {
            "examples": [
                "хватит", "пока", "закрыться", "выйти", "стоп", "отключиться",
                "завершить работа", "выключиться", "закройся", "выключись",
                "завершить программу", "выход"
            ],
            "keywords": ["хватит", "пока", "стоп", "выйти"],
            "responses": lambda: exit_program()
        }
    },
    "failure_phrases": [
        "Не понял команду, повторите",
        "Что-то не разобрал, скажи еще раз",
        "А? Повтори",
        "Не расслышал",
        "Говори громче",
        "Не понимаю",
        "Повторите еще раз"
    ]
}

# ========== ПОДГОТОВКА ДАННЫХ ДЛЯ FUZZY ==========
normalized_examples = {}

def prepare_fuzzy_data():
    print("Подготовка примеров для нечёткого сравнения:")
    print("-" * 50)
    for intent_name, intent_data in config["intents"].items():
        examples = intent_data["examples"]
        normalized_list = [normalize_text(ex.lower()) for ex in examples]
        normalized_examples[intent_name] = normalized_list
        print(f"  {intent_name}: {len(normalized_list)} примеров")
    print("-" * 50)
    print("✅ Данные подготовлены")

def get_intent(request):
    """Определение намерения через ключевые слова и нечёткое сравнение."""
    if not request or len(request) < 3:
        return None
    
    normalized_request = normalize_text(request.lower())
    print(f"📝 Нормализованный запрос: '{normalized_request}'")
    
    # Отбираем кандидатов по ключевым словам (проверка в исходном запросе)
    candidate_intents = []
    for intent_name, intent_data in config["intents"].items():
        keywords = intent_data.get("keywords", [])
        if keywords:
            if any(kw in request.lower() for kw in keywords):
                candidate_intents.append(intent_name)
        else:
            candidate_intents.append(intent_name)
    
    if not candidate_intents:
        print("❌ Нет подходящих интентов по ключевым словам")
        return None
    
    best_intent = None
    best_score = 0
    for intent_name in candidate_intents:
        examples = normalized_examples[intent_name]
        match = process.extractOne(normalized_request, examples, scorer=fuzz.ratio)
        if match:
            score = match[1]
            if score > best_score:
                best_score = score
                best_intent = intent_name
    
    print(f"📊 Совпадение: {best_score:.2f}%")
    if best_score >= 80:  # порог повышен до 80
        print(f"✅ Распознано намерение: {best_intent}")
        return best_intent
    else:
        print("❌ Недостаточное совпадение")
        return None

def extract_query(text, keywords_sorted):
    """
    Извлекает запрос после первого найденного ключевого слова.
    keywords_sorted должны быть отсортированы по убыванию длины,
    чтобы сначала искать более длинные совпадения.
    """
    text_lower = text.lower()
    for marker in keywords_sorted:
        idx = text_lower.find(marker)
        if idx != -1:
            # Всё, что после маркера
            query = text_lower[idx + len(marker):].strip()
            return query, marker
    return None, None

def handle_youtube(text):
    print_normalized_info(text, 100.0)
    query, used_marker = extract_query(text, YOUTUBE_KEYWORDS)
    if query and len(query) > 1:
        encoded = urllib.parse.quote(query)
        url = f"https://www.youtube.com/results?search_query={encoded}"
        webbrowser.open_new_tab(url)
        print(f"🔍 Ищу на YouTube: {query}")
    else:
        print("❌ Слишком короткий запрос для YouTube")

def handle_google(text):
    print_normalized_info(text, 100.0)
    query, used_marker = extract_query(text, GOOGLE_KEYWORDS)
    if query and len(query) > 1:
        encoded = urllib.parse.quote(query)
        url = f"https://www.google.com/search?q={encoded}"
        webbrowser.open_new_tab(url)
        print(f"🔍 Ищу в Google: {query}")
    else:
        print("❌ Слишком короткий запрос для Google")

def exit_program():
    print("Прекращение работы...")
    sys.exit(0)

# ========== ИНИЦИАЛИЗАЦИЯ VOSK ==========
print("\n🔊 Загрузка модели распознавания речи...")
model = vosk.Model("vosk-model-small-ru-0.22")
recognizer = vosk.KaldiRecognizer(model, 16000)
q = queue.Queue()

def callback(indata, frames, time, status):
    q.put(bytes(indata))

prepare_fuzzy_data()
print("\n🎯 Джарвис запущен...")
print("Говорите команду...")

micIndex = 1  # ваш индекс микрофона

try:
    with sd.RawInputStream(samplerate=16000, blocksize=8000, device=micIndex,
                          dtype='int16', channels=1, callback=callback):
        print("🎤 Микрофон активен")
        print("-" * 50)
        while True:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get('text', '').lower()
                if text and len(text) > 2:
                    print(f"\n🎙️ Распознано: '{text}'")
                    
                    has_trigger = any(trig in text for trig in TRIGGER_WORDS)
                    
                    if has_trigger:
                        # Проверяем YouTube (используем любые ключи, но extract_query сам найдёт самый длинный)
                        if any(kw in text for kw in YOUTUBE_KEYWORDS_RAW):
                            handle_youtube(text)
                        # Проверяем Google
                        elif any(kw in text for kw in GOOGLE_KEYWORDS_RAW):
                            handle_google(text)
                        else:
                            intent = get_intent(text)
                            if intent:
                                print(f"⚡ Выполняю команду: {intent}")
                                config["intents"][intent]["responses"]()
                            else:
                                print(f"🤔 {random.choice(config['failure_phrases'])}")
                    else:
                        intent = get_intent(text)
                        if intent:
                            print(f"⚡ Выполняю команду: {intent}")
                            config["intents"][intent]["responses"]()
                        else:
                            print(f"🤔 {random.choice(config['failure_phrases'])}")
                    print("-" * 50)
except KeyboardInterrupt:
    print("\n\nПрограмма завершена пользователем")
except Exception as e:
    print(f"\n❌ Ошибка: {e}")