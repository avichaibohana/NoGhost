# תכנון סכמת טבלת ההזמנות (AB#123)

מסמך זה מתכנן את טבלת ההזמנות של NoGhost לפי סיפור 89
("יצירת טבלת הזמנות פעילות") ולפי המוסכמות שנקבעו ב-AB#121
(`docs/users-table-schema.md`). יצירת הטבלה בפועל ב-Supabase,
כולל הקשרים, היא משימה AB#124; טבלת החדרים הפיזיים היא AB#125.

## מקורות והנחות

- קריטריון סיפור 89: טבלת הזמנות פעילות קיימת ומחוברת לטבלת
  משתמשים ולטבלת חדרים באמצעות מפתחות זרים תקפים.
- דף ה-Wiki "UML sprint planning" אינו מגדיר שדות או טיפוסים,
  לכן הטיפוסים והאילוצים שלהלן הם החלטות תכנון של משימה זו,
  וניתן לשנותם בבדיקת ה-PR לפני AB#124.
- מסמך הייזום: הזמנת חדר עם צ'ק-אין תוך 10 דקות, שחרור אוטומטי
  של הזמנה שלא הגיעו אליה (מניעת "ghost booking"), ובדיקת רקע
  שמבטלת הזמנות שפגו. לכן נדרשים `status` ו-`checked_in_at`.
- שם הטבלה: `bookings` (כפי שכבר נכתב ב-AB#121: `bookings.user_id`).
  "פעילות" היא ערך של `status`, לא שם הטבלה — כך נשמר גם היסטוריית
  הזמנות שהסתיימו/בוטלו באותה טבלה.
- מוסכמת שמות כמו ב-AB#121: `snake_case`, שם טבלה ברבים,
  מפתחות זרים בשם `<table>_id`.

## הסכמה המוצעת: `public.bookings`

| עמודה | טיפוס | חובה | ברירת מחדל | הערות |
| --- | --- | --- | --- | --- |
| `id` | `uuid` | כן | `gen_random_uuid()` | Primary Key |
| `user_id` | `uuid` | כן | — | FK → `users.id` (המזמין) |
| `room_id` | `uuid` | כן | — | FK → `rooms.id` (החדר, AB#125) |
| `starts_at` | `timestamptz` | כן | — | תחילת ההזמנה |
| `ends_at` | `timestamptz` | כן | — | `CHECK (ends_at > starts_at)` |
| `status` | `text` | כן | `'active'` | אחד מ: `active`, `checked_in`, `completed`, `cancelled`, `expired_no_show` |
| `checked_in_at` | `timestamptz` | לא | `NULL` | מתי בוצע צ'ק-אין; `NULL` = טרם הגיע |
| `created_at` | `timestamptz` | כן | `now()` | תאריך יצירה |
| `updated_at` | `timestamptz` | כן | `now()` | מתעדכן בטריגר בכל `UPDATE` |

החלטות מרכזיות:

1. **מניעת חפיפה ברמת מסד הנתונים.** אי אפשר שתי הזמנות פעילות
   לאותו חדר באותו זמן, גם אם שני בקשות מגיעות במקביל מה-backend.
   מושג עם אילוץ `EXCLUDE` (דורש `btree_gist`), רק על סטטוסים
   פעילים, כדי שהזמנה שבוטלה לא תחסום הזמנה חדשה.
2. **סטטוס כטקסט עם `CHECK`** במקום ENUM, כמו `role` ב-AB#121.
   מחזור החיים: `active` ← `checked_in` ← `completed`, או
   `active` ← `cancelled` (ביטול ידני) / `expired_no_show`
   (לא הגיע תוך 10 דקות, שחרור אוטומטי).
3. **צ'ק-אין כחותמת זמן נפרדת** (`checked_in_at`) ולא רק סטטוס,
   כדי שבדיקת הרקע תוכל לחשב 10 דקות מ-`starts_at` ולדעת
   מתי בפועל הגיעו.
4. **אין מחיקה קשה** — הזמנה מבוטלת/פגה נשארת עם סטטוס מתאים,
   לצורך היסטוריה ו-Audit. לכן ה-FK-ים בלי `ON DELETE CASCADE`.
5. **RLS מופעל בלי פוליסות ציבוריות**, כמו `users`: גישה
   מה-backend בלבד (service role). פוליסות יתווספו כשתוגדר
   הרשאות לפי תפקיד.

## קשרים

- `bookings.user_id` → `users.id` (AB#122, קיים).
- `bookings.room_id` → `rooms.id` (AB#125, נוצר לפני/יחד עם AB#124).
- הקצאת מנקה, אם תידרש, תפנה ל-`users.id` בתפקיד `cleaner`
  בעמודה נפרדת בעתיד.

## DDL מוצע (יופעל ב-AB#124)

```sql
create extension if not exists pgcrypto;
create extension if not exists btree_gist;

create table public.bookings (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users (id),
    room_id uuid not null references public.rooms (id),
    starts_at timestamptz not null,
    ends_at timestamptz not null check (ends_at > starts_at),
    status text not null default 'active'
        check (status in ('active', 'checked_in', 'completed',
                          'cancelled', 'expired_no_show')),
    checked_in_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint bookings_no_overlap exclude using gist (
        room_id with =,
        tstzrange(starts_at, ends_at) with &&
    ) where (status in ('active', 'checked_in'))
);

create index bookings_user_id_idx on public.bookings (user_id);
create index bookings_room_id_idx on public.bookings (room_id);
create index bookings_starts_at_idx on public.bookings (starts_at);

alter table public.bookings enable row level security;
```

טריגר לעדכון `updated_at` (הפונקציה `set_updated_at` מ-AB#122)
יתווסף יחד עם יצירת הטבלה ב-AB#124.

## בדיקת קבלה ל-AB#124

1. הטבלה קיימת ב-Supabase עם העמודות, ה-FK-ים והאילוצים שלעיל.
2. הוספת הזמנה למשתמש וחדר קיימים מצליחה, ושליפתה מחזירה אותה.
3. הוספת הזמנה חופפת לאותו חדר בסטטוס פעיל נכשלת (אילוץ חפיפה).
4. הוספת הזמנה עם `user_id`/`room_id` לא קיימים נכשלת (FK).
5. הוספה עם `ends_at <= starts_at` נכשלת (`CHECK`).
6. הזמנת הבדיקה נמחקת בסוף הבדיקה.

## שאלות פתוחות לצוות

- האם להגביל משך הזמנה מקסימלי ב-`CHECK` (למשל עד 4 שעות)?
- האם משתמש אחד יכול להחזיק כמה הזמנות פעילות במקביל, או
  להגביל לאחת (אילוץ חפיפה גם על `user_id`)?
- האם נדרשת עמודת `cleaner_id` כבר בספרינט הזה?
