import os, re, json, zipfile, shutil, secrets, logging, gc, copy, urllib.request, ast
from pathlib import Path
from io import BytesIO
from PIL import Image
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify, send_file, abort
from werkzeug.utils import secure_filename
import ArisuFxPy

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", "/tmp/zyron_uabe_workspaces"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD = int(os.environ.get("MAX_UPLOAD_MB", "100")) * 1024 * 1024
MAX_BATCH_IDS = 5000
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=True, PERMANENT_SESSION_LIFETIME=__import__("datetime").timedelta(hours=12))
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("zyron-web")

LOGIN_HTML = '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZYRON UABE</title><style>*{box-sizing:border-box}body{margin:0;background:#090d19;color:#edf1ff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}header{height:72px;border-bottom:1px solid #202a43;background:#0d1324;display:flex;align-items:center;justify-content:space-between;padding:0 max(18px,calc((100% - 1100px)/2))}.brand{display:flex;align-items:center;gap:12px}.brand-mark,.logo{display:grid;place-items:center;background:linear-gradient(135deg,#8657ff,#3c9cff);font-weight:900;border-radius:14px;width:42px;height:42px;font-size:22px}.brand small{display:block;color:#8390b0;font-size:9px;letter-spacing:2px}.wrap{max-width:1100px;margin:30px auto;padding:0 16px}.hero{display:flex;align-items:center;justify-content:space-between;gap:15px;margin:30px 0}.eyebrow{color:#a58aff;font-size:11px;letter-spacing:2px;font-weight:800}.hero h1{font-size:clamp(26px,5vw,40px);margin:4px 0}.muted{color:#8e9ab7;font-size:13px}.status{border:1px solid #244c47;color:#73e4c3;background:#102a2a;padding:9px 13px;border-radius:30px;font-size:12px;white-space:nowrap}.status i{display:inline-block;width:7px;height:7px;background:#55ddb0;border-radius:50%;margin-left:6px}.panel,.tool,.login-card{background:#10182b;border:1px solid #202d49;border-radius:18px;padding:20px}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:12px}.panel h2,.tool h3{margin:0 0 8px}.upload-btn,button{background:#273654;color:#fff;border:1px solid #3b4d70;border-radius:10px;padding:11px 15px;font-weight:700;cursor:pointer;font-size:13px}.upload-btn,.primary{background:linear-gradient(120deg,#7652ee,#387fe9);border:0}.notice{margin-top:16px;padding:12px;background:#0b1221;border-radius:10px;color:#aab6d2;font-size:12px}.tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:18px}.tool span{color:#9c83ff;font-size:11px;font-weight:800}.tool h3{margin-top:10px}.tool p{font-size:12px;color:#8e9ab7;min-height:35px}input,select{width:100%;background:#090f1e;border:1px solid #293957;color:#edf1ff;border-radius:9px;padding:11px;margin:5px 0;font:inherit;font-size:13px}input[type=file]{font-size:11px}.tool button{width:100%;margin-top:8px}.ghost{background:transparent}.objects{max-height:420px;overflow:auto;margin-top:12px;border:1px solid #2a3b5a;border-radius:12px;background:#091222}.objects table{width:100%;border-collapse:collapse;table-layout:fixed;direction:rtl}.objects th{position:sticky;top:0;background:#1b2944;color:#c9bbff;font-size:11px;padding:11px 8px;text-align:right;z-index:1}.objects td{padding:10px 8px;border-top:1px solid #202f49;font-size:11px;overflow-wrap:anywhere;vertical-align:top}.objects tr:nth-child(even){background:#101b2e}.objects td:first-child{color:#b8a3ff;font-weight:800;direction:ltr;text-align:right}.objects .empty{padding:18px;text-align:center;color:var(--muted)}.objects-count{font-size:11px;color:#aebbd6;margin-top:8px}.message{margin:18px 0;padding:12px;border-radius:10px;background:#10182b;color:#b9c8e9;font-size:13px;white-space:pre-wrap}.error{background:#3a1824;color:#ffb7c3;padding:10px;border-radius:9px;margin:12px 0}.login-body{min-height:100vh;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at top,#1b2350,#090d19 60%)}.login-card{width:min(100%,390px);text-align:center;padding:32px}.logo{width:64px;height:64px;margin:0 auto 18px;font-size:30px}.login-card h1{margin:5px}.login-card label{display:block;text-align:right;margin-top:20px;font-size:12px;color:#aeb9d4}.wide{width:100%;margin:14px 0}.login-card small,footer{color:#63708f;font-size:10px}footer{text-align:center;padding:30px}@media(max-width:650px){.tools{grid-template-columns:1fr}.hero{align-items:flex-start;flex-direction:column}.panel-head{align-items:flex-start;flex-direction:column}.upload-btn{width:100%;text-align:center}}</style></head><body class="login-body"><main class="login-card"><div class="logo">Z</div><p class="eyebrow">ZYRON UABE WEB</p><h1>مرحباً بك</h1><p class="muted">أدخل كلمة المرور للانتقال إلى مساحة العمل.</p>{% if error %}<div class="error">{{error}}</div>{% endif %}<form method="post" action="/login"><label>كلمة المرور</label><input name="password" type="password" placeholder="أدخل كلمة المرور" required autofocus><button class="primary wide">دخول آمن</button></form><small>© ZYRON OFC</small></main></body></html>'
INDEX_HTML = '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZYRON UABE WEB</title><style>:root{--bg:#080b16;--line:#263653;--text:#f3f6ff;--muted:#9aa9c7;--violet:#8b6cff;--blue:#398cff;--green:#35d6a0}*{box-sizing:border-box}html,body{margin:0;width:100%;max-width:100%;overflow-x:hidden}body{background:radial-gradient(ellipse at 80% -15%,#20285b 0,transparent 38%),var(--bg);color:var(--text);font-family:system-ui,-apple-system,"Segoe UI",sans-serif}header{min-height:70px;border-bottom:1px solid #202b45;background:#0b1120ee;display:flex;align-items:center;justify-content:space-between;padding:10px max(16px,calc((100% - 1120px)/2));position:sticky;top:0;z-index:20;backdrop-filter:blur(14px)}.brand{display:flex;align-items:center;gap:12px}.brand-mark,.logo{display:grid;place-items:center;background:linear-gradient(135deg,var(--violet),var(--blue));font-weight:950;border-radius:14px;width:43px;height:43px;font-size:22px;box-shadow:0 8px 28px #7652ee55}.brand small{display:block;color:#91a0c0;font-size:9px;letter-spacing:2px}.wrap{width:100%;max-width:1120px;margin:28px auto;padding:0 16px}.hero{display:flex;align-items:center;justify-content:space-between;gap:15px;margin:24px 0 20px}.eyebrow{color:#b49fff;font-size:11px;letter-spacing:2px;font-weight:850}.hero h1{font-size:clamp(27px,5vw,42px);margin:5px 0}.muted{color:var(--muted);font-size:13px;line-height:1.7}.status{border:1px solid #245748;color:#76eac1;background:#102a2a;padding:9px 13px;border-radius:30px;font-size:12px}.status i{display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;margin-left:6px}.panel,.tool,.login-card{background:linear-gradient(145deg,#141e33,#0e1729);border:1px solid var(--line);border-radius:18px;padding:19px;box-shadow:0 12px 35px #0003}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:12px}.panel h2,.tool h3{margin:0 0 8px}.upload-btn,button{background:#243451;color:#fff;border:1px solid #3a4c6b;border-radius:12px;padding:12px 15px;font-weight:750;cursor:pointer;font-size:13px;transition:.18s;max-width:100%}button:hover{filter:brightness(1.16);transform:translateY(-1px)}button:disabled{opacity:.55;cursor:wait;transform:none}.upload-btn,.primary{background:linear-gradient(120deg,#7652ee,#387fe9);border:0}.notice{margin-top:14px;padding:12px 14px;background:#0a1222;border:1px solid #22314d;border-radius:12px;color:#b9c8e5;font-size:12px;line-height:1.6}.sections{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px;margin:20px 0}.section-btn{text-align:right;min-height:88px;padding:15px;background:linear-gradient(135deg,#182541,#111a2d);border:1px solid #2a3a5b;border-radius:17px;display:flex;align-items:center;gap:14px}.section-btn .ico{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,#7652ee44,#398cff33);font-size:21px;flex:none}.section-btn b{display:block;font-size:15px;margin-bottom:4px}.section-btn small{color:var(--muted);font-size:11px;font-weight:500;line-height:1.5}.section-view{display:none;margin-top:20px}.section-view.active{display:block}.section-title{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:14px}.section-title h2{margin:0;font-size:21px}.tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.tool{min-width:0;overflow:hidden;display:flex;flex-direction:column;gap:3px}.tool>p{margin:2px 0 8px}.tool>input,.tool>select{margin-top:7px}.tool>button{margin-top:10px}.tool span{color:#ad98ff;font-size:11px;font-weight:850}.tool h3{margin-top:9px;font-size:17px}.tool p{font-size:12px;color:var(--muted);min-height:35px;line-height:1.6}input,select{width:100%;min-width:0;background:#080f1e;border:1px solid #2a3b5a;color:var(--text);border-radius:11px;padding:12px;margin:6px 0;font:inherit;font-size:13px}input[type=file]{font-size:11px}.tool button{width:100%;margin-top:8px}.ghost{background:transparent}.objects{max-height:420px;overflow:auto;margin-top:12px;border:1px solid #2a3b5a;border-radius:12px;background:#091222}.objects table{width:100%;border-collapse:collapse;table-layout:fixed;direction:rtl}.objects th{position:sticky;top:0;background:#1b2944;color:#c9bbff;font-size:11px;padding:11px 8px;text-align:right;z-index:1}.objects td{padding:10px 8px;border-top:1px solid #202f49;font-size:11px;overflow-wrap:anywhere;vertical-align:top}.objects tr:nth-child(even){background:#101b2e}.objects td:first-child{color:#b8a3ff;font-weight:800;direction:ltr;text-align:right}.objects .empty{padding:18px;text-align:center;color:var(--muted)}.objects-count{font-size:11px;color:#aebbd6;margin-top:8px}.message{margin:18px 0;padding:13px 15px;border-radius:12px;background:#101a2e;border:1px solid #293a58;color:#c7d4f0;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}.error{background:#3a1824;color:#ffb7c3;padding:10px;border-radius:9px;margin:12px 0}.login-body{min-height:100vh;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at top,#1b2350,#090d19 60%)}.login-card{width:min(100%,390px);text-align:center;padding:32px}.logo{width:64px;height:64px;margin:0 auto 18px;font-size:30px}.login-card h1{margin:5px}.login-card label{display:block;text-align:right;margin-top:20px;font-size:12px;color:#aeb9d4}.wide{width:100%;margin:14px 0}.login-card small,footer{color:#71809f;font-size:10px}footer{text-align:center;padding:30px}.top-actions{display:flex;align-items:center;gap:9px}.save-main{background:linear-gradient(120deg,#0ea5a4,#22c55e)!important;color:#041b1a!important;border:0!important;font-weight:900;box-shadow:0 7px 24px #14b8a655}.save-overlay{position:fixed;inset:0;z-index:100;background:#030712cc;backdrop-filter:blur(9px);display:grid;place-items:center;padding:18px}.save-dialog{position:relative;width:min(100%,420px);padding:26px;border-radius:23px;background:linear-gradient(145deg,#202d4b,#111b30);border:1px solid #6476a0;box-shadow:0 24px 80px #0009;text-align:center}.save-dialog h2{margin:8px 0}.save-dialog label{display:block;text-align:right;margin-top:18px;color:#dce8ff;font-size:13px}.save-icon{font-size:36px}.dialog-close{position:absolute;top:12px;left:12px;width:36px;height:36px;padding:0;border-radius:50%}.message{border-right:4px solid #38bdf8;background:linear-gradient(100deg,#12283b,#17243a);box-shadow:0 8px 24px #0002}.tool{background:linear-gradient(145deg,#1a2944,#121d32);border-color:#35496d;box-shadow:0 13px 32px #0004}.section-btn{background:linear-gradient(125deg,#20375a,#18263f);border-color:#405a82;box-shadow:0 8px 22px #0003}.section-btn:hover{border-color:#72d6d0;background:linear-gradient(125deg,#28496a,#1d3150)}.section-btn .ico{background:linear-gradient(135deg,#14b8a655,#8b5cf655);box-shadow:inset 0 0 0 1px #ffffff12}.panel{background:linear-gradient(135deg,#1a2943,#111d32);border-color:#405575}.notice{background:#122b36;border-color:#28606a;color:#c5f4ed}.tool input:focus,.tool select:focus,input:focus,select:focus{outline:2px solid #38bdf8;outline-offset:1px;border-color:#38bdf8}.tool h3{color:#f4f7ff}.tool p{color:#b2c0dc}.section-title{padding:12px 14px;border-radius:14px;background:#172741;border:1px solid #33496b}.section-view.active{animation:sectionIn .24s ease-out}@keyframes sectionIn{from{opacity:.45;transform:translateY(7px)}to{opacity:1;transform:translateY(0)}}.tool input,.tool select{background:#0b1729;border-color:#3a4d6d}.objects{background:#0c1728;border-color:#3a4d6d}.objects th{background:#253b5e;color:#d8e6ff}.objects tr:nth-child(even){background:#17263d}@media(max-width:650px){.top-actions{gap:6px}.save-main{padding:10px 11px;font-size:12px}.save-dialog{padding:22px 17px}}.file-picker{position:relative;display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;text-align:center;overflow:hidden;cursor:pointer;touch-action:manipulation}.file-picker input[type=file]{position:absolute;inset:0;width:100%;height:100%;opacity:.01;cursor:pointer;font-size:100px;margin:0;padding:0;z-index:5}.panel-head>div{min-width:0;max-width:100%;overflow-wrap:anywhere}.obj,.message,.notice{overflow-wrap:anywhere;word-break:break-word}@media(max-width:650px){header{padding:10px 13px}.wrap{margin-top:17px;padding:0 12px}.hero{align-items:flex-start;flex-direction:column;margin:17px 0}.panel-head{align-items:flex-start;flex-direction:column}.upload-btn{width:100%;text-align:center}.sections{grid-template-columns:1fr;gap:10px}.section-btn{min-height:76px;padding:13px}.tools{grid-template-columns:minmax(0,1fr)}.panel,.tool{padding:14px;border-radius:15px}.section-title{align-items:flex-start}.status{white-space:normal}}</style></head><body><header><div class="brand"><div class="brand-mark">Z</div><div><b>ZYRON UABE</b><small>UNITY ASSET WORKSPACE</small></div></div><div class="top-actions"><button type="button" class="save-main" id="pendingSaveButton" onclick="openSaveDialog()">💾 حفظ الملف</button><form method="post" action="/logout"><button class="ghost">خروج</button></form></div></header><div id="saveDialog" class="save-overlay" style="display:none"><div class="save-dialog"><button class="dialog-close" onclick="closeSaveDialog()" aria-label="إغلاق">✕</button><div class="save-icon">💾</div><h2>حفظ ملف Unity النهائي</h2><p class="muted">اختر طريقة الضغط، ثم اضغط حفظ لتنزيل النسخة النهائية.</p><label for="savePacker">طريقة الضغط</label><select id="savePacker"><option value="original">Original — نفس الضغط الأصلي</option><option value="lzma">LZMA</option><option value="lz4">LZ4</option><option value="lz4hc">LZ4HC</option><option value="none">بدون ضغط</option></select><button class="primary wide" onclick="saveUnityNow()">حفظ وتنزيل الملف</button></div></div><main class="wrap"><section class="hero"><div><p class="eyebrow">WEB EDITION</p><h1>مساحة عمل Unity</h1><p class="muted">ارفع ملف Unity ثم اختر الأداة التي تريد استخدامها.</p></div><div class="status"><i></i> جاهز للعمل</div></section><section class="panel"><div class="panel-head"><div><h2>ملف العمل</h2><p class="muted" id="fileInfo">{{filename}}</p></div><label class="upload-btn file-picker">اختيار ملف Unity<input id="unityFile" type="file" accept=".assets,.bundle,.unity3d,.asset,.dat,*/*" aria-label="اختيار ملف Unity"></label></div><div id="uploadStatus" class="notice">ارفع ملفاً للبدء. لا تغلق الصفحة أثناء المعالجة.</div></section><div id="message" class="message" role="status" aria-live="polite">جاهز. ستظهر هنا نتيجة كل عملية.</div><section class="sections" id="sectionMenu"></section><div id="sectionViews"></div><section class="tools" id="toolSource" style="display:none"><article class="tool"><span>01</span><h3>قائمة PathID</h3><p>عرض PathID و Type و Name والبحث بينها.</p><input id="search" placeholder="بحث بالاسم أو النوع أو PathID"><button onclick="loadObjects()">عرض العناصر</button><div id="objects" class="objects"></div></article><article class="tool"><span>02</span><h3>استخراج TXT / JSON</h3><p>استخراج عنصر واحد أو عدة عناصر في ZIP.</p><input id="extractIds" placeholder="PathID — افصل بينها بفواصل"><select id="extractFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><button onclick="extractFiles()">استخراج الملفات</button></article><article class="tool"><span>03</span><h3>استبدال TXT / JSON</h3><p>استبدال عنصر واحد أو مجموعة باستخدام ملف واحد.</p><input id="replaceIds" placeholder="PathID — افصل بينها بفواصل"><select id="replaceFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><input id="replaceFile" type="file" accept=".txt,.json"><button onclick="replaceFiles()">تطبيق الاستبدال</button></article><article class="tool"><span>04</span><h3>استبدال جماعي ZIP</h3><p>يقرأ PathID من أسماء ملفات TXT/JSON داخل ZIP.</p><input id="massIds" placeholder="PathID المحددة"><select id="massFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><input id="massFile" type="file" accept=".zip"><button onclick="replaceZip()">استبدال من ZIP</button></article><article class="tool"><span>05</span><h3>حذف عناصر Unity</h3><p>حذف عنصر حسب PathID أو Type أو اسم يحتوي على النص. احتفظ بنسخة أصلية دائماً.</p><select id="deleteMode"><option value="pathid">PathID</option><option value="type">Type</option><option value="name">Name يحتوي على</option></select><input id="deleteValue" placeholder="القيمة المراد حذفها"><button onclick="deleteObjects()">حذف العناصر المحددة</button></article><article class="tool"><span>05</span><h3>استخراج صور PNG</h3><p>استخراج كل الصور أو تحديدها عبر PathID أو Type أو Name.</p><select id="pngMode"><option value="all">كل الصور</option><option value="pathid">PathID</option><option value="type">Type</option><option value="name">Name</option></select><input id="pngValue" placeholder="قيمة التحديد (اتركها فارغة لاستخراج الكل)"><button onclick="pngExport()">استخراج PNG إلى ZIP</button></article><article class="tool"><span>06</span><h3>استبدال صور PNG</h3><p>ارفع ZIP يحتوي صوراً بأسماء تبدأ بـ PathID، مثل 12345_avatar.png. يدعم Texture2D حالياً.</p><input id="pngReplaceZip" type="file" accept=".zip"><button onclick="pngReplace()">استبدال الصور</button></article><article class="tool"><span>06</span><h3>ضغط وحفظ</h3><p>إعادة حفظ ملف Unity بطريقة الضغط المطلوبة.</p><select id="packer"><option>original</option><option>lzma</option><option>lz4</option><option>lz4hc</option><option>none</option></select><button onclick="packFile()">إنشاء الملف النهائي</button></article><article class="tool"><span>07</span><h3>الاستخراج الجماعي</h3><p>اختر التحديد حسب PathID أو Type أو Name، ثم اختر TXT أو JSON. النتيجة ZIP.</p><select id="massExtractScope"><option value="pathid">حسب PathID</option><option value="type">حسب Type</option><option value="name">حسب Name</option></select><input id="massExtractValue" placeholder="PathID أو Type أو جزء من Name"><select id="massExtractFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><button onclick="massExtract()">استخراج العناصر</button></article><article class="tool"><span>08</span><h3>الاستبدال الجماعي</h3><p>اختر التحديد حسب PathID أو Type أو Name. TXT للنصوص TextAsset، ويمكن أن يحتوي TXT أيضاً على JSON لبقية الأنواع.</p><select id="massReplaceScope"><option value="pathid">حسب PathID</option><option value="type">حسب Type</option><option value="name">حسب Name</option></select><input id="massReplaceValue" placeholder="PathID أو Type أو جزء من Name"><select id="massReplaceFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><div id="massReplaceFormatHint" class="notice">TXT متاح لكل الأنواع: TextAsset كنص عادي، وبقية الأنواع كبيانات JSON داخل TXT. كما يمكنك اختيار JSON.</div><label class="file-picker upload-btn" id="massReplacePicker">📁 اختيار ملف ZIP<input id="massReplaceZip" type="file" accept=".zip" aria-label="اختيار ملف ZIP للاستبدال"></label><div id="massReplaceStatus" class="notice">لم يتم اختيار ملف بعد.</div><button id="massReplaceButton" class="primary" onclick="massReplace()">بدء الاستبدال الجماعي</button></article><article class="tool"><span>08</span><h3>استبدال النص داخل ZIP</h3><p>يبحث ويستبدل داخل ملفات TXT وJSON في ZIP مع الحفاظ على بقية الملفات.</p><input id="textZip" type="file" accept=".zip"><input id="findText" placeholder="النص الذي تريد البحث عنه"><input id="replaceText" placeholder="النص البديل"><button onclick="replaceTextZip()">استبدال النصوص</button></article><article class="tool"><span>09</span><h3>أدوات Scripts</h3><p>أدوات معالجة MeshCollider و Avatar Headshot. تنشئ نسخة جديدة ولا تستبدل الأصل مباشرة.</p><select id="scriptAction"><option value="mesh">MeshCollider Test</option><option value="avatar">Avatar Headshot</option></select><button onclick="runScript()">تشغيل الأداة</button></article><article class="tool"><span>10</span><h3>اختراق الجدران داخل ZIP</h3><p>يفحص ZIP ويعدّل أكبر ملف MeshCollider داخله ثم يعيده إلى ZIP بالضغط المختار.</p><input id="wallZip" type="file" accept=".zip"><select id="wallPacker"><option value="original">Original</option><option value="lzma">LZMA</option><option value="lz4">LZ4</option><option value="lz4hc">LZ4HC</option><option value="none">None</option></select><button onclick="wallZipTool()">معالجة الخريطة</button></article><article class="tool"><span>10</span><h3>Location Reveal</h3><p>تطبيق ملفات Shader TXT الموجودة في مجلد shader_colors على GitHub.</p><select id="revealKind"><option value="shader">Shader</option><option value="optional">Optional</option></select><select id="revealColor"><option value="red">Red</option><option value="yellow">Yellow</option><option value="blue">Blue</option><option value="coldblue">Cold Blue</option><option value="green">Green</option><option value="purple">Purple</option><option value="3d">3D</option></select><button onclick="locationReveal()">تشغيل Location Reveal</button></article><article class="tool"><span>11</span><h3>استبدال ملفات متعددة</h3><p>ارفع عدة ملفات TXT/JSON، ويُقرأ PathID من بداية اسم كل ملف.</p><select id="pairsFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><input id="pairsFiles" type="file" multiple accept=".txt,.json"><button onclick="replacePairs()">استبدال الملفات المحددة</button></article><article class="tool"><span>10</span><h3>لوحة RGB</h3><p>اختر لوناً وانسخ قيمة HEX أو RGBA.</p><input id="rgbColor" type="color" value="#ff0000"><button onclick="copyRGB()">نسخ HEX / RGBA</button><div id="rgbValue" class="notice">#FF0000 · RGBA(255, 0, 0, 255)</div></article><article class="tool"><span>17</span><h3>البحث والاستبدال داخل TXT / JSON</h3><p>ارفع ملفات TXT أو JSON أو ZIP يحتوي عليها، وابحث عن كلمة واستبدلها بالأخرى.</p><input id="findReplaceFiles" type="file" accept=".txt,.json,.zip" multiple><input id="findReplaceNeedle" type="text" placeholder="الكلمة أو النص المراد البحث عنه"><input id="findReplaceWith" type="text" placeholder="النص البديل"><select id="findReplaceMode"><option value="all">استبدال جميع التطابقات</option><option value="first">استبدال أول تطابق فقط في كل ملف</option></select><button onclick="findReplaceTextFiles()">بحث واستبدال وتنزيل</button></article></section><footer>ZYRON UABE WEB · © ZYRON OFC</footer></main><script>const $=id=>document.getElementById(id);function buildSections(){const groups=[{name:"إدارة ملف Unity وPathID",desc:"رفع الملف وعرض PathID وName وType",icon:"📁",ids:[0]},{name:"أدوات TXT وJSON",desc:"استخراج واستبدال والبحث داخل الملفات النصية",icon:"📝",ids:[1,2,10,16]},{name:"استخراج جماعي",desc:"استخراج حسب PathID أو Type أو Name",icon:"📤",ids:[8]},{name:"استبدال جماعي",desc:"استبدال العناصر حسب PathID أو Type أو Name",icon:"🧩",ids:[3,9,14]},{name:"قسم PNG",desc:"كل أدوات الصور: الاستخراج والاستبدال",icon:"🖼️",ids:[5,6]},{name:"حذف عناصر Unity",desc:"حذف حسب PathID أو Type أو Name",icon:"🗑️",ids:[4]},{name:"Scripts وأدوات الخريطة",desc:"أدوات Scripts وWall ZIP وLocation Reveal",icon:"🛠️",ids:[11,12,13]},{name:"الحفظ والضغط",desc:"إعادة حفظ ملف Unity باختيار طريقة الضغط",icon:"📦",ids:[7]},{name:"أدوات إضافية",desc:"لوحة RGB",icon:"🎨",ids:[15]}];const src=[...document.querySelectorAll(\'#toolSource .tool\')],menu=$(\'sectionMenu\'),views=$(\'sectionViews\');groups.forEach((g,i)=>{const b=document.createElement(\'button\');b.className=\'section-btn\';b.innerHTML=\'<span class="ico">\'+g.icon+\'</span><span><b>\'+g.name+\'</b><small>\'+g.desc+\'</small></span>\';b.onclick=()=>openSection(i);menu.appendChild(b);const v=document.createElement(\'section\');v.className=\'section-view\';v.id=\'sectionView\'+i;v.innerHTML=\'<div class="section-title"><h2>\'+g.name+\'</h2><button class="ghost" onclick="backSections()">← كل الأقسام</button></div><div class="tools"></div>\';g.ids.forEach(n=>{if(src[n])v.querySelector(\'.tools\').appendChild(src[n])});views.appendChild(v)})}function openSection(i){$(\'sectionMenu\').style.display=\'none\';document.querySelectorAll(\'.section-view\').forEach(x=>x.classList.remove(\'active\'));$(\'sectionView\'+i).classList.add(\'active\');window.scrollTo({top:0,behavior:\'smooth\'})}function backSections(){document.querySelectorAll(\'.section-view\').forEach(x=>x.classList.remove(\'active\'));$(\'sectionMenu\').style.display=\'grid\';window.scrollTo({top:0,behavior:\'smooth\'})}document.addEventListener(\'DOMContentLoaded\',buildSections);function msg(t,err=false){const el=$("message");el.textContent=t;el.style.color=err?"#ffb4c0":"#d5e8ff";el.style.borderRightColor=err?"#fb7185":(String(t).includes("جارٍ")?"#fbbf24":"#34d399");}async function api(url,opts={}){msg("⏳ جارٍ التنفيذ... يتم إرسال الطلب إلى الخادم.");try{let r=await fetch(url,opts);let raw=await r.text();let d;try{d=JSON.parse(raw)}catch(_){throw Error("الخادم لم يُرجع استجابة صالحة (HTTP "+r.status+"). أعد تحميل الصفحة ثم جرّب مجدداً.")}if(!r.ok||!d.ok)throw Error(d.error||"حدث خطأ (HTTP "+r.status+").");return d}catch(e){msg("❌ فشلت العملية: "+e.message,true);throw e}}async function upload(){let f=$("unityFile").files[0];if(!f)return;let fd=new FormData();fd.append("file",f);$("uploadStatus").textContent="جارٍ رفع وفحص الملف...";try{let d=await api("/upload",{method:"POST",body:fd});$("fileInfo").textContent=d.filename+" · "+d.count+" عنصر";$("uploadStatus").textContent="تم تحميل الملف بنجاح. عدد العناصر: "+d.count;msg("تم تجهيز ملف العمل.");loadObjects();}catch(e){$("uploadStatus").textContent=e.message;msg(e.message,true)}}$("unityFile").addEventListener("change",()=>{const f=$("unityFile").files&&$("unityFile").files[0];if(!f)return;$("uploadStatus").textContent="تم اختيار: "+f.name+" — جارٍ الرفع والفحص...";upload()});async function loadObjects(){const box=$("objects");try{box.innerHTML="<div class=empty>⏳ جارٍ تحميل جدول العناصر...</div>";let d=await api("/objects?q="+encodeURIComponent($("search").value));let rows=d.items.map(x=>`<tr><td>${esc(x.path_id)}</td><td>${esc(x.name)}</td><td>${esc(x.type)}</td></tr>`).join("");box.innerHTML=rows?`<table aria-label="قائمة عناصر Unity"><thead><tr><th>PathID</th><th>Name</th><th>Type</th></tr></thead><tbody>${rows}</tbody></table><div class="objects-count">عدد النتائج: ${d.total}${d.total>5000?" — عُرض أول 5000 عنصر":""}</div>`:"<div class=empty>لا توجد نتائج مطابقة.</div>";msg("تم تحميل جدول العناصر: "+d.total+" نتيجة.");}catch(e){box.innerHTML="<div class=empty>تعذّر تحميل القائمة.</div>";msg(e.message,true)}}function esc(s){return String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll(String.fromCharCode(34),"&quot;").replaceAll(String.fromCharCode(39),"&#39;")}let pendingDownload="";let pendingKind="";function downloadResult(d){if(d.download){pendingDownload=d.download;const fn=new URL(d.download,location.origin).searchParams.get("filename")||"";pendingKind=/\.unity$/i.test(fn)?"unity":"other";const b=$("pendingSaveButton");if(b){b.style.display="inline-flex";b.textContent=pendingKind==="unity"?"💾 حفظ ملف Unity النهائي":"⬇ حفظ النتيجة";}const current=$("message").textContent;const base=current&&!current.includes("جارٍ")?current:(d.message||"✅ نجحت العملية.");msg(base+"\\nالنتيجة جاهزة؛ اضغط زر الحفظ أعلى الصفحة لتنزيلها.");}else msg(d.message||"✅ اكتملت العملية بنجاح.");}function openSaveDialog(){if(pendingDownload&&pendingKind==="other"){location.href=pendingDownload;return;}$("saveDialog").style.display="grid";}function closeSaveDialog(){$("saveDialog").style.display="none";}async function saveUnityNow(){try{const fd=new FormData();fd.append("packer",$("savePacker").value);msg("⏳ جارٍ تجهيز الملف النهائي بالضغط المختار...");const d=await api("/pack",{method:"POST",body:fd});closeSaveDialog();pendingDownload=d.download;pendingKind="unity";location.href=d.download;msg("✅ تم تجهيز الملف النهائي وبدأ التنزيل.");}catch(e){msg("❌ فشل الحفظ: "+e.message,true);}}async function downloadPathIDs(){try{let d=await api("/pathids");downloadResult(d)}catch(e){msg(e.message,true)}}async function extractFiles(){try{let d=await api("/extract",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ids:$("extractIds").value,format:$("extractFormat").value})});msg("تم استخراج "+d.count+" ملف.");downloadResult(d)}catch(e){msg(e.message,true)}}async function replaceFiles(){try{let f=$("replaceFile").files[0];if(!f)throw Error("اختر ملف التعديل.");let fd=new FormData();fd.append("file",f);fd.append("ids",$("replaceIds").value);fd.append("format",$("replaceFormat").value);let d=await api("/replace",{method:"POST",body:fd});msg("نجح استبدال "+d.success+" عنصر.\\n"+(d.failed||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function replaceZip(){try{let f=$("massFile").files[0];if(!f)throw Error("اختر ZIP.");let fd=new FormData();fd.append("file",f);fd.append("ids",$("massIds").value);fd.append("format",$("massFormat").value);let d=await api("/replace-zip",{method:"POST",body:fd});msg("نجح استبدال "+d.success+" عنصر.\\n"+(d.failed||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function wallZipTool(){try{let f=$("wallZip").files[0];if(!f)throw Error("اختر ملف ZIP للخريطة.");let fd=new FormData();fd.append("file",f);fd.append("packer",$("wallPacker").value);let d=await api("/wall-zip",{method:"POST",body:fd});msg(d.message);downloadResult(d)}catch(e){msg(e.message,true)}}async function locationReveal(){try{let fd=new FormData();fd.append("kind",$("revealKind").value);fd.append("color",$("revealColor").value);let d=await api("/location-reveal",{method:"POST",body:fd});msg(d.message);downloadResult(d)}catch(e){msg(e.message,true)}}async function replacePairs(){try{let files=$("pairsFiles").files;if(!files.length)throw Error("اختر ملفات TXT/JSON.");let fd=new FormData();fd.append("format",$("pairsFormat").value);for(let f of files)fd.append("files",f);let d=await api("/replace-pairs",{method:"POST",body:fd});msg("نجح استبدال "+d.success+" عنصر.\\n"+(d.failed||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function deleteObjects(){try{let mode=$("deleteMode").value,value=$("deleteValue").value.trim();if(!value)throw Error("أدخل PathID أو Type أو Name.");if(!confirm("تحذير: الحذف يغيّر ملف Unity الحالي وقد يؤثر في العناصر التي تشير إلى العنصر المحذوف. هل تملك نسخة احتياطية وتريد المتابعة؟"))return;let fd=new FormData();fd.append("mode",mode);fd.append("value",value);let d=await api("/delete-objects",{method:"POST",body:fd});msg(d.message);downloadResult(d);loadObjects()}catch(e){msg(e.message,true)}}async function pngReplace(){try{let f=$("pngReplaceZip").files[0];if(!f)throw Error("اختر ZIP يحتوي صور PNG.");let fd=new FormData();fd.append("file",f);let d=await api("/png-replace",{method:"POST",body:fd});msg("تم استبدال "+d.success+" صورة. العناصر التي لم تنجح: "+(d.failed||[]).join(", "));downloadResult(d)}catch(e){msg(e.message,true)}}async function pngExport(){try{let d=await api("/png-export",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({selector:$("pngMode").value,value:$("pngValue").value})});msg("تم استخراج "+d.count+" صورة PNG.");downloadResult(d)}catch(e){msg(e.message,true)}}async function packFile(){openSaveDialog();$("savePacker").value=$("packer").value;}async function massExtract(){try{let value=$("massExtractValue").value.trim();if(!value)throw Error("أدخل قيمة التحديد.");let fd=new FormData();fd.append("scope",$("massExtractScope").value);fd.append("value",value);fd.append("action","extract");fd.append("format",$("massExtractFormat").value);let d=await api("/mass-scope",{method:"POST",body:fd});msg(d.message||("تم استخراج "+d.count+" ملف."));downloadResult(d)}catch(e){msg(e.message,true)}}$("massReplaceZip").addEventListener("change",()=>{const f=$("massReplaceZip").files&&$("massReplaceZip").files[0];$("massReplaceStatus").textContent=f?"تم اختيار: "+f.name+" ("+(f.size/1024/1024).toFixed(2)+" MB) — جاهز للرفع.":"لم يتم اختيار ملف بعد.";});$("massReplaceFormat").addEventListener("change",()=>{$("massReplaceFormatHint").textContent=$("massReplaceFormat").value==="txt"?"TXT متاح لكل الأنواع: TextAsset كنص عادي، وبقية الأنواع كبيانات JSON داخل TXT. كما يمكنك اختيار JSON.":"JSON مخصص للعناصر التي يمكن تحليل بياناتها إلى JSON، وتظهر تفاصيل أي عنصر غير مدعوم.";});async function massReplace(){const value=$("massReplaceValue").value.trim(),f=$("massReplaceZip").files[0],btn=$("massReplaceButton"),status=$("massReplaceStatus");try{if(!value)throw Error("أدخل قيمة التحديد حسب PathID أو Type أو Name.");if(!f)throw Error("اختر ملف ZIP للاستبدال أولاً.");if(!/\.zip$/i.test(f.name))throw Error("يجب اختيار ملف بصيغة ZIP.");const fd=new FormData();fd.append("scope",$("massReplaceScope").value);fd.append("value",value);fd.append("action","replace");fd.append("format",$("massReplaceFormat").value);fd.append("file",f);btn.disabled=true;btn.textContent="جارٍ الاستبدال...";status.textContent="⏳ جارٍ رفع "+f.name+"...";msg("⏳ جارٍ رفع ملف ZIP وبدء الاستبدال الجماعي...");const d=await new Promise((resolve,reject)=>{const xhr=new XMLHttpRequest();xhr.open("POST","/mass-scope");xhr.timeout=10*60*1000;xhr.upload.onprogress=e=>{if(e.lengthComputable){const pct=Math.round(e.loaded/e.total*100);status.textContent="جارٍ رفع الملف: "+pct+"% ("+(e.loaded/1024/1024).toFixed(2)+" / "+(e.total/1024/1024).toFixed(2)+" MB)";}};xhr.upload.onload=()=>{status.textContent="✅ اكتمل رفع الملف 100% — ⏳ جارٍ تنفيذ الاستبدال على الخادم، انتظر...";msg("تم رفع ZIP بالكامل. جارٍ الآن تطبيق الاستبدال وحفظ ملف Unity...");};xhr.onreadystatechange=()=>{if(xhr.readyState===3){status.textContent="تم رفع الملف — الخادم يعالج العناصر ويحفظ ملف Unity...";}};xhr.ontimeout=()=>reject(Error("استغرق الاستبدال أكثر من 10 دقائق. أعد المحاولة بملف أصغر أو عدد عناصر أقل."));xhr.onload=()=>{let data;try{data=JSON.parse(xhr.responseText)}catch(_){reject(Error("الخادم لم يُرجع استجابة صالحة (HTTP "+xhr.status+")."));return;}if(xhr.status<200||xhr.status>=300||!data.ok){reject(Error(data.error||"فشل الاستبدال (HTTP "+xhr.status+")."));return;}resolve(data)};xhr.onerror=()=>reject(Error("تعذر الاتصال بالخادم أثناء رفع ZIP."));xhr.onabort=()=>reject(Error("تم إلغاء رفع الملف."));xhr.send(fd)});status.textContent="✅ اكتمل الرفع والاستبدال بنجاح: "+(d.success||d.count||0)+" عنصر.";msg(d.message||("تم استبدال "+(d.success||d.count||0)+" عنصر."));await downloadResult(d)}catch(e){status.textContent="❌ فشل الاستبدال: "+e.message;msg(e.message,true)}finally{btn.disabled=false;btn.textContent="بدء الاستبدال الجماعي"}}async function replaceTextZip(){try{let f=$("textZip").files[0];if(!f)throw Error("اختر ملف ZIP.");let fd=new FormData();fd.append("file",f);fd.append("search",$("findText").value);fd.append("replacement",$("replaceText").value);let d=await api("/text-zip",{method:"POST",body:fd});msg("تم تعديل "+d.changed_files+" ملف TXT/JSON، وعدد الاستبدالات "+d.replacements);downloadResult(d)}catch(e){msg(e.message,true)}}async function findReplaceTextFiles(){try{let files=$("findReplaceFiles").files,needle=$("findReplaceNeedle").value,withText=$("findReplaceWith").value;if(!files.length)throw Error("اختر ملف TXT أو JSON أو ZIP.");if(!needle)throw Error("أدخل النص الذي تريد البحث عنه.");let fd=new FormData();for(let f of files)fd.append("files",f);fd.append("search",needle);fd.append("replacement",withText);fd.append("mode",$("findReplaceMode").value);let d=await api("/text-replace-files",{method:"POST",body:fd});msg("تم تعديل "+d.changed_files+" ملف، وعدد الاستبدالات: "+d.replacements+".\\n"+(d.skipped||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function runScript(){try{let fd=new FormData();fd.append("action",$("scriptAction").value);let d=await api("/script-tool",{method:"POST",body:fd});msg(d.message||"اكتملت الأداة.");downloadResult(d)}catch(e){msg(e.message,true)}}function copyRGB(){let h=$("rgbColor").value.toUpperCase(),r=parseInt(h.slice(1,3),16),g=parseInt(h.slice(3,5),16),b=parseInt(h.slice(5,7),16),v=h+" · RGBA("+[r,g,b,255].join(", ")+")";$ ("rgbValue").textContent=v;navigator.clipboard?.writeText(v).then(()=>msg("تم نسخ "+v)).catch(()=>msg(v))}$("rgbColor").addEventListener("input",()=>{let h=$("rgbColor").value.toUpperCase(),r=parseInt(h.slice(1,3),16),g=parseInt(h.slice(3,5),16),b=parseInt(h.slice(5,7),16);$("rgbValue").textContent=h+" · RGBA("+[r,g,b,255].join(", ")+")"});</script></body></html>'

