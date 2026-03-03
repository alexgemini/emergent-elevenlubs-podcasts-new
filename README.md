# 🎙️ PodCraft AI - Генератор подкастов с AI

**PodCraft AI** - это мощное веб-приложение для автоматической генерации подкастов с использованием искусственного интеллекта.

## ✨ Возможности

- 📝 **Загрузка контента**: Поддержка txt и docx файлов или прямой ввод текста
- 🎨 **Стили подкастов**: Разговорный, интервью, новостной, повествование, образовательный
- 👥 **Персонажи**: 1-2 ведущих + до 3 гостей
- 🎤 **Голоса**: Интеграция с ElevenLabs для качественного TTS
- 🎵 **Фоновая музыка**: Автоматическая генерация музыки через Kie.ai (SUNO)
- 🖼️ **Обложка**: Генерация обложки через Kie.ai (Nano Banana 2)
- 🤖 **AI сценарист**: OpenRouter для генерации профессиональных сценариев

## 🏗️ Архитектура

### Backend (FastAPI)
- **Framework**: FastAPI + Uvicorn
- **Database**: MongoDB
- **Audio Processing**: pydub + ffmpeg
- **API Integrations**:
  - OpenRouter (LLM для генерации сценариев)
  - ElevenLabs (Text-to-Speech)
  - Kie.ai (Image generation + Music via SUNO)

### Frontend (React)
- **Framework**: React + React Router
- **HTTP Client**: Axios
- **Icons**: Lucide React
- **Styling**: Custom CSS with gradient themes

## 📦 Установка

### Зависимости

Backend:
```bash
cd /app/backend
pip install -r requirements.txt
```

Frontend:
```bash
cd /app/frontend
yarn install
```

System dependencies:
```bash
sudo apt-get update
sudo apt-get install -y ffmpeg
```

### Environment Variables

Backend `.env`:
```
MONGO_URL=mongodb://localhost:27017/podcraft
```

Frontend `.env`:
```
REACT_APP_BACKEND_URL=http://localhost:8001
```

## 🚀 Запуск

### Через Supervisor (рекомендуется):
```bash
sudo supervisorctl restart all
sudo supervisorctl status
```

### Вручную:

Backend:
```bash
cd /app/backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

Frontend:
```bash
cd /app/frontend
yarn start
```

MongoDB:
```bash
mongod --bind_ip_all
```

## 🔑 API Ключи

### 1. OpenRouter API Key
- **Назначение**: Генерация сценария подкаста
- **Получить**: https://openrouter.ai/keys
- **Формат**: `sk-or-v1-...`

### 2. ElevenLabs API Key
- **Назначение**: Синтез речи (Text-to-Speech)
- **Получить**: https://elevenlabs.io/app/settings/api-keys
- **Формат**: `e48bcd3a...`

### 3. Kie.ai API Key
- **Назначение**: Генерация обложки (Nano Banana 2) и музыки (SUNO)
- **Получить**: https://kie.ai
- **Формат**: `f1e2171d...`

## 📖 Использование

### 1. Настройка API ключей
1. Перейдите в раздел "Настройки"
2. Введите ваши API ключи
3. Нажмите "Сохранить"
4. (Опционально) Загрузите доступные голоса ElevenLabs

### 2. Создание подкаста
1. **Загрузите контент**:
   - Загрузите файл (txt/docx)
   - Или вставьте текст напрямую

2. **Выберите стиль**:
   - Разговорный - живой дружеский разговор
   - Интервью - формат вопрос-ответ
   - Новости - информационный стиль
   - Повествование - захватывающая история
   - Образовательный - обучающий контент

3. **Настройте персонажей**:
   - Добавьте 1-5 персонажей (1-2 ведущих, до 3 гостей)
   - Для каждого выберите имя и голос

4. **Дополнительные опции**:
   - ✅ Добавить фоновую музыку
   - ✅ Создать обложку
   - Описание обложки (опционально)

5. **Создайте подкаст**:
   - Нажмите "Создать подкаст"
   - Дождитесь завершения генерации (5-10 минут)
   - Скачайте MP3 и обложку

## 🎯 Workflow генерации

1. **Генерация сценария** (OpenRouter):
   - AI создает детальный сценарий с репликами
   - Распределяет роли между персонажами
   - Добавляет эмоциональные теги

2. **Синтез речи** (ElevenLabs):
   - Генерирует аудио для каждой реплики
   - Разбивает на части для обхода лимитов API
   - Объединяет все части в единый файл

3. **Генерация музыки** (Kie.ai - SUNO):
   - Создает фоновую музыку
   - Накладывает на речь с уменьшенной громкостью
   - Зацикливает под длину подкаста

4. **Генерация обложки** (Kie.ai - Nano Banana 2):
   - Создает профессиональную обложку 16:9
   - Использует тему подкаста для промпта

5. **Финализация**:
   - Объединяет все элементы
   - Сохраняет результат
   - Предоставляет ссылки для скачивания

## 📁 Структура проекта

```
/app/
├── backend/
│   ├── server.py                 # FastAPI приложение
│   ├── routes/
│   │   ├── settings.py           # API ключи
│   │   ├── models.py             # Список моделей OpenRouter
│   │   ├── voices.py             # Голоса ElevenLabs
│   │   └── podcast.py            # Генерация подкаста
│   ├── services/
│   │   ├── openrouter_service.py # OpenRouter интеграция
│   │   ├── elevenlabs_service.py # ElevenLabs интеграция
│   │   ├── kie_service.py        # Kie.ai интеграция
│   │   └── audio_service.py      # Обработка аудио
│   ├── models/
│   │   └── schemas.py            # Pydantic модели
│   ├── static/                   # Статические файлы
│   │   ├── podcasts/             # Готовые подкасты
│   │   ├── covers/               # Обложки
│   │   └── temp/                 # Временные файлы
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── HomePage.js       # Главная страница
│   │   │   └── SettingsPage.js   # Настройки
│   │   ├── utils/
│   │   │   └── api.js            # API клиент
│   │   ├── App.js
│   │   └── App.css
│   ├── public/
│   ├── package.json
│   └── .env
└── README.md
```

## 🔧 API Endpoints

### Settings
- `POST /api/settings/api-keys` - Сохранить API ключи
- `GET /api/settings/api-keys` - Получить статус ключей

### Models
- `GET /api/models` - Получить список моделей OpenRouter

### Voices
- `GET /api/voices` - Получить голоса ElevenLabs

### Podcast
- `POST /api/podcast/generate` - Создать подкаст
- `GET /api/podcast/{id}/audio` - Скачать аудио
- `GET /api/podcast/{id}/status` - Получить статус
- `POST /api/podcast/upload-file` - Загрузить файл

## 🐛 Устранение неполадок

### Backend не запускается
```bash
# Проверить логи
tail -f /var/log/supervisor/backend.err.log

