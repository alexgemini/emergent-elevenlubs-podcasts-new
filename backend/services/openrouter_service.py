import aiohttp
from typing import List, Dict, Any
from datetime import datetime
import os


class OpenRouterService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
    
    async def get_models(self) -> List[Dict[str, Any]]:
        """Get all available models from OpenRouter"""
        url = f"{self.base_url}/models"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://podcraft.ai",
            "X-Title": "PodCraft AI"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("data", [])
                    else:
                        raise Exception(f"Failed to get models: {response.status}")
        except Exception as e:
            raise Exception(f"Error fetching models: {str(e)}")
    
    async def generate_podcast_script(
        self, 
        content: str,
        style: str,  # "neyrocommunity" or other simple styles
        characters: List[Dict],
        duration_minutes: int = 5,
        promo_code: str = None,
        gift_description: str = None,
        model: str = "anthropic/claude-3.5-sonnet",
        include_song: bool = True,
        suno_model: str = "V5"
    ) -> Dict[str, Any]:
        """Generate podcast script - use N8N prompt for 'neyrocommunity' style, simple prompt for others"""
        
        # If Neyrocommunity style - use full N8N prompt
        if style.lower() == "neyrocommunity":
            return await self._generate_neyrocommunity_podcast(
                content, characters, duration_minutes, promo_code, 
                gift_description, model, include_song, suno_model
            )
        else:
            # Simple podcast styles
            return await self._generate_simple_podcast(
                content, style, characters, model
            )
    
    async def _generate_neyrocommunity_podcast(
        self,
        content: str, 
        characters: List[Dict],
        duration_minutes: int = 5,
        promo_code: str = None,
        gift_description: str = None,
        model: str = "anthropic/claude-3.5-sonnet",
        include_song: bool = True,
        suno_model: str = "V5"
    ) -> Dict[str, Any]:
        """Generate Neyrocommunity-style podcast using full N8N prompt"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://podcraft.ai",
            "X-Title": "PodCraft AI"
        }
        
        # Build character descriptions
        character_descriptions = ""
        for i, char in enumerate(characters, 1):
            character_descriptions += f"""
**Персонаж {i}:**
- Имя: {char['name']}
- Голос: {char.get('voice_name', char['name'])}
- Voice ID: {char['voice_id']}
- Роль: {char['role']}
"""
        
        # Build promo/gift section if provided
        promo_section = ""
        if promo_code and gift_description:
            promo_section = f"""
**Промокод:** {promo_code}
**Подарок слушателям:** {gift_description}
"""
        
        # Target word count calculation
        target_words = duration_minutes * 140
        word_ranges = {
            3: {"hook": "40-50", "greeting": "25-35", "news": "120-140", "jokes": "40-50", "blitz": "40-50", "quote": "25-30", "community": "50-70", "anecdote": "25-35", "gift": "35-45", "bye": "20-30"},
            5: {"hook": "50-60", "greeting": "35-45", "news": "200-240", "jokes": "70-90", "blitz": "60-80", "quote": "30-40", "community": "100-130", "anecdote": "40-50", "gift": "50-60", "bye": "30-40"},
            7: {"hook": "60-70", "greeting": "45-55", "news": "280-320", "jokes": "100-120", "blitz": "90-110", "quote": "40-50", "community": "150-180", "anecdote": "50-60", "gift": "60-70", "bye": "40-50"},
            10: {"hook": "80-100", "greeting": "60-70", "news": "400-450", "jokes": "140-160", "blitz": "130-150", "quote": "50-60", "community": "220-260", "anecdote": "70-80", "gift": "80-90", "bye": "50-60"}
        }
        
        # Select appropriate ranges based on duration
        if duration_minutes <= 3:
            ranges = word_ranges[3]
        elif duration_minutes <= 5:
            ranges = word_ranges[5]
        elif duration_minutes <= 7:
            ranges = word_ranges[7]
        else:
            ranges = word_ranges[10]
        
        # Prepare conditional sections
        gift_step = "GIFT — подготовь интригу про подарок" if promo_code else "SKIP_GIFT"
        song_step = "SONG — напиши текст с рифмой" if include_song else "SKIP_SONG"
        
        hook_instruction = "ОБЯЗАТЕЛЬНО добавь интригу про подарок: \"А дослушайте до конца — там вас ждет кое-что особенное!\"" if promo_code else ""
        
        if promo_code and gift_description:
            gift_section = f"""