def workdir():
    p = DATA_DIR / str(session.get("workspace") or "")
    p.mkdir(parents=True, exist_ok=True)
    return p

def logged_in(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not session.get("authorized"):
            return jsonify(ok=False, error="انتهت الجلسة. أعد تسجيل الدخول."), 401
        return fn(*a, **kw)
    return inner

def clean_name(v):
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in str(v or "UnityAsset"))[:70]

def typ(o):
    try: return o.type.name
    except Exception: return "Unknown"

def name(o):
    try: return o.peek_name() or "Unknown"
    except Exception: return "Unknown"

def parse_ids(raw):
    ids=[]
    for part in re.split(r"[\s,;]+", (raw or "").strip()):
        if not part: continue
        try: pid=int(part)
        except ValueError: raise ValueError(f"PathID غير صالح: {part}")
        if pid not in ids: ids.append(pid)
    if not ids: raise ValueError("أدخل PathID واحداً على الأقل.")
    if len(ids)>MAX_BATCH_IDS: raise ValueError(f"الحد الأقصى {MAX_BATCH_IDS} PathID.")
    return ids

def current_asset():
    p=workdir()/"current.unity"
    if not p.is_file(): raise ValueError("ارفع ملف Unity أولاً.")
    return p

def find_obj(env,pid):
    return next((o for o in env.objects if int(o.path_id)==int(pid)),None)

