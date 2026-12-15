# Подключение Instagram (Reels публикуются автоматически)

Ролики уходят в Instagram Reels сразу после YouTube через официальный Instagram API (вход через Instagram).
Нужны два секрета в GitHub: `INSTAGRAM_ACCESS_TOKEN` (обязательно) и `GH_SECRETS_TOKEN` (чтобы токен
Instagram продлевался сам — он живёт 60 дней).

## 1. Профессиональный аккаунт Instagram
Instagram → Профиль → ☰ → «Тип аккаунта и инструменты» → «Переключиться на профессиональный аккаунт» →
«Автор» (Creator) или «Бизнес». Это бесплатно; страница Facebook не нужна.

## 2. Приложение Meta (один раз)
1. https://developers.facebook.com/apps → войти (аккаунт Facebook) → **Create app**.
2. Название — например `Tiny Stick Publisher`; сценарий (use case) — **Manage messaging & content on Instagram**
   («Управление сообщениями и контентом в Instagram»); бизнес-портфолио можно не выбирать → Create.
3. В приложении: **Use cases → Instagram API → Customize** → раздел **API setup with Instagram login**.
4. **1. Generate access tokens → Add account** → войдите в свой Instagram и разрешите доступ.
   Если просят принять приглашение тестировщика: Instagram → Настройки → «Приложения и сайты» →
   «Приглашения тестировщика» → принять, и снова «Add account».
5. Напротив аккаунта нажмите **Generate token** → отметьте согласие → скопируйте токен (длинная строка,
   обычно начинается с `IG`). Приложение может оставаться в режиме разработки: публикуем в свой аккаунт.

Права, которые должны быть отмечены: `instagram_business_basic`, `instagram_business_content_publish`
и (для просмотров в сводке) `instagram_business_manage_insights`.

## 3. Секрет в GitHub
https://github.com/azz5666/vixo-media-ai/settings/secrets/actions/new →
Name: `INSTAGRAM_ACCESS_TOKEN`, Secret: токен из шага 2 → **Add secret**.
Токен никому не присылайте (и в чат тоже).

## 4. Автопродление токена (рекомендуется)
1. https://github.com/settings/personal-access-tokens/new
2. Token name: `vixo secrets`; Expiration — самый долгий из предложенных;
   Repository access → **Only select repositories** → `vixo-media-ai`;
   Permissions → Repository permissions → **Secrets: Read and write** → **Generate token** → скопировать.
3. https://github.com/azz5666/vixo-media-ai/settings/secrets/actions/new →
   Name: `GH_SECRETS_TOKEN`, Secret: этот токен → **Add secret**.

Каждое утро сводка продлевает токен Instagram и сама записывает новый в секрет.
Без `GH_SECRETS_TOKEN` токен перестанет работать через 60 дней — тогда повторите шаги 2.5 и 3.

## 5. Проверка
Actions → **Stickman publish** → Run workflow → Branch `claude/stickman-autopilot`,
episode: `first_cup`, куда публиковать: `instagram` → Run. В Telegram придёт отчёт со ссылкой на Reels.
Повторно один и тот же ролик не публикуется (журнал `stickman/published/`).

## Как это устроено
- `vixo/instagram.py`: контейнер REELS с загрузкой файла (`upload_type=resumable`, rupload.facebook.com);
  если так не получилось — запасной путь: видео кладётся в GitHub Release этого публичного репозитория,
  и Instagram забирает его по ссылке (`video_url`).
- Ошибки Instagram (с кодом) приходят в Telegram-отчёт; токен в журналы не попадает.
- Сводка показывает по каждому Reels лайки, комментарии и (с правом insights) просмотры.
