# ZYRON UABE WEB

## التشغيل على Render
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app --workers 1 --threads 2 --timeout 300`
- متغيرات البيئة المطلوبة: `SITE_PASSWORD` و `FLASK_SECRET_KEY` (ويمكن استخدام `DATA_DIR=/tmp/zyron_uabe_workspaces`).

## تنظيم الأقسام
- إدارة ملف Unity وPathID
- أدوات TXT وJSON، وتشمل البحث والاستبدال داخل ملفات TXT/JSON أو ZIP يحتوي عليها
- الاستخراج الجماعي والاستبدال الجماعي في قسمين منفصلين
- قسم PNG ويضم استخراج الصور واستبدالها
- الحذف، وأدوات Scripts والخريطة، والحفظ والضغط، وأدوات إضافية

أداة البحث والاستبدال تقبل ملفات TXT وJSON منفردة أو ZIP. في JSON يتم اعتماد الاستبدال فقط إذا بقي الملف JSON صالحاً؛ الملفات التي تصبح غير صالحة تُترك دون تعديل وتظهر في قائمة التجاهل.