@app.get("/")
def home():
    if not session.get("authorized"): return render_template_string(LOGIN_HTML)
    return render_template_string(INDEX_HTML, filename=session.get("filename","Unity file"))

@app.post("/login")
def login():
    expected=os.environ.get("SITE_PASSWORD","")
    if not expected:
        return render_template_string(LOGIN_HTML, error="لم يتم ضبط SITE_PASSWORD في إعدادات الاستضافة.")
    supplied=request.form.get("password","")
    import hmac
    if hmac.compare_digest(supplied,expected):
        session.clear()
        session["authorized"]=True
        session["workspace"]=secrets.token_urlsafe(18)
        session.permanent=True
        return redirect(url_for("home"))
    return render_template_string(LOGIN_HTML,error="كلمة السر غير صحيحة.")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.get("/health")
def health(): return {"ok":True,"service":"ZYRON UABE WEB"}

@app.post("/upload")
@logged_in
def upload():
    f=request.files.get("file")
    if not f or not f.filename: return jsonify(ok=False,error="اختر ملف Unity.")
    if len(f.filename)>180: return jsonify(ok=False,error="اسم الملف طويل.")
    dest=workdir()/"current.unity"
    f.save(dest)
    session["filename"]=secure_filename(f.filename) or "Unity file"
    session.modified=True
    try:
        env=ArisuFxPy.load(str(dest))
        count=len(env.objects)
        del env; gc.collect()
        return jsonify(ok=True,filename=session["filename"],count=count,size=dest.stat().st_size)
    except Exception as e:
        dest.unlink(missing_ok=True)
        log.exception("Unity load failed")
        return jsonify(ok=False,error="تعذّر فتح الملف. تأكد أنه ملف Unity صالح."),400

