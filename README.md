# NoGhost

## תיאור הפרויקט
מערכת שפותחה במסגרת פרויקט בהנדסת תוכנה (תשפ"ז).

## סביבה והרצה (שלב ג)
* יש ליצור קובץ `.env` מקומי (אינו מועלה ל-Git) עבור נתונים חסויים והגדרות סביבה.
* בנייה והרצה של התשתית מתבצעות באמצעות Docker:
  ```bash
  docker compose up --build

## Supabase (Sprint1, AB#114)
* נוצר פרויקט Supabase בשם `NoGhost` באזור Central EU (Frankfurt), eu-central-1.
* כדי לחבר את השרת למסד הנתונים: העתיקו את `.env.example` לקובץ `.env` מקומי ומלאו `SUPABASE_URL` ו-`SUPABASE_KEY` מהגדרות הפרויקט ב-Supabase (Settings -> API).
* קובץ `.env` אינו מועלה ל-Git. אין לשתף מפתחות אמיתיים בקוד, בצ'אט או ב-README.