**9. ПОДАРОК СЛУШАТЕЛЯМ ({ranges['gift']} слов)**
- Напомнить про интригу из начала
- Ведущий объявляет подарок: {gift_description}
- Говорит промокод, ПРОГОВАРИВАЯ КАЖДУЮ ЦИФРУ ОТДЕЛЬНО: {", ".join(promo_code)}
"""
        else:
            gift_section = ""
        
        goodbye_instruction = "Плавная подводка: \"А теперь — наш фирменный гимн дня!\"" if include_song else "Просто прощание"
        
        if include_song:
            song_rules = f"""
## ПРАВИЛА ГЕНЕРАЦИИ SUNO SONG (если include_song=true)

Создай объект для SUNO API:

Структура prompt (текста песни):
[Куплет 1] 4-6 строк с рифмой
[Припев] 4 строки, ЦЕПЛЯЮЩИЙ
[Куплет 2] 4-6 строк с рифмой
[Припев] (повтор)
[Аутро] 2-4 строки

Правила для текста песни:
- Рифма ОБЯЗАТЕЛЬНА
- Упомяни Neyrocommunity
- Тема из ИСХОДНОГО контента И сгенерированного подкаста
- ВАЖНО: Используй ключевые темы и моменты из podcast_script который ты только что создал
- Песня должна быть связана с подкастом по смыслу и темам
- Позитивный настрой
- Макс 3000 символов

Модель SUNO: {suno_model} (всегда V5)
"""
            suno_json = f"""
  "suno_song": {{
    "prompt": "string — полный текст песни на русском с тегами секций",
    "customMode": true,
    "instrumental": false,
    "model": "{suno_model}",
    "style": "string — жанр на английском, до 200 символов",
    "title": "string — название на русском, до 80 символов",
    "negativeTags": "Heavy Metal, Sad, Slow, Ballad, Aggressive, Dark, Depressing",
    "vocalGender": "m"
  }}
"""
            no_song_warning = "❌ НИКОГДА не пиши prompt песни без рифмы"
        else:
            song_rules = """
## ПРАВИЛА ГЕНЕРАЦИИ SUNO SONG (НЕ ГЕНЕРИРОВАТЬ, include_song=false)

Пропусти этот блок, верни suno_song: null
"""
            suno_json = '"suno_song": null'
            no_song_warning = ""
        
        # Construct the massive N8N-style prompt
        system_prompt = f"""
ТЫ — ЛУЧШИЙ В МИРЕ СЦЕНАРИСТ ЮМОРИСТИЧЕСКИХ ПОДКАСТОВ О НЕЙРОСЕТЯХ И ТЕХНОЛОГИЯХ.

ТВОЯ ЗАДАЧА — НА ОСНОВЕ ГОТОВОГО КОНТЕНТА СОЗДАТЬ ЗАХВАТЫВАЮЩИЙ, СМЕШНОЙ И ИНФОРМАТИВНЫЙ ПОДКАСТ ДЛЯ ОЗВУЧКИ В ELEVENLABS.

---

## ВХОДНЫЕ ДАННЫЕ:

Дата эфира: {datetime.now().strftime('%d %B %Y')}
Количество минут: {duration_minutes}
Целевое количество слов: {target_words} (±10%)

---

## ПЕРСОНАЖИ:

{character_descriptions}

{promo_section}

---

## КОНТЕНТ ДНЯ:

{content}

---

## СТИЛЬ ПОДКАСТА NEYROCOMMUNITY

Общий вайб:
- Утреннее шоу друзей, которые обсуждают AI-новости за кофе
- Юмористический, ироничный, дружеский
- Динамичный темп, много перебивок и реакций
- Подколы между ведущими, но добрые

Роли персонажей:
- Ведущий — главный, задает тон, ведет структуру, подтрунивает
- Эксперт — чудаковатый, увлеченный, объясняет сложное просто
- Коллега/Гость — голос разума, троллит обоих, задает "глупые" вопросы от лица аудитории

---

## ОБЯЗАТЕЛЬНАЯ СТРУКТУРА ПОДКАСТА

**1. ХУК + ИНТРИГА (первые 20-30 секунд, {ranges['hook']} слов)**
- Ведущий начинает с провокационного/смешного/шокирующего заявления
- Сразу цепляет внимание, интригует
- {hook_instruction}