@app.get("/objects")
@logged_in
def objects():
    try:
        env=ArisuFxPy.load(str(current_asset()))
        rows=[{"path_id":int(o.path_id),"type":typ(o),"name":name(o)} for o in env.objects]
        q=request.args.get("q","").casefold()
        if q: rows=[x for x in rows if q in str(x["path_id"]).casefold() or q in x["type"].casefold() or q in x["name"].casefold()]
        rows.sort(key=lambda x:str(x["path_id"]))
        return jsonify(ok=True,total=len(rows),items=rows[:5000])
    except Exception as e:
        log.exception("Object listing failed")
        return jsonify(ok=False,error="تعذّرت قراءة العناصر."),400

@app.get("/pathids")
@logged_in
def pathids():
    try:
        env=ArisuFxPy.load(str(current_asset()))
        rows=[f"{int(o.path_id)}\t{typ(o)}\t{name(o)}" for o in env.objects]
        del env; gc.collect()
        out=workdir()/"ZYRON_PathID_List.txt"; out.write_text("PathID\tType\tName\n"+"\n".join(rows),encoding="utf-8")
        return jsonify(ok=True,count=len(rows),download=url_for("download",filename=out.name))
    except Exception as e: return jsonify(ok=False,error=str(e)[:400]),400

@app.post("/extract")
@logged_in
def extract():
    try:
        data=request.get_json(force=True)
        fmt=data.get("format","txt").lower()
        if fmt not in ("txt","json"): raise ValueError("الصيغة غير مدعومة.")
        ids=parse_ids(data.get("ids",""))
        env=ArisuFxPy.load(str(current_asset()))
        objmap={int(o.path_id):o for o in env.objects}
        out=workdir()/"exports"; out.mkdir(exist_ok=True)
        made=[]
        for pid in ids:
            obj=objmap.get(pid)
            if obj is None: continue
            if fmt=="txt" and typ(obj)=="TextAsset":
                parsed=obj.parse_as_object(); raw=getattr(parsed,"m_Script",None)
                if raw is None: continue
                content=raw.decode("utf-8","replace") if isinstance(raw,bytes) else str(raw)
            else:
                val=obj.parse_as_dict()
                if not isinstance(val,dict): continue
                content=json.dumps(val,ensure_ascii=False,indent=2,default=str)
            p=out/f"ZYRON_{pid}_{clean_name(name(obj))}.{fmt}"
            p.write_text(content,encoding="utf-8"); made.append(p)
        del env; gc.collect()
        if not made: raise ValueError("لم يتم العثور على عناصر قابلة للاستخراج.")
        archive=workdir()/f"ZYRON_Exports_{fmt.upper()}.zip"
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
            for p in made: z.write(p,p.name); p.unlink(missing_ok=True)
        return jsonify(ok=True,download=url_for("download",filename=archive.name),count=len(made))
    except Exception as e:
        return jsonify(ok=False,error=str(e)[:500]),400

