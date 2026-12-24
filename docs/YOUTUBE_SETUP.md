# Подключение YouTube (один раз, ~15 минут, бесплатно)

Ключи вводятся **только** в GitHub → Settings → Secrets. Никому их не присылайте, в том числе в чат.

## 1. Проект Google Cloud
1. Откройте https://console.cloud.google.com/ под тем Google-аккаунтом, к которому привязан YouTube-канал.
2. Сверху «Select a project» → **New project** → имя, например `vixo-shorts` → Create.
3. Меню → **APIs & Services → Library** → найдите **YouTube Data API v3** → **Enable**.

## 2. Экран согласия OAuth
1. **APIs & Services → OAuth consent screen** (или «Google Auth Platform → Branding»).
2. Тип пользователей **External** → заполните имя приложения и свою почту → сохраните.
3. В разделе **Audience** нажмите **Publish app** → статус должен стать **In production**.
   Если оставить «Testing», токен перестанет работать через 7 дней.
   Предупреждение «приложение не проверено» для личного использования нормально: при входе нажмите «Дополнительно → Перейти».

## 3. OAuth-клиент
1. **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. Тип **Web application**. В **Authorized redirect URIs** добавьте:
   `https://developers.google.com/oauthplayground`
3. Create → сохраните себе **Client ID** и **Client secret**.

## 4. Refresh token
1. Откройте https://developers.google.com/oauthplayground
2. Шестерёнка справа вверху → включите **Use your own OAuth credentials** → вставьте Client ID и Client secret.
3. Слева в поле «Input your own scopes» введите
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/yt-analytics.readonly`
   (второй доступ нужен для данных об удержании зрителей; в Google Cloud включите ещё **YouTube Analytics API**) → **Authorize APIs** → выберите аккаунт и **канал** → разрешите.
4. **Exchange authorization code for tokens** → скопируйте **Refresh token** (начинается с `1//`).

## 5. Секреты GitHub
Репозиторий → **Settings → Secrets and variables → Actions → New repository secret**, три штуки:

| Имя | Значение |
|---|---|
| `YOUTUBE_CLIENT_ID` | Client ID из шага 3 |
| `YOUTUBE_CLIENT_SECRET` | Client secret из шага 3 |
| `YOUTUBE_REFRESH_TOKEN` | Refresh token из шага 4 |

Проверка: **Actions → Stickman publish → Run workflow** (эпизод `first_cup`). В бот придёт ссылка на Short.

## 6. Важно: видео сначала будут «Приватные»
Google ставит все загрузки из непроверенных API-проектов в статус *private*. Чтобы ролики выходили публично,
нужно пройти бесплатный аудит: форма **YouTube API Services – Audit and Quota Extension**
(https://support.google.com/youtube/contact/yt_api_form). Пишите честно: «личный канал, загружаю собственные
анимационные ролики, созданные кодом, 2 в день». Обычно отвечают за 1–4 недели.
Пока аудита нет, бот пришлёт ссылку, и ролик можно сделать публичным вручную в YouTube Studio одним кликом.

Лимит: каждая загрузка стоит ~1600 единиц квоты из бесплатных 10 000 в сутки, 2 ролика в день помещаются с запасом.

## 7. Ключ для статистики (ежедневная сводка в Telegram)
Чтобы бот присылал просмотры, лайки, комментарии и подписчиков, нужен API-ключ (только чтение публичных цифр):
1. https://console.cloud.google.com/apis/credentials (тот же проект) → **+ Create credentials → API key**.
2. В появившемся окне **Edit API key** → **API restrictions → Restrict key** → отметьте **YouTube Data API v3** → **Save**.
3. Скопируйте ключ (начинается с `AIza`) и добавьте в GitHub секрет **`YOUTUBE_API_KEY`**.

Сводка приходит каждый день в 04:13 UTC (09:13 по UTC+5, 07:13 по Москве); вручную: Actions → Stickman report → Run workflow.