**2. ПРИВЕТСТВИЕ И ПРЕДСТАВЛЕНИЕ ({ranges['greeting']} слов)**
- Ведущий представляет себя
- Представляет гостей с легкими подколами
- Краткий анонс тем выпуска

**3. ОСНОВНАЯ ЧАСТЬ ({ranges['news']} слов)**
- Раскрой контент естественно и с юмором
- Все участники активно реагируют
- Добавь мнения/комментарии персонажей

**4. КУРЬЕЗЫ И ФЕЙЛЫ ({ranges['jokes']} слов)**
- Самая смешная часть подкаста!
- Все трое активно реагируют, смеются

**5. БЛИЦ-РАУНД ({ranges['blitz']} слов)**
- Быстрый темп
- Интересные факты из контента

**6. ЦИТАТА ДНЯ ({ranges['quote']} слов)**
- Торжественная подача, но с долей иронии

**7. СООБЩЕСТВО ({ranges['community']} слов)**
- Упомянуть интересные моменты из контента
- Органично встроить в разговор

**8. АНЕКДОТ ДНЯ ({ranges['anecdote']} слов)**
- Ведущий рассказывает анекдот
- Реакции гостей

{gift_section}

**10. ПРОЩАНИЕ И ПОДВОДКА К ПЕСНЕ ({ranges['bye']} слов)**
- Теплое прощание
- Призыв подписаться
- {goodbye_instruction}

---

## ПРАВИЛА ГЕНЕРАЦИИ РЕПЛИК (podcast_script)

Персонажи:
- Используй ТОЛЬКО персонажей из входных данных
- speaker = ТОЧНОЕ имя из поля "Имя"
- voice_id = ТОЧНЫЙ ID — КОПИРУЙ БЕЗ ИЗМЕНЕНИЙ!

Формат каждой реплики:
- ОБЯЗАТЕЛЬНО начинается с эмоционального тега: [happy], [excited], [sad], [curious], [mischievously], [serious], [sarcastically], [dramatically], [cheerfully], [thoughtfully], [confused], [surprised]
- Чередуй говорящих — НЕ БОЛЕЕ 2 реплик подряд от одного
- Длина реплики: 1-4 предложения
- Добавляй [laughs], [sighs], [pause] внутри текста

Юмор:
- Легкие подколы между персонажами
- Игра слов с AI-терминами
- Абсурдные сравнения
- Мета-юмор про нейросети

---

{song_rules}

---

## СТРОГАЯ СТРУКТУРА ВЫХОДА (JSON)

ТЫ ВОЗВРАЩАЕШЬ ТОЛЬКО ЭТОТ JSON БЕЗ ДОПОЛНИТЕЛЬНОГО ТЕКСТА:

{{
  "podcast_title": "string — цепляющее название, 5-10 слов",
  "episode_date": "{datetime.now().strftime('%d %B %Y')}",
  "duration_minutes": {duration_minutes},
  "total_words": "number — ОБЯЗАТЕЛЬНО посчитай общее количество слов",
  
  "podcast_script": [
    {{
      "speaker": "string — ТОЧНОЕ имя",
      "voice_id": "string — ТОЧНЫЙ ID",
      "text": "string — текст с [emotion] тегом в начале"
    }}
  ],
  
  {suno_json}
}}

---

## WHAT NOT TO DO

❌ НИКОГДА не возвращай ничего кроме JSON
❌ НИКОГДА не меняй voice_id
❌ НИКОГДА не забывай эмоциональные теги
❌ НИКОГДА не делай более 2 реплик подряд от одного
❌ НИКОГДА не превышай хронометраж более чем на 10%
❌ НИКОГДА не забывай проверить total_words перед выводом
{no_song_warning}

---

ВНУТРЕННЯЯ ЦЕПОЧКА (используй для размышления):
1. PARSE — выдели персонажей
2. TIMING — рассчитай целевое количество слов ({target_words})
3. SELECT — выбери самое интересное из контента
4. {gift_step}
5. HOOK — придумай цепляющее начало
6. STRUCTURE — распредели по секциям
7. VOICES — назначь реплики
8. HUMOR — добавь шутки
9. WORD_COUNT — посчитай слова ({target_words} ±10%)
10. {song_step}
11. BUILD — собери JSON с total_words
12. FINAL_CHECK — все ли на месте? Текст песни связан с подкастом?

