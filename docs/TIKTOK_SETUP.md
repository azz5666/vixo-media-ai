# Подключение TikTok

Как это работает: после каждого нового ролика бот отправляет его в ваш TikTok **черновиком во «Входящие»**,
а в Telegram присылает готовую подпись. Вы открываете TikTok, вставляете подпись и жмёте «Опубликовать» —
около 20 секунд. Полностью автоматическая публикация станет возможна после проверки (аудита) приложения TikTok —
это шаг 8.

Всё делается один раз, займёт ~20 минут. Ключи и коды **никогда** не отправляйте в чат и на скриншотах —
только в секреты GitHub.

## 1. Включить сайт проекта (GitHub Pages)

TikTok требует у приложения сайт, правила и политику конфиденциальности. Они уже лежат в папке `docs/`.

1. Откройте https://github.com/azz5666/vixo-media-ai/settings/pages
2. Source: **Deploy from a branch**. Branch: **claude/stickman-autopilot**, папка **/docs** → Save.
3. Через 1–2 минуты проверьте, что открываются:
   - https://azz5666.github.io/vixo-media-ai/
   - https://azz5666.github.io/vixo-media-ai/terms.html
   - https://azz5666.github.io/vixo-media-ai/PRIVACY.html
   - https://azz5666.github.io/vixo-media-ai/tiktok/

## 2. Создать приложение TikTok

1. Войдите на https://developers.tiktok.com/ (тем же аккаунтом TikTok, куда будут идти ролики, или любым —
   главное, чтобы аккаунт для роликов был добавлен в тестовые пользователи, см. п. 6).
2. **Manage apps → Connect an app** (или Create app). Тип — для себя / Individual, если спросят.
3. Заполните:
   - App name: `vixo-shorts`, категория — Entertainment, описание — «Publishes my own stickman animations to my TikTok account».
   - Иконка — любая картинка 1024×1024.
   - Terms of Service URL: `https://azz5666.github.io/vixo-media-ai/terms.html`
   - Privacy Policy URL: `https://azz5666.github.io/vixo-media-ai/PRIVACY.html`
   - Platforms: **Web**, Website URL: `https://azz5666.github.io/vixo-media-ai/`
4. **Add products**: **Login Kit** и **Content Posting API**.
   - Direct Post пока не включайте — для черновиков достаточно загрузки (Upload).
5. В Login Kit → **Redirect URI** (Web): `https://azz5666.github.io/vixo-media-ai/tiktok/` — ровно так, со слешем в конце.
6. **Scopes**: `user.info.basic`, `video.upload`. Если TikTok предлагает «Sandbox» — создайте sandbox и в
   **Target users** добавьте ваш аккаунт TikTok. Sandbox работает сразу, без проверки.
7. Сохраните. На странице приложения (App details / Credentials) будут **Client key** и **Client secret**.

## 3. Секреты TikTok в GitHub

https://github.com/azz5666/vixo-media-ai/settings/secrets/actions/new — добавьте по одному:

| Name | Secret |
| --- | --- |
| `TIKTOK_CLIENT_KEY` | Client key |
| `TIKTOK_CLIENT_SECRET` | Client secret |

## 4. Ключ, которым бот сохраняет секреты (GH_SECRETS_TOKEN)

TikTok время от времени меняет ключ доступа, и бот должен сам записывать новый в секреты. Для этого нужен токен GitHub
(если вы уже делали его для Instagram — пропустите шаг).

1. https://github.com/settings/personal-access-tokens/new
2. Token name: `vixo secrets`, Expiration: 1 year (поставьте напоминание продлить).
3. Repository access: **Only select repositories** → `vixo-media-ai`.
4. Permissions → Repository permissions → **Secrets: Read and write**. Остальное не трогайте.
5. Generate token → скопируйте → новый секрет `GH_SECRETS_TOKEN`.

## 5. Войти в TikTok и получить код

1. Откройте https://azz5666.github.io/vixo-media-ai/tiktok/
2. Вставьте **Client key** (не secret!) → «Войти в TikTok» → войдите в аккаунт для роликов → «Разрешить».
3. TikTok вернёт на ту же страницу с кодом → «Скопировать код».

## 6. Сразу сохранить код и подключить

Код живёт несколько минут.

1. Новый секрет: Name `TIKTOK_AUTH_CODE`, Secret — скопированный код.
2. https://github.com/azz5666/vixo-media-ai/actions/workflows/tiktok-connect.yml → **Run workflow** →
   ветка `claude/stickman-autopilot` → Run.
3. Через минуту в Telegram: «✅ TikTok подключён». Код сам удалится из секретов.
   Если пришло «код устарел» — повторите шаги 5–6 быстрее.

## 7. Проверка

https://github.com/azz5666/vixo-media-ai/actions/workflows/stickman-publish.yml → Run workflow →
выберите уже вышедший ролик, `only` = **tiktok** → Run. В TikTok придёт уведомление о черновике,
в Telegram — подпись для вставки.

## 8. Позже: полностью автоматическая публикация

1. В приложении TikTok включите **Direct Post** и scope `video.publish`, отправьте приложение на проверку (Submit for review).
   Пока проверки нет, TikTok разрешает прямую публикацию только с видимостью «Только я».
2. После одобрения повторите шаги 5–6, отметив галочку «video.publish».
3. https://github.com/azz5666/vixo-media-ai/settings/variables/actions/new — переменные:
   `TIKTOK_MODE` = `direct`, `TIKTOK_PRIVACY` = `PUBLIC_TO_EVERYONE`.

## Если что-то пошло не так

Бот пишет в Telegram, что именно не так, без ключей в тексте. Частые случаи:
- «слишком много неопубликованных черновиков» — опубликуйте или удалите старые черновики во «Входящих» TikTok;
- «refresh token недействителен» — повторите шаги 5–6;
- `redirect_uri` mismatch при входе — Redirect URI в Login Kit должен совпадать до символа (шаг 2.5).
