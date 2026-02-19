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

# создаю списки команд
hi = ["привет", "добрый день", "добрый вечер", "доброе утро"]
tm = ["время", "сколько время", "сколько времени", "который час"]
date = ["дата", "какое сегодня число"]
display_block = ["джарвис режим роскомнадзор", "джарвис код красный", "джарвис заблокируй", "джервис режим роскомнадзор", "джервис код красный", "джервис заблокируй"]
penis = ["у меня пенис большой очень", "у меня пенни с большой очень", "у меня пенис большую очень", " у меня пенис с большой очень"]

# Скачай модель отсюда: https://alphacephei.com/vosk/models
# Нужна модель для русского языка: vosk-model-small-ru-0.22 (40 MB)
# Распакуй в папку с проектом

print("Загрузка модели распознавания...")
model = vosk.Model("vosk-model-small-ru-0.22")
recognizer = vosk.KaldiRecognizer(model, 16000)
q = queue.Queue()

def callback(indata, frames, time, status):
    q.put(bytes(indata))

print("Джарвис запущен...")
print("Команды: привет, время, дата, код красный")

# Настройка микрофона (найди свой индекс)
micIndex = 1  # Измени на свой

try:
    with sd.RawInputStream(samplerate=16000, blocksize=8000, device=micIndex,
                          dtype='int16', channels=1, callback=callback):
        print("Слушаю...")
        
        while True:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get('text', '').lower()
                
                if text:
                    print("Вы сказали: " + text)

                    if any(word in text for word in hi):
                        print("Здравствуй, хозяин")

                    if "хватит" in text:
                        print("Прекращение работы...")
                        break

                    if any(word in text for word in date):
                        print("Сегодня: " + str(datetime.date.today()))

                    if any(word in text for word in tm):
                        output = "Сейчас: " + str(time.localtime().tm_hour) + ":" + str(time.localtime().tm_min).zfill(2)
                        print(output)

                    if any(word in text for word in display_block):
                        ctypes.windll.user32.LockWorkStation()
                        
                    if any(word in text for word in penis):
                        webbrowser.open_new_tab("C:/Jarvis_V0/penis.mp3")
                        
except KeyboardInterrupt:
    print("\nПрограмма завершена")