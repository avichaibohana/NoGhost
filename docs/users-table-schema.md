# תכנון סכמת טבלת משתמשים (AB#121)

מסמך זה מתכנן את טבלת המשתמשים של NoGhost לפי סיפור 86
("יצירת טבלת משתמשים במערכת") ולפי השחקנים בדף ה-Wiki
"UML sprint planning". יצירת הטבלה בפועל ב-Supabase היא משימה AB#122.

## מקורות והנחות

- קריטריוני סיפור 86: מזהה ייחודי (Primary Key), שם, טלפון, אימייל,
  סיסמה, תפקיד/הרשאה, תאריך יצירה וסטטוס פעיל; שדות חובה כגון אימייל
  וסיסמה הם `NOT NULL`; ניתן להוסיף משתמש ולשלוף אותו.
- שחקני ה-UML: `Client`, `Manager`, `Cleaner`, `SystemAdmin` — אלה ערכי
  התפקיד בטבלה.
- דף ה-UML אינו מגדיר שדות או טיפוסים, לכן הטיפוסים והאילוצים שלהלן הם
  החלטות תכנון של משימה זו, וניתן לשנותם בבדיקת ה-PR לפני AB#122.
- מוסכמת שמות: שמות טבלאות ועמודות ב-`snake_case`, שם טבלה ברבים
  (`users`), מפתחות זרים בשם `<table>_id` (למשל `bookings.user_id`).

## הסכמה המוצעת: `public.users`

| עמודה | טיפוס | חובה | ברירת מחדל | הערות |
| --- | --- | --- | --- | --- |
| `id` | `uuid` | כן | `gen_random_uuid()` | Primary Key |
| `full_name` | `text` | כן | — | לא ריק (`CHECK` על אורך לאחר `trim`) |
| `email` | `text` | כן | — | ייחודי ללא תלות באותיות גדולות/קטנות; בדיקת פורמט בסיסית |
| `phone` | `text` | לא | `NULL` | לא ייחודי (טלפון יכול להיות משותף) |
| `password_hash` | `text` | כן | — | Hash בלבד (bcrypt/argon2), לעולם לא סיסמה גלויה |
| `role` | `text` | כן | `'client'` | אחד מ: `client`, `manager`, `cleaner`, `system_admin` |
| `is_active` | `boolean` | כן | `true` | סטטוס פעיל; השבתה במקום מחיקה |
| `created_at` | `timestamptz` | כן | `now()` | תאריך יצירה |
| `updated_at` | `timestamptz` | כן | `now()` | מתעדכן בטריגר בכל `UPDATE` |

החלטות מרכזיות:

1. **סיסמה נשמרת כ-hash בלבד.** העמודה נקראת `password_hash` כדי שלא
   יהיה ספק. אם בהמשך עוברים ל-Supabase Auth, עמודה זו תוסר וה-`id`
   יקושר ל-`auth.users`.
2. **אימייל ייחודי** — אינדקס ייחודי על `lower(email)`, כדי ש-
   `User@Example.com` ו-`user@example.com` לא יהיו שני משתמשים.
3. **תפקיד כטקסט עם `CHECK`** במקום ENUM של Postgres: קל יותר להוסיף
   ערכים בהמשך בלי מיגרציית טיפוס.
4. **RLS מופעל בלי פוליסות ציבוריות.** הגישה לטבלה היא מה-backend בלבד;
   מפתח anon לא יכול לקרוא סיסמאות או פרטי משתמשים. פוליסות יתווספו
   כשתוגדר הרשאות לפי תפקיד.
5. **אין מחיקה קשה כברירת מחדל** — משתמש מושבת עם `is_active = false`,
   כדי שהזמנות עבר שלו יישארו תקינות.

## קשרים עתידיים

- `bookings.user_id` → `users.id` (הלקוח שהזמין).
- הקצאת מנקה להזמנה/חדר תפנה גם היא ל-`users.id` של משתמש בתפקיד
  `cleaner`.
- לכן טבלת ההזמנות (משימות יובל) צריכה להיווצר אחרי טבלה זו, או
  להוסיף את ה-Foreign Key במיגרציה נפרדת.

## DDL מוצע (יופעל ב-AB#122)

```sql
create extension if not exists pgcrypto;

create table public.users (
    id uuid primary key default gen_random_uuid(),
    full_name text not null check (length(trim(full_name)) > 0),
    email text not null check (position('@' in email) > 1),
    phone text,
    password_hash text not null,
    role text not null default 'client'
        check (role in ('client', 'manager', 'cleaner', 'system_admin')),
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create unique index users_email_unique_idx
    on public.users (lower(email));

create index users_role_idx on public.users (role);

alter table public.users enable row level security;
```

טריגר לעדכון `updated_at` יתווסף יחד עם יצירת הטבלה ב-AB#122.

## בדיקת קבלה ל-AB#122

1. הטבלה קיימת ב-Supabase עם העמודות והאילוצים שלעיל.
2. הוספת משתמש בדיקה מצליחה, ושליפתו לפי אימייל מחזירה אותו.
3. הוספת משתמש שני עם אותו אימייל (באותיות גדולות/קטנות שונות) נכשלת.
4. הוספה בלי אימייל או בלי `password_hash` נכשלת (`NOT NULL`).
5. משתמש הבדיקה נמחק/מושבת בסוף הבדיקה, ולא נשארות סיסמאות גלויות.

## שאלות פתוחות לצוות

- האם טלפון צריך להיות שדה חובה בהרשמה?
- האם נדרש מזהה סטודנט נוסף על האימייל?
- האם עוברים ל-Supabase Auth כבר בספרינט הבא (משפיע על `password_hash`)?