@app.post("/replace")
@logged_in
def replace():
    try:
        source=current_asset()
        fmt=request.form.get("format","txt").lower()
        if fmt not in {"txt", "json"}: raise ValueError("الصيغة غير مدعومة.")
        ids=parse_ids(request.form.get("ids",""))
        f=request.files.get("file")
        if not f: raise ValueError("اختر ملف TXT أو JSON.")
        incoming=workdir()/("incoming_"+secure_filename(f.filename))
        f.save(incoming)
        env=ArisuFxPy.load(str(source))
        objmap={int(o.path_id):o for o in env.objects}
        text, _encoding = _decode_text_payload(incoming.read_bytes())
        parsed=None
        if fmt=="json":
            parsed=json.loads(text)
            if not isinstance(parsed,dict): raise ValueError("ملف JSON يجب أن يحتوي object.")
        ok=[]; failed=[]
        for pid in ids:
            obj=objmap.get(pid)
            if obj is None: failed.append(str(pid)+": غير موجود"); continue
            try:
                if fmt=="txt" and typ(obj)=="TextAsset":
                    _patch_text_asset(obj, text)
                else:
                    data=parsed
                    if fmt=="txt":
                        data=json.loads(text)
                        if not isinstance(data,dict): raise ValueError("TXT لهذا النوع يجب أن يحتوي JSON object.")
                    _patch_object_data(obj, json.loads(json.dumps(data)))
                ok.append(pid)
            except Exception as e: failed.append(f"{pid}: {str(e)[:120]}")
        if not ok: raise ValueError("لم ينجح أي استبدال. "+ " | ".join(failed[:8]))
        raw=env.file.save(packer="original")
        out=workdir()/"modified.unity"; out.write_bytes(raw)
        shutil.copy2(out,source)
        incoming.unlink(missing_ok=True); del env; gc.collect()
        return jsonify(ok=True,success=len(ok),failed=failed,download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("Replace failed")
        return jsonify(ok=False,error=str(e)[:600]),400

@app.post("/replace-zip")
@logged_in
def replace_zip():
    try:
        source=current_asset(); f=request.files.get("file")
        if not f: raise ValueError("ارفع ملف ZIP.")
        fmt=request.form.get("format","txt").lower()
        if fmt not in {"txt", "json"}: raise ValueError("الصيغة غير مدعومة؛ اختر TXT أو JSON.")
        ids=parse_ids(request.form.get("ids",""))
        zpath=workdir()/"mass_edit.zip"; f.save(zpath)
        env=ArisuFxPy.load(str(source)); objmap={int(o.path_id):o for o in env.objects}
        ok=[]; failed=[]
        with zipfile.ZipFile(zpath) as z:
            members=[x for x in z.infolist() if not x.is_dir()]
            if len(members)>5000 or sum(x.file_size for x in members)>500*1024*1024: raise ValueError("حجم ZIP أو عدد ملفاته كبير جداً.")
            for m in members:
                p=Path(m.filename).name
                if Path(p).suffix.lower()!=("."+fmt): continue
                match=re.match(r"^(?:ZYRON|OUSIM)_(-?\d+)(?:_|$)",Path(p).stem,re.I)
                try: pid=int(match.group(1)) if match else int(Path(p).stem)
                except: failed.append(p+": اسم الملف لا يحتوي PathID"); continue
                if pid not in ids or pid not in objmap: failed.append(p+": PathID غير محدد أو غير موجود"); continue
                tmp=workdir()/("tmp_"+str(pid)+"."+fmt)
                tmp.write_bytes(z.read(m))
                try:
                    obj=objmap[pid]; content, _encoding = _decode_text_payload(tmp.read_bytes())
                    if fmt=="txt" and typ(obj)=="TextAsset":
                        _patch_text_asset(obj, content)
                    else:
                        d=json.loads(content)
                        if not isinstance(d,dict): raise ValueError("يجب أن يكون JSON object")
                        _patch_object_data(obj, d)
                    ok.append(pid)
                except Exception as e: failed.append(f"{pid}: {str(e)[:100]}")
                finally: tmp.unlink(missing_ok=True)
        if not ok: raise ValueError("لم ينجح استبدال أي عنصر.")
        out=workdir()/"modified.unity"; out.write_bytes(env.file.save(packer="original"))
        shutil.copy2(out,source); del env; gc.collect()
        return jsonify(ok=True,success=len(ok),failed=failed,download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("ZIP replace failed")
        return jsonify(ok=False,error=str(e)[:600]),400

@app.post("/replace-pairs")
@logged_in
def replace_pairs_route():
    try:
        fmt=request.form.get("format","txt").lower()
        if fmt not in {"txt","json"}: raise ValueError("الصيغة غير مدعومة.")
        files=request.files.getlist("files")
        if not files: raise ValueError("لم يتم اختيار ملفات.")
        if len(files)>MAX_BATCH_IDS: raise ValueError(f"الحد الأقصى {MAX_BATCH_IDS} ملفاً في المرة الواحدة.")
        env=ArisuFxPy.load(str(current_asset())); objmap={int(o.path_id):o for o in env.objects}; ok=[]; failed=[]
        for f in files:
            base=secure_filename(f.filename or "")
            if Path(base).suffix.lower()!="."+fmt: failed.append((base,"امتداد الملف لا يطابق الصيغة")); continue
            match=re.match(r"^(?:ZYRON|OUSIM)_(-?\d+)(?:_|$)",Path(base).stem,re.I)
            try: pid=int(match.group(1)) if match else int(Path(base).stem)
            except ValueError: failed.append((base,"اسم الملف لا يبدأ بـ PathID")); continue
            obj=objmap.get(pid)
            if obj is None: failed.append((pid,"PathID غير موجود")); continue
            try:
                content, _encoding = _decode_text_payload(f.read())
                if fmt=="txt" and typ(obj)=="TextAsset":
                    _patch_text_asset(obj, content)
                else:
                    data=json.loads(content)
                    if not isinstance(data,dict): raise ValueError("يجب أن يكون JSON object")
                    _patch_object_data(obj, data)
                ok.append(pid)
            except Exception as e: failed.append((pid,str(e)[:160]))
        if not ok: raise ValueError("لم ينجح استبدال أي ملف. "+" | ".join(str(x) for x in failed[:8]))
        raw=env.file.save(packer="original"); out=workdir()/"ZYRON_PAIRS_MODIFIED.unity"; out.write_bytes(raw); shutil.copy2(out,current_asset())
        del env; gc.collect()
        return jsonify(ok=True,success=len(ok),failed=failed,download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("Pair replace failed"); return jsonify(ok=False,error=str(e)[:550]),400

@app.post("/location-reveal")
@logged_in
def location_reveal():
    try:
        kind=request.form.get("kind"); color=request.form.get("color")
        ids={"shader":[-6752853195891321129,-3333330928057165289,-2201932135457296856,839317541599106419,6276975003217442154],"optional":[-6752853195891321129,-723329848025175956,-2201932135457296856,-3333330928057165289,6276975003217442154,839317541599106419]}
        colors={"red":["red","rouge","احمر"],"yellow":["yellow","jaune","asfar","اصفر"],"blue":["blue","bleu","azraq","ازرق"],"coldblue":["coldblue","cold_blue","bluecold","iceblue","icyblue","cold-blue","ازرقبارد"],"green":["green","vert","akhdar","اخضر"],"purple":["purple","violet","banafsaji","بنفسجي"],"3d":["3d","3-d","three_d","threed"]}
        if kind not in ids or color not in colors: raise ValueError("نوع أو لون Location Reveal غير صحيح.")
        api_url="https://api.github.com/repos/madmadaldyn459-rgb/UABE/contents/shader_colors"
        req=urllib.request.Request(api_url,headers={"User-Agent":"ZYRON-UABE-Web","Accept":"application/vnd.github+json"})
        with urllib.request.urlopen(req,timeout=25) as response: listing=json.loads(response.read().decode("utf-8"))
        candidates=[]
        for item in listing if isinstance(listing,list) else []:
            if item.get("type")!="file" or not str(item.get("name","" )).lower().endswith(".txt"): continue
            stem=re.sub(r"[^a-z0-9\u0600-\u06ff]","",Path(item["name"]).stem.casefold())
            if any(re.sub(r"[^a-z0-9\u0600-\u06ff]","",a.casefold()) in stem for a in colors[color]): candidates.append(item)
        if not candidates: raise ValueError("لم أجد ملف TXT لهذا اللون في مجلد shader_colors على GitHub.")
        candidates.sort(key=lambda x:(len(Path(x.get("name","")).stem),x.get("name","").casefold()))
        url=candidates[0].get("download_url")
        if not url: raise ValueError("رابط ملف اللون غير متوفر.")
        req=urllib.request.Request(url,headers={"User-Agent":"ZYRON-UABE-Web"})
        with urllib.request.urlopen(req,timeout=30) as response: patch=json.loads(response.read().decode("utf-8-sig"))
        if not isinstance(patch,dict): raise ValueError("ملف اللون ليس JSON object.")
        required={"m_Name","m_ParsedForm","platforms","offsets","compressedLengths","decompressedLengths","compressedBlob","stageCounts","m_Dependencies","m_NonModifiableTextures","m_ShaderIsBaked"}
        if required.difference(patch): raise ValueError("ملف اللون لا يحتوي بيانات Shader كاملة.")
        env=ArisuFxPy.load(str(current_asset())); objmap={int(o.path_id):o for o in env.objects}; changed=[]; skipped=[]
        for pid in ids[kind]:
            obj=objmap.get(pid)
            if obj is None: skipped.append(pid); continue
            if typ(obj).casefold()!="shader": skipped.append(pid); continue
            try: _patch_object_data(obj, copy.deepcopy(patch)); changed.append(pid)
            except Exception: skipped.append(pid); log.exception("Location reveal patch failed: %s",pid)
        if not changed: raise ValueError("لم يتم العثور على Shader صالح للتعديل ضمن PathID المحددة.")
        raw=env.file.save(packer="original"); out=workdir()/f"ZYRON_LOCATION_{kind.upper()}_{color.upper()}.unity"; out.write_bytes(raw); shutil.copy2(out,current_asset())
        del env; gc.collect()
        return jsonify(ok=True,message=f"تم تعديل {len(changed)} Shader. العناصر التي تم تجاوزها: {len(skipped)}.",download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("Location reveal failed"); return jsonify(ok=False,error=str(e)[:500]),400

@app.post("/delete-objects")
@logged_in
def delete_objects():
    env = None
    check = None
    try:
        mode = request.form.get("mode", "")
        value = request.form.get("value", "").strip()
        if mode not in {"pathid", "type", "name"}:
            raise ValueError("طريقة التحديد غير صحيحة.")
        if not value:
            raise ValueError("أدخل قيمة البحث.")

        wanted_ids = set(parse_ids(value)) if mode == "pathid" else None
        env = ArisuFxPy.load(str(current_asset()))

        # BundleFile itself has no object table. The actual object tables are
        # held by SerializedFile assets returned by Environment.assets.
        assets = list(getattr(env, "assets", []) or [])
        if not assets:
            raise ValueError("لم أجد ملفات Asset الداخلية القابلة للتعديل داخل ملف Unity.")

        matches = []
        for asset in assets:
            table = getattr(asset, "objects", None)
            if not isinstance(table, dict):
                continue
            for key, obj in list(table.items()):
                try:
                    object_id = int(getattr(obj, "path_id", key))
                    if mode == "pathid":
                        selected = object_id in wanted_ids
                    elif mode == "type":
                        selected = typ(obj).casefold() == value.casefold()
                    else:
                        selected = value.casefold() in name(obj).casefold()
                    if selected:
                        matches.append((asset, key, object_id))
                except Exception:
                    continue

        if not matches:
            listed_ids = set()
            try:
                listed_ids = {int(obj.path_id) for obj in env.objects}
            except Exception:
                pass
            if mode == "pathid":
                missing = sorted(wanted_ids - listed_ids)
                raise ValueError("لم يتم العثور على العناصر المطلوبة داخل جداول Assets. غير الموجودة: " + ", ".join(map(str, missing[:20])))
            raise ValueError("لم يتم العثور على عناصر مطابقة داخل جداول Assets.")
        if len(matches) > 5000:
            raise ValueError("عدد العناصر المحددة يتجاوز حد الحذف 5000.")

        removed_ids = set()
        removed_count = 0
        changed_assets = set()
        for asset, key, object_id in matches:
            table = asset.objects
            if key in table:
                del table[key]
                removed_ids.add(object_id)
                removed_count += 1
                changed_assets.add(id(asset))
        if not removed_count:
            raise ValueError("لم يتم حذف أي عنصر من جداول Assets.")

        # mark_changed propagates to the containing BundleFile, so env.file.save()
        # repacks the modified inner SerializedFile into the original bundle.
        for asset in assets:
            if id(asset) in changed_assets:
                marker = getattr(asset, "mark_changed", None)
                if not callable(marker):
                    raise TypeError("ملف Asset لا يدعم تسجيل التغييرات للحفظ.")
                marker()

        raw = env.file.save(packer="original")
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError("المكتبة لم تُرجع ملف Unity صالحاً بعد الحذف.")

        # Re-open and verify that the selected PathIDs are absent.
        check = ArisuFxPy.load(bytes(raw))
        remaining = {int(obj.path_id) for obj in check.objects}
        still_present = removed_ids.intersection(remaining)
        if still_present:
            raise ValueError("فشل التحقق من الحذف لبعض العناصر: " + ", ".join(map(str, sorted(still_present)[:20])))

        out = workdir() / "ZYRON_OBJECTS_DELETED.unity"
        out.write_bytes(raw)
        shutil.copy2(out, current_asset())
        del check
        check = None
        del env
        env = None
        gc.collect()
        message = f"تم حذف {removed_count} عنصر والتحقق من اختفائها من ملف Unity. احتفظ بنسخة احتياطية قبل متابعة التعديل."
        return jsonify(ok=True, count=removed_count, message=message, download=url_for("download", filename=out.name))
    except Exception as e:
        if check is not None:
            del check
        if env is not None:
            del env
        gc.collect()
        log.exception("Object deletion failed")
        return jsonify(ok=False, error=str(e)[:500]), 400

@app.post("/png-replace")
@logged_in
def png_replace():
    try:
        f=request.files.get("file")
        if not f: raise ValueError("ارفع ملف ZIP يحتوي صور PNG.")
        zpath=workdir()/"png_replacements.zip"; f.save(zpath)
        env=ArisuFxPy.load(str(current_asset()))
        objmap={int(o.path_id):o for o in env.objects}
        success=[]; failed=[]
        with zipfile.ZipFile(zpath,"r") as archive:
            members=[m for m in archive.infolist() if not m.is_dir()]
            if not members: raise ValueError("ملف ZIP فارغ.")
            if len(members)>1000 or sum(m.file_size for m in members)>200*1024*1024: raise ValueError("ZIP يتجاوز الحد: 1000 ملف أو 200MB.")
            for member in members:
                base=Path(member.filename).name
                if Path(base).suffix.lower()!=".png": continue
                match=re.match(r"^(-?\d+)(?:_|$)",Path(base).stem)
                if not match: failed.append(base+": اسم الملف يجب أن يبدأ بـ PathID"); continue
                pid=int(match.group(1)); obj=objmap.get(pid)
                if obj is None: failed.append(f"{pid}: PathID غير موجود"); continue
                if typ(obj)!="Texture2D": failed.append(f"{pid}: النوع {typ(obj)} غير مدعوم للاستبدال حالياً"); continue
                try:
                    raw=archive.read(member)
                    with Image.open(BytesIO(raw)) as source_image:
                        source_image.load()
                        replacement_image=source_image.convert("RGBA")
                    parsed=obj.parse_as_object()
                    parsed.image=replacement_image
                    parsed.save()
                    success.append(pid)
                except Exception as exc:
                    failed.append(f"{pid}: {str(exc)[:140]}")
        if not success: raise ValueError("لم يتم استبدال أي صورة. تأكد من PathID وأن العناصر من نوع Texture2D. " + " | ".join(failed[:8]))
        raw=env.file.save(packer="original")
        if not isinstance(raw,(bytes,bytearray)): raise TypeError("لم تُرجع المكتبة ملف Unity صالحاً.")
        out=workdir()/"ZYRON_PNG_REPLACED.unity"; out.write_bytes(raw); shutil.copy2(out,current_asset())
        del env; gc.collect()
        return jsonify(ok=True,success=len(success),failed=failed,download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("PNG replace failed"); return jsonify(ok=False,error=str(e)[:600]),400

@app.post("/pack")
@logged_in
def pack():
    try:
        packer=request.form.get("packer","original")
        if packer not in {"original","lzma","lz4","lz4hc","none"}: raise ValueError("طريقة الضغط غير صحيحة.")
        env=ArisuFxPy.load(str(current_asset()))
        raw=env.file.save(packer=packer)
        out=workdir()/("ZYRON_FINAL_"+packer+".unity"); out.write_bytes(raw)
        return jsonify(ok=True,download=url_for("download",filename=out.name))
    except Exception as e: return jsonify(ok=False,error=str(e)[:400]),400

@app.post("/png-export")
@logged_in
def png_export():
    try:
        data=request.get_json(force=True); selector=data.get("selector","all")
        env=ArisuFxPy.load(str(current_asset()))
        supported={"Texture2D","Sprite","Texture2DArray"}
        objs=list(env.objects)
        if selector=="all": selected=[o for o in objs if typ(o) in supported]
        elif selector=="pathid":
            ids=parse_ids(data.get("value","")); selected=[o for o in objs if int(o.path_id) in ids]
        elif selector=="type":
            v=str(data.get("value","")).casefold(); selected=[o for o in objs if typ(o).casefold()==v]
        elif selector=="name":
            v=str(data.get("value","")).casefold(); selected=[o for o in objs if v in name(o).casefold()]
        else: raise ValueError("طريقة تحديد الصور غير صحيحة.")
        selected=[o for o in selected if typ(o) in supported]
        outdir=workdir()/"pngs"; shutil.rmtree(outdir,ignore_errors=True); outdir.mkdir()
        manifest={"format":"ZYRON PNG export manifest v1","images":[]}
        for o in selected:
            try:
                parsed=o.parse_as_object(); imgs=list(parsed.images) if typ(o)=="Texture2DArray" else [parsed.image]
                for i,img in enumerate(imgs):
                    fn=f"{int(o.path_id)}_{clean_name(name(o))}{('_'+str(i)) if len(imgs)>1 else ''}.png"
                    img.save(outdir/fn,format="PNG")
                    manifest["images"].append({"file":fn,"path_id":int(o.path_id),"type":typ(o),"name":name(o),"array_index":i if len(imgs)>1 else None})
            except Exception: log.exception("PNG export object failed")
        if not manifest["images"]: raise ValueError("لم أستطع استخراج صور من العناصر المحددة.")
        (outdir/"images_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
        archive=workdir()/"ZYRON_PNG_Images.zip"
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
            for p in outdir.iterdir():
                if p.is_file(): z.write(p,p.name)
        del env; gc.collect()
        return jsonify(ok=True,count=len(manifest["images"]),download=url_for("download",filename=archive.name))
    except Exception as e:
        log.exception("PNG export failed")
        return jsonify(ok=False,error=str(e)[:500]),400

@app.post("/mass-scope")
@logged_in
def mass_scope():
    env=None
    try:
        scope=request.form.get("scope", "")
        value=request.form.get("value", "").strip()
        action=request.form.get("action", "extract")
        fmt=request.form.get("format", "txt").lower()
        if scope not in {"pathid", "type", "name"}:
            raise ValueError("اختر طريقة التحديد: PathID أو Type أو Name.")
        if fmt not in {"txt", "json"}:
            raise ValueError("اختر صيغة TXT أو JSON.")
        if not value:
            raise ValueError("أدخل قيمة التحديد.")
        env=ArisuFxPy.load(str(current_asset()))
        if scope=="pathid":
            # Mass-scope supports up to 5000 PathIDs; the 100-ID limit remains
            # in place for the other single/batch endpoints.
            parts=re.split(r"[\s,;]+", value.strip())
            wanted=set()
            for part in parts:
                if not part:
                    continue
                try:
                    wanted.add(int(part))
                except ValueError:
                    raise ValueError(f"القيمة ليست PathID رقمياً: {part}")
            if not wanted:
                raise ValueError("أدخل PathID واحداً على الأقل.")
            if len(wanted)>5000:
                raise ValueError("الحد الأقصى في الاستبدال الجماعي هو 5000 PathID.")
            selected=[o for o in env.objects if int(o.path_id) in wanted]
        elif scope=="type":
            selected=[o for o in env.objects if typ(o).casefold()==value.casefold()]
        else:
            selected=[o for o in env.objects if value.casefold() in name(o).casefold()]
        if not selected:
            raise ValueError("لم يتم العثور على عناصر مطابقة. تحقق من قيمة PathID أو Type أو Name.")
        if len(selected)>5000:
            raise ValueError("عدد العناصر يتجاوز حد 5000.")
        outdir=workdir()/"scope"
        outdir.mkdir(exist_ok=True)
        if action=="extract":
            made=[]; skipped=[]
            for o in selected:
                try:
                    if fmt=="txt" and typ(o)=="TextAsset":
                        # TextAsset TXT keeps its original plain-text content.
                        parsed=o.parse_as_object()
                        raw=getattr(parsed,"m_Script",None)
                        if raw is None:
                            skipped.append(str(int(o.path_id))); continue
                        content=raw.decode("utf-8","replace") if isinstance(raw,bytes) else str(raw)
                    else:
                        # Every other Unity type is exported as JSON text in a .txt file.
                        data=o.parse_as_dict()
                        if not isinstance(data,dict):
                            skipped.append(str(int(o.path_id))); continue
                        content=json.dumps(data,ensure_ascii=False,indent=2,default=str)
                    q=outdir/f"ZYRON_{int(o.path_id)}_{clean_name(name(o))}.{fmt}"
                    q.write_text(content,encoding="utf-8")
                    made.append(q)
                except Exception:
                    log.exception("Mass scope export item failed")
                    skipped.append(str(int(o.path_id)))
            del env; env=None; gc.collect()
            if not made:
                raise ValueError("لم أجد عناصر قابلة للاستخراج بهذه الصيغة. قد تكون العناصر غير قابلة للتحليل.")
            archive=workdir()/"ZYRON_MASS_SCOPE_EXPORT.zip"
            with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
                for q in made: z.write(q,q.name)
            return jsonify(ok=True,count=len(made),skipped=len(skipped),download=url_for("download",filename=archive.name),message=f"تم استخراج {len(made)} ملف بصيغة {fmt.upper()}.")
        if action!="replace":
            raise ValueError("العملية غير مدعومة.")
        f=request.files.get("file")
        if not f:
            raise ValueError("ارفع ملف ZIP للاستبدال.")
        zpath=workdir()/"scope_replace.zip"
        f.save(zpath)
        objmap={int(o.path_id):o for o in selected}
        ok=[]; failed=[]
        with zipfile.ZipFile(zpath) as z:
            members=[m for m in z.infolist() if not m.is_dir()]
            if len(members)>5000 or sum(m.file_size for m in members)>500*1024*1024:
                raise ValueError("ZIP أكبر من الحدود المسموحة.")
            for m in members:
                base=Path(m.filename).name
                if Path(base).suffix.lower()!=('.'+fmt):
                    continue
                mt=re.match(r"^(?:ZYRON|OUSIM)_(-?\d+)(?:_|$)",Path(base).stem,re.I)
                try:
                    pid=int(mt.group(1)) if mt else int(Path(base).stem)
                except ValueError:
                    failed.append(base+": اسم الملف لا يحتوي PathID"); continue
                obj=objmap.get(pid)
                if obj is None:
                    failed.append(f"{base}: PathID {pid} ليس ضمن العناصر المحددة (أو غير موجود في ملف Unity)")
                    continue
                try:
                    content, _encoding = _decode_text_payload(z.read(m))
                    if fmt=="txt" and typ(obj)=="TextAsset":
                        _patch_text_asset(obj, content)
                    else:
                        # Non-TextAsset objects may also be replaced from a .txt
                        # file when that file contains a valid JSON object.
                        try:
                            data=json.loads(content)
                        except json.JSONDecodeError as exc:
                            if fmt=="txt":
                                raise ValueError(f"العنصر من نوع {typ(obj)}؛ ملف TXT لهذا النوع يجب أن يحتوي JSON صالحاً، أو اختر JSON. {exc.msg}")
                            raise
                        if not isinstance(data,dict):
                            raise ValueError("يجب أن يكون محتوى الملف JSON object")
                        _patch_object_data(obj, data)
                    ok.append(pid)
                except Exception as e:
                    failed.append(f"{pid}: {str(e)[:120]}")
        if not ok:
            details = " | ".join(failed[:8])
            raise ValueError("لم ينجح استبدال أي عنصر. " + (details if details else "لم تتطابق أسماء ملفات ZIP مع PathID المحددة أو لا توجد ملفات بالصيغة المختارة."))
        raw=env.file.save(packer="original")
        out=workdir()/"ZYRON_MASS_SCOPE_MODIFIED.unity"
        out.write_bytes(raw)
        shutil.copy2(out,current_asset())
        del env; env=None; gc.collect()
        return jsonify(ok=True,success=len(ok),count=len(ok),failed=failed,download=url_for("download",filename=out.name),message=f"تم استبدال {len(ok)} عنصر.")
    except Exception as e:
        log.exception("Mass scope failed")
        return jsonify(ok=False,error=str(e)[:500]),400
    finally:
        if env is not None:
            del env
            gc.collect()

@app.post("/wall-zip")
@logged_in
def wall_zip():
    env = None
    try:
        upload = request.files.get("file")
        if not upload:
            raise ValueError("ارفع ملف ZIP للخريطة.")
        packer = request.form.get("packer", "original")
        if packer not in {"original", "lzma", "lz4", "lz4hc", "none"}:
            raise ValueError("طريقة الضغط غير صحيحة.")
        source_zip = workdir() / "wall_map_source.zip"
        upload.save(source_zip)
        with zipfile.ZipFile(source_zip, "r") as archive:
            infos = archive.infolist()
            files = [(index, info) for index, info in enumerate(infos) if not info.is_dir() and info.file_size > 0]
            if not files:
                raise ValueError("ملف ZIP لا يحتوي ملفات قابلة للمعالجة.")
            if len(infos) > 5000:
                raise ValueError("يحتوي ZIP على أكثر من 5000 عنصر.")
            if sum(info.file_size for info in infos) > 300 * 1024 * 1024:
                raise ValueError("الحجم الإجمالي لمحتويات ZIP يتجاوز 300MB على الاستضافة المجانية.")
            member_index, largest = max(files, key=lambda pair: pair[1].file_size)
            if largest.file_size > 200 * 1024 * 1024:
                raise ValueError("أكبر ملف داخل ZIP يتجاوز 200MB.")
            temp_asset = workdir() / ("wall_asset_" + secure_filename(Path(largest.filename).name))
            temp_asset.write_bytes(archive.read(largest))

        env = ArisuFxPy.load(str(temp_asset))
        matched = changed_objects = changed_values = 0
        for obj in env.objects:
            if typ(obj).casefold() != "meshcollider":
                continue
            matched += 1
            data = obj.parse_as_dict()
            if not isinstance(data, dict):
                continue
            def flip(value):
                count = 0
                if isinstance(value, dict):
                    for key, item in list(value.items()):
                        if item is False:
                            value[key] = True
                            count += 1
                        elif isinstance(item, str) and item.casefold() == "false":
                            value[key] = "true"
                            count += 1
                        else:
                            count += flip(item)
                elif isinstance(value, list):
                    for index, item in enumerate(value):
                        if item is False:
                            value[index] = True
                            count += 1
                        elif isinstance(item, str) and item.casefold() == "false":
                            value[index] = "true"
                            count += 1
                        else:
                            count += flip(item)
                return count
            count = flip(data)
            if count:
                _patch_object_data(obj, data)
                changed_objects += 1
                changed_values += count
        if matched == 0:
            raise ValueError("لم أجد MeshCollider داخل أكبر ملف في ZIP.")
        if changed_objects == 0:
            raise ValueError("لم أجد قيماً false قابلة للتغيير داخل MeshCollider.")
        modified = env.file.save(packer=packer)
        if not isinstance(modified, (bytes, bytearray)):
            raise TypeError("المكتبة لم تُرجع ملف Unity صالحاً.")
        del env
        env = None
        gc.collect()
        output = workdir() / f"{Path(upload.filename or 'map').stem}_WALL_FIXED_{packer}.zip"
        with zipfile.ZipFile(source_zip, "r") as src, zipfile.ZipFile(output, "w") as dst:
            dst.comment = src.comment
            for index, info in enumerate(src.infolist()):
                if index == member_index:
                    dst.writestr(info, bytes(modified))
                elif info.is_dir():
                    dst.writestr(info, b"")
                else:
                    with src.open(info, "r") as incoming, dst.open(info, "w") as outgoing:
                        shutil.copyfileobj(incoming, outgoing, length=1024 * 1024)
        temp_asset.unlink(missing_ok=True)
        message = f"تم تعديل أكبر ملف داخل ZIP. MeshCollider: {matched}، العناصر المعدلة: {changed_objects}، القيم المعدلة: {changed_values}، الضغط: {packer.upper()}."
        return jsonify(ok=True, message=message, download=url_for("download", filename=output.name))
    except Exception as e:
        if env is not None:
            del env
        gc.collect()
        log.exception("Wall ZIP processing failed")
        return jsonify(ok=False, error=str(e)[:500]), 400

def _decode_text_payload(raw):
    """Decode common text export encodings without treating UTF-16 as UTF-8."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    # UTF-16 files without BOM often contain many NUL bytes.
    sample = raw[:4096]
    if sample and sample.count(b"\x00") > max(2, len(sample)//10):
        for enc in ("utf-16-le", "utf-16-be"):
            try:
                return raw.decode(enc), enc
            except UnicodeDecodeError:
                pass
    for enc in ("utf-8", "cp1256", "cp1252"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            pass
    raise UnicodeDecodeError("text", raw, 0, min(1, len(raw)), "ترميز النص غير مدعوم")


def _encode_text_payload(text, encoding):
    if encoding == "utf-8-sig":
        return text.encode("utf-8-sig")
    return text.encode(encoding)


def _coerce_json_to_original_types(original, incoming):
    """Restore byte-valued Unity fields that JSON exports represent as strings."""
    if isinstance(original, (bytes, bytearray, memoryview)) and isinstance(incoming, str):
        value = incoming
        # json.dumps(..., default=str) writes bytes as Python repr, e.g. b'\x00'.
        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, (bytes, bytearray)):
                return bytes(parsed)
        except Exception:
            pass
        return value.encode("utf-8", "surrogateescape")
    if isinstance(original, dict) and isinstance(incoming, dict):
        result = dict(incoming)
        for key, value in list(result.items()):
            if key in original:
                result[key] = _coerce_json_to_original_types(original[key], value)
        return result
    if isinstance(original, (list, tuple)) and isinstance(incoming, list):
        result = list(incoming)
        for index, value in enumerate(result[:len(original)]):
            result[index] = _coerce_json_to_original_types(original[index], value)
        return result
    return incoming


def _patch_object_data(obj, data):
    """Patch a Unity object while preserving bytes fields from its original typetree."""
    if not isinstance(data, dict):
        raise ValueError("بيانات الاستبدال يجب أن تكون JSON object.")
    original = obj.parse_as_dict()
    if isinstance(original, dict):
        data = _coerce_json_to_original_types(original, data)
    obj.patch(data)


def _patch_text_asset(obj, text):
    """Patch a TextAsset using ArisuFxPy's documented parsed-class API."""
    if not isinstance(text, str):
        raise TypeError("محتوى TextAsset يجب أن يكون نصاً.")
    parsed = obj.parse_as_object()
    parsed.m_Script = text
    obj.patch(parsed)


@app.post("/text-zip")
@logged_in
def text_zip():
    """Find and replace literal text in TXT and JSON members of an uploaded ZIP."""
    try:
        f = request.files.get("file")
        search = request.form.get("search", "")
        replacement = request.form.get("replacement", "")
        if not f or not f.filename:
            raise ValueError("اختر ملف ZIP.")
        if search == "":
            raise ValueError("قيمة البحث لا يمكن أن تكون فارغة.")
        src = workdir() / "text_source.zip"
        f.save(src)
        out = workdir() / "ZYRON_TEXT_REPLACED.zip"
        changed = total = scanned = 0
        skipped = []
        with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            infos = zin.infolist()
            if len(infos) > 5000 or sum(i.file_size for i in infos) > 500 * 1024 * 1024:
                raise ValueError("ZIP أكبر من الحدود المسموحة.")
            for info in infos:
                if info.is_dir():
                    zout.writestr(info, b"")
                    continue
                suffix = Path(info.filename).suffix.lower()
                if suffix not in {".txt", ".json"}:
                    with zin.open(info, "r") as a, zout.open(info, "w") as b:
                        shutil.copyfileobj(a, b, 1024 * 1024)
                    continue
                if info.file_size > 32 * 1024 * 1024:
                    skipped.append(info.filename + ": أكبر من 32MB")
                    zout.writestr(info, zin.read(info))
                    continue
                raw = zin.read(info)
                try:
                    text, encoding = _decode_text_payload(raw)
                except Exception:
                    skipped.append(info.filename + ": تعذرت قراءة الترميز")
                    zout.writestr(info, raw)
                    continue
                scanned += 1
                count = text.count(search)
                if count:
                    updated = text.replace(search, replacement)
                    if suffix == ".json":
                        try:
                            json.loads(updated)
                        except Exception:
                            skipped.append(info.filename + ": تم تجاهله لأن الاستبدال يجعل JSON غير صالح")
                            zout.writestr(info, raw)
                            continue
                    raw = _encode_text_payload(updated, encoding)
                    changed += 1
                    total += count
                zout.writestr(info, raw)
        if not changed:
            out.unlink(missing_ok=True)
            detail = "لم يُعثر على النص المطابق داخل ملفات TXT/JSON المقروءة."
            if scanned == 0:
                detail += " لم يحتوي ZIP على ملفات TXT أو JSON قابلة للقراءة."
            if skipped:
                detail += " تفاصيل: " + " | ".join(skipped[:5])
            raise ValueError(detail)
        return jsonify(ok=True, changed_files=changed, replacements=total, scanned_files=scanned,
                       skipped=skipped, download=url_for("download", filename=out.name),
                       message=f"تم تعديل {changed} ملف من أصل {scanned} ملف نصي، بعدد {total} استبدال.")
    except zipfile.BadZipFile:
        return jsonify(ok=False, error="الملف المرفوع ليس ZIP صالحاً."), 400
    except Exception as e:
        log.exception("TXT/JSON ZIP replace failed")
        return jsonify(ok=False, error=str(e)[:600]), 400


@app.post("/text-replace-files")
@logged_in
def text_replace_files():
    try:
        files=request.files.getlist("files")
        needle=request.form.get("search","")
        replacement=request.form.get("replacement","")
        mode=request.form.get("mode","all")
        if not files or not any(f.filename for f in files): raise ValueError("اختر ملف TXT أو JSON أو ZIP.")
        if not needle: raise ValueError("أدخل النص المراد البحث عنه.")
        if mode not in {"all","first"}: raise ValueError("طريقة الاستبدال غير صحيحة.")
        out=workdir()/"ZYRON_TEXT_JSON_REPLACED.zip"
        changed_files=total=0; skipped=[]
        def transform(name, raw):
            nonlocal changed_files,total
            suffix=Path(name).suffix.lower()
            if suffix not in {".txt",".json"}: return raw
            if len(raw)>32*1024*1024: skipped.append(name+": تجاوز 32MB"); return raw
            try: text, encoding = _decode_text_payload(raw)
            except Exception: skipped.append(name+": ترميز غير مدعوم"); return raw
            count=text.count(needle)
            if not count: return raw
            if mode=="first": text=text.replace(needle,replacement,1); count=1
            else: text=text.replace(needle,replacement)
            if suffix==".json":
                try: json.loads(text)
                except Exception:
                    skipped.append(name+": تم تجاهله لأن الاستبدال سيجعل JSON غير صالح"); return raw
            changed_files+=1; total+=count
            return _encode_text_payload(text, encoding)
        with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as zout:
            for f in files:
                if not f.filename: continue
                safe=secure_filename(Path(f.filename).name) or "input.txt"
                raw=f.read()
                if safe.lower().endswith(".zip"):
                    try:
                        with zipfile.ZipFile(BytesIO(raw)) as zin:
                            infos=zin.infolist()
                            if len(infos)>5000 or sum(i.file_size for i in infos)>500*1024*1024: raise ValueError("أحد ملفات ZIP يتجاوز الحدود المسموحة.")
                            for info in infos:
                                if info.is_dir(): zout.writestr(info,b""); continue
                                data=zin.read(info)
                                data=transform(info.filename,data)
                                zout.writestr(info,data)
                    except zipfile.BadZipFile: raise ValueError(f"الملف {safe} ليس ZIP صالحاً.")
                else:
                    zout.writestr(safe,transform(safe,raw))
        if not changed_files:
            out.unlink(missing_ok=True)
            raise ValueError("لم يتم العثور على تطابق صالح داخل ملفات TXT/JSON. "+(" | ".join(skipped[:5]) if skipped else ""))
        return jsonify(ok=True,changed_files=changed_files,replacements=total,skipped=skipped,download=url_for("download",filename=out.name))
    except Exception as e:
        log.exception("TXT/JSON search replace failed")
        return jsonify(ok=False,error=str(e)[:600]),400

@app.post("/script-tool")
@logged_in
def script_tool():
    env = None
    try:
        action = request.form.get("action")
        env = ArisuFxPy.load(str(current_asset()))
        changed = 0
        matched = 0
        if action == "mesh":
            def flip(value):
                count = 0
                if isinstance(value, dict):
                    for key, item in list(value.items()):
                        if item is False:
                            value[key] = True
                            count += 1
                        elif isinstance(item, str) and item.casefold() == "false":
                            value[key] = "true"
                            count += 1
                        else:
                            count += flip(item)
                elif isinstance(value, list):
                    for index, item in enumerate(value):
                        if item is False:
                            value[index] = True
                            count += 1
                        elif isinstance(item, str) and item.casefold() == "false":
                            value[index] = "true"
                            count += 1
                        else:
                            count += flip(item)
                return count

            changed_objects = 0
            for obj in env.objects:
                if typ(obj).casefold() != "meshcollider":
                    continue
                matched += 1
                data = obj.parse_as_dict()
                if not isinstance(data, dict):
                    continue
                count = flip(data)
                if count:
                    _patch_object_data(obj, data)
                    changed += count
                    changed_objects += 1
            if matched == 0:
                raise ValueError("لم أجد أي عنصر Type: MeshCollider في ملف Unity.")
            if changed_objects == 0:
                raise ValueError("لم أجد قيماً false قابلة للتغيير داخل عناصر MeshCollider.")
            suffix = "MESHCOLLIDER_TEST"
        elif action == "avatar":
            maps = {
                -9165109095992080675: {
                    "bone_Head": "bone_Neck", "bone_Hips_Dummy": "bone_Head",
                    "bone_Spine": "bone_Head", "bone_Spine1": "bone_Head",
                },
                2680591970127643204: {
                    "bone_Head": "bone_Neck", "bone_Spine": "bone_Head",
                    "bone_Spine1": "bone_Head",
                },
            }
            objmap = {int(obj.path_id): obj for obj in env.objects}
            for pid, mapping in maps.items():
                obj = objmap.get(pid)
                if obj is None:
                    raise ValueError(f"PathID المطلوب غير موجود: {pid}")
                data = obj.parse_as_dict()
                if not isinstance(data, dict):
                    raise ValueError(f"تعذّرت قراءة بيانات PathID: {pid}")
                keys = sorted(mapping, key=len, reverse=True)
                pattern = re.compile("|".join(re.escape(key) for key in keys))
                counts = {key: 0 for key in keys}
                def walk(value):
                    if isinstance(value, dict):
                        for key, child in list(value.items()):
                            value[key] = walk(child)
                        return value
                    if isinstance(value, list):
                        for index, child in enumerate(value):
                            value[index] = walk(child)
                        return value
                    if isinstance(value, tuple):
                        return tuple(walk(child) for child in value)
                    if isinstance(value, str):
                        def replace_match(match):
                            old = match.group(0)
                            counts[old] += 1
                            return mapping[old]
                        return pattern.sub(replace_match, value)
                    return value
                data = walk(data)
                found = sum(counts.values())
                if found == 0:
                    raise ValueError(f"لم أجد أسماء العظام المطلوبة داخل PathID: {pid}")
                _patch_object_data(obj, data)
                changed += found
            suffix = "AVATAR_HEADSHOT"
        else:
            raise ValueError("الأداة غير معروفة.")

        raw = env.file.save(packer="original")
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError("المكتبة لم تُرجع ملف Unity صالحاً.")
        out = workdir() / f"ZYRON_{suffix}.unity"
        out.write_bytes(raw)
        shutil.copy2(out, current_asset())
        del env
        gc.collect()
        return jsonify(ok=True, message=f"اكتملت الأداة. عدد التغييرات: {changed}.", download=url_for("download", filename=out.name))
    except Exception as e:
        if env is not None:
            del env
        gc.collect()
        log.exception("Script tool failed")
        return jsonify(ok=False, error=str(e)[:450]), 400

@app.get("/download/<path:filename>")
@logged_in
def download(filename):
    p=(workdir()/secure_filename(filename)).resolve()
    if p.parent!=workdir().resolve() or not p.is_file(): abort(404)
    return send_file(p,as_attachment=True,download_name=p.name)

@app.errorhandler(413)
def too_large(_): return jsonify(ok=False,error="حجم الملف أكبر من الحد المسموح."),413

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT","10000")))