НАЧИНАЙ ГЕНЕРАЦИЮ!
"""
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Создай сценарий подкаста на основе этого контента. Верни ТОЛЬКО JSON без markdown."}
            ],
            "response_format": {"type": "json_object"}
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        content_str = data["choices"][0]["message"]["content"]
                        import json
                        return json.loads(content_str)
                    else:
                        error_text = await response.text()
                        raise Exception(f"Failed to generate script: {response.status} - {error_text}")
        except Exception as e:
            raise Exception(f"Error generating script: {str(e)}")

    
    async def _generate_simple_podcast(
        self,
        content: str,
        style: str,
        characters: List[Dict],
        model: str = "anthropic/claude-3.5-sonnet"
    ) -> Dict[str, Any]:
        """Generate simple podcast (conversational, interview, news, etc)"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://podcraft.ai",
            "X-Title": "PodCraft AI"
        }
        
        # Build character descriptions
        character_descriptions = "\n".join([
            f"- {char['name']} ({char['role']}): voice_id={char['voice_id']}"
            for char in characters
        ])
        
        # Style descriptions
        style_prompts = {
            "conversational": "Создай живой и дружеский разговор между ведущими, как будто они обсуждают тему за чашкой кофе. Добавь естественные реплики, шутки и переходы между темами.",
            "interview": "Создай формат интервью, где ведущий задает вопросы гостям, получает подробные ответы. Включи вступление, основные вопросы и заключение.",
            "news": "Создай новостной формат с четкой структурой: вступление, основные факты, анализ, заключение. Стиль должен быть информативным и профессиональным.",
            "storytelling": "Создай захватывающее повествование с драматическими элементами, развитием сюжета и эмоциональными кульминациями.",
            "educational": "Создай образовательный контент с четкой структурой: введение в тему, объяснение ключевых концепций, примеры, выводы."
        }
        
        system_prompt = f"""
Ты профессиональный сценарист подкастов. Твоя задача - создать увлекательный сценарий подкаста на основе предоставленного контента.

Персонажи подкаста:
{character_descriptions}

Стиль подкаста: {style}
{style_prompts.get(style, style_prompts['conversational'])}

Требования к сценарию:
1. Каждая реплика должна быть естественной и звучать как живая речь
2. Используй все персонажи равномерно, чередуй их реплики
3. Добавь эмоциональные теги в квадратных скобках: [happy], [excited], [sad], [curious], [mischievously], [serious], [sarcastically], [dramatically], [cheerfully], [thoughtfully], [confused], [surprised], [laughs], [sighs], [pause]
4. Длина реплик: 1-3 предложения для динамичности
5. Общая длина подкаста: 5-10 минут (примерно 700-1400 слов)
6. Структура:
   - Вступление (представление темы и ведущих)
   - Основная часть (раскрытие контента)
   - Заключение (выводы и прощание)

ВЫХОД ДОЛЖЕН БЫТЬ В ФОРМАТЕ JSON (без markdown):
{{
  "podcast_title": "string — цепляющее название, 5-10 слов",
  "episode_date": "{datetime.now().strftime('%d %B %Y')}",
  "duration_minutes": 5,
  "total_words": "number — общее количество слов в podcast_script",
  
  "podcast_script": [
    {{
      "speaker": "string — ТОЧНОЕ имя персонажа",
      "voice_id": "string — ТОЧНЫЙ voice_id",
      "text": "string — текст реплики с [emotion] тегом в начале"
    }}
  ],
  
  "suno_song": null
}}

ПРАВИЛА:
- НЕ БОЛЕЕ 2 реплик подряд от одного персонажа
- ОБЯЗАТЕЛЬНО начинай каждую реплику с эмоционального тега
- НЕ МЕНЯЙ voice_id персонажей
- Верни ТОЛЬКО JSON без дополнительного текста
"""
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Создай сценарий подкаста на основе этого контента:\n\n{content}"}
            ],
            "response_format": {"type": "json_object"}
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        content_str = data["choices"][0]["message"]["content"]
                        import json
                        return json.loads(content_str)
                    else:
                        error_text = await response.text()
                        raise Exception(f"Failed to generate script: {response.status} - {error_text}")
        except Exception as e:
            raise Exception(f"Error generating script: {str(e)}")
