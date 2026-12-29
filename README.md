# NoGhost

## תיאור הפרויקט
מערכת שפותחה במסגרת פרויקט בהנדסת תוכנה (תשפ"ז).

## סביבה והרצה (שלב ג)
* יש ליצור קובץ `.env` מקומי (אינו מועלה ל-Git) עבור נתונים חסויים והגדרות סביבה.
* בנייה והרצה של התשתית מתבצעות באמצעות Docker:
  ```bash
  docker compose up --build
  ```

## Supabase (Sprint1, AB#114, AB#119)
* נוצר פרויקט Supabase בשם `NoGhost` באזור Central EU (Frankfurt), eu-central-1.
* כדי לחבר את השרת למסד הנתונים: העתיקו את `.env.example` לקובץ `.env` מקומי ומלאו `SUPABASE_URL` ו-`SUPABASE_KEY` מהגדרות הפרויקט ב-Supabase (Settings -> API).
* קובץ `.env` אינו מועלה ל-Git. אין לשתף מפתחות אמיתיים בקוד, בצ'אט או ב-README.
* החיבור מוגדר ב-`backend/db.py`: הוא טוען את ה-`.env`, מוודא ש-`SUPABASE_URL` הוא כתובת https תקינה ושלא נשארו ערכי הדוגמה מ-`.env.example`, ויוצר לקוח Supabase אחד משותף לכל השרת. אם ההגדרות חסרות, מתקבלת שגיאה ברורה שמציינת מה חסר (בלי לחשוף את המפתח).
* בדיקת הגדרה מהירה: `GET /health` מחזיר `supabase_configured: true` כשהמשתנים מוגדרים כראוי.
* בדיקת שאילתה אמיתית (AB#120): `GET /health/db` מריץ `SELECT` פשוט מול Supabase ומחזיר סטטוס בלי נתוני שורות; אם החיבור לא מוגדר מתקבל 503, ואם השאילתה נכשלת מתקבל 502. אפשר גם להריץ מהטרמינל: `python scripts/check_supabase_query.py` (אופציונלי: שם טבלה כארגומנט, או משתנה `SUPABASE_CHECK_TABLE`; ברירת המחדל היא `visits`).
* טסטים להגדרות החיבור ולבדיקת השאילתה (בלי רשת): מתוך תיקיית `backend` מריצים `python -m unittest discover -s tests`.
* טבלת המשתמשים (AB#121, AB#122): התכנון ב-`docs/users-table-schema.md`, והיצירה כמיגרציה ב-`supabase/migrations/20261229000000_create_users_table.sql`. מפעילים עם `supabase db push` או בהרצת הקובץ ב-SQL Editor בדשבורד של Supabase. אחרי ההפעלה מאמתים עם `python scripts/check_users_table.py` (מוסיף משתמש בדיקה, שולף אותו ומוחק אותו; דורש מפתח service-role של ה-backend ב-`.env`, כי RLS חוסם את מפתח ה-anon).
* טבלת החדרים הפיזיים (AB#125): היצירה כמיגרציה ב-`supabase/migrations/20261229010000_create_rooms_table.sql` (`room_number` ייחודי, `capacity`, `status` לתצוגת הזמינות, RLS בלי פוליסות ציבוריות). מפעילים עם `supabase db push` או בהרצת הקובץ ב-SQL Editor בדשבורד של Supabase. אחרי ההפעלה מאמתים עם `python scripts/check_rooms_table.py` (מוסיף חדר בדיקה, שולף אותו, מוודא שמספר חדר כפול נדחה ומוחק אותו; דורש מפתח service-role של ה-backend ב-`.env`).
* טבלת ההזמנות (AB#123, AB#124): התכנון ב-`docs/bookings-table-schema.md`, והיצירה כמיגרציה ב-`supabase/migrations/20261229020000_create_bookings_table.sql` (FK למשתמשים ולחדרים, אילוץ שמונע הזמנות פעילות חופפות לאותו חדר, `checked_in_at` לצ'ק-אין 10 הדקות, RLS בלי פוליסות ציבוריות). מפעילים אחרי מיגרציות המשתמשים והחדרים, עם `supabase db push` או ב-SQL Editor בדשבורד. אחרי ההפעלה מאמתים עם `python scripts/check_bookings_table.py` (יוצר משתמש, חדר והזמנת בדיקה, מוודא שחפיפה ו-FK לא תקין נדחים, ומוחק הכול; דורש מפתח service-role ב-`.env`).