# Проверить порт
lsof -i :8001

# Перезапустить
sudo supervisorctl restart backend
```

### Frontend не запускается
```bash
# Проверить логи
tail -f /var/log/supervisor/frontend.err.log

# Переустановить зависимости
cd /app/frontend
rm -rf node_modules package-lock.json
yarn install

# Перезапустить
sudo supervisorctl restart frontend
```

### Ошибка ffmpeg
```bash
# Установить ffmpeg
sudo apt-get update
sudo apt-get install -y ffmpeg

# Проверить установку
which ffmpeg
ffmpeg -version
```

### MongoDB не работает
```bash
# Проверить статус
sudo supervisorctl status mongodb

# Перезапустить
sudo supervisorctl restart mongodb

# Проверить логи
tail -f /var/log/supervisor/mongodb.err.log
```

## 📊 Лимиты и ограничения

- **ElevenLabs**: 50 реплик за один запрос (автоматически разбивается)
- **OpenRouter**: Зависит от выбранной модели и тарифа
- **Kie.ai**: Время генерации музыки: 30-120 секунд
- **Kie.ai**: Время генерации обложки: 10-30 секунд

## 🎨 Кастомизация

### Добавление новых стилей подкаста
Отредактируйте `backend/services/openrouter_service.py`:
```python
style_prompts = {
    "your_style": "Ваше описание стиля...",
    ...
}
```

### Изменение параметров аудио
Отредактируйте `backend/services/audio_service.py`:
```python
music_volume = -20.0  # Громкость музыки (в dB)
```

## 🚀 Будущие улучшения

- [ ] Генерация видео для YouTube (loop обложки + MP3)
- [ ] Генерация постов для Telegram
- [ ] Поддержка большего количества языков
- [ ] История созданных подкастов
- [ ] Предпросмотр аудио перед скачиванием
- [ ] Расширенные настройки голосов (speed, pitch)
- [ ] Экспорт в различные форматы (WAV, OGG)

## 📝 Лицензия

MIT License

## 👨‍💻 Разработка

Создано с использованием:
- FastAPI
- React
- MongoDB
- OpenRouter
- ElevenLabs
- Kie.ai (Gemini Nano Banana 2 + SUNO)
- FFmpeg

---

**PodCraft AI** - создавайте профессиональные подкасты за минуты! 🎧
