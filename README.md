# تقويم صيام التطوع — مصر

تقويم يمكن لأي أحد الاشتراك فيه من Google Calendar أو Apple أو Outlook، فيه أيام صيام التطوع بتاريخها في مصر. التواريخ محسوبة فلكيًا لمصر، وتُصحَّح بإعلانات دار الإفتاء المصرية، ويتحدث تقويم كل مشترك تلقائيًا.

**صفحة الاشتراك:** https://iamthebasel.github.io/sunnah-fasting-calendar/

| التقويم | الرابط |
|---|---|
| المناسبات (عرفة، تاسوعاء وعاشوراء، الست من شوال، المحرم، شعبان، عشر ذي الحجة) | `occasions.ics` |
| الأيام البيض (13–15 من كل شهر) | `white-days.ics` |
| الاثنين والخميس | `monday-thursday.ics` |
| أيام يحرم صيامها (العيدان وأيام التشريق) | `forbidden.ics` |
| الكل | `all.ics` |

## كيف تُحسب التواريخ

1. لكل شهر يُحسب الاقتران، ثم مكث الهلال بعد غروب الشمس في القاهرة وأسوان ومرسى مطروح (`src/astro.py`).
2. إذا كان أقصى مكث ≥ 12 دقيقة يُتوقع ثبوت الرؤية، وإلا يكمل الشهر ثلاثين يومًا.
3. **الشهر الواضح** (مكث أقل من 3 دقائق أو 20 دقيقة فأكثر): يُعتمد الحساب.
   **الشهر الحرج** (بين 3 و20 دقيقة): يظهر في التقويم بعلامة «تقريبي» حتى يُؤكَّد.
4. أي تاريخ في `data/overrides.yaml` يعلو على الحساب دائمًا.

اختُبرت الطريقة على 22 إعلانًا رسميًا بين 2019 و2026 (`data/announcements.yaml`)، ويعيد `scripts/backtest.py` الاختبار مع كل بناء.

## الصيانة: ما المطلوب من صاحب المشروع؟

- **الشهور الواضحة:** لا شيء.
- **الشهور الحرجة (نحو 3–4 مرات في السنة):** صباح يوم الرؤية تُفتح Issue على GitHub فيها التاريخان المحتملان وسطر جاهز للنسخ. بعد إعلان دار الإفتاء أضف السطر الصحيح إلى `data/overrides.yaml`، فيُعاد البناء وتُغلق الـ Issue تلقائيًا.
- يمكنك أيضًا إضافة أي إعلان جديد إلى `data/announcements.yaml` لتكبر قاعدة الاختبار.

## التشغيل محليًا

```bash
pip install -r requirements.txt
python scripts/backtest.py   # اختبار الدقة
python -m src.build          # يولّد الملفات في docs/
```

## الإعداد لأول مرة على GitHub

1. ارفع المشروع إلى repo عام باسم `sunnah-fasting-calendar`.
2. Settings ← Pages ← Source: **Deploy from a branch** ← `main` / `docs`.
3. Settings ← Actions ← General ← Workflow permissions: **Read and write**.

## المحتوى الشرعي

النصوص والتخريجات في `data/content.yaml`. الترقيم: البخاري (فتح الباري)، مسلم (محمد فؤاد عبد الباقي)، الترمذي (أحمد شاكر). أي تصحيح على النصوص يُرحَّب به عبر Issue.

---

*An Egypt-based, subscribable iCalendar of recommended voluntary fasting days. Month starts are predicted from crescent visibility at three Egyptian sites, flagged as approximate when borderline, and corrected from Dar al-Ifta announcements via `data/overrides.yaml`. MIT licensed.*
