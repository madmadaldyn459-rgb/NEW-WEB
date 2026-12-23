import os, re, json, zipfile, shutil, secrets, logging, gc
from pathlib import Path
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify, send_file, abort
from werkzeug.utils import secure_filename
import ArisuFxPy

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", "/tmp/zyron_uabe_workspaces"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD = int(os.environ.get("MAX_UPLOAD_MB", "100")) * 1024 * 1024
MAX_BATCH_IDS = 100
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("zyron-web")

LOGIN_HTML = '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZYRON UABE</title><style>*{box-sizing:border-box}body{margin:0;background:#090d19;color:#edf1ff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}header{height:72px;border-bottom:1px solid #202a43;background:#0d1324;display:flex;align-items:center;justify-content:space-between;padding:0 max(18px,calc((100% - 1100px)/2))}.brand{display:flex;align-items:center;gap:12px}.brand-mark,.logo{display:grid;place-items:center;background:linear-gradient(135deg,#8657ff,#3c9cff);font-weight:900;border-radius:14px;width:42px;height:42px;font-size:22px}.brand small{display:block;color:#8390b0;font-size:9px;letter-spacing:2px}.wrap{max-width:1100px;margin:30px auto;padding:0 16px}.hero{display:flex;align-items:center;justify-content:space-between;gap:15px;margin:30px 0}.eyebrow{color:#a58aff;font-size:11px;letter-spacing:2px;font-weight:800}.hero h1{font-size:clamp(26px,5vw,40px);margin:4px 0}.muted{color:#8e9ab7;font-size:13px}.status{border:1px solid #244c47;color:#73e4c3;background:#102a2a;padding:9px 13px;border-radius:30px;font-size:12px;white-space:nowrap}.status i{display:inline-block;width:7px;height:7px;background:#55ddb0;border-radius:50%;margin-left:6px}.panel,.tool,.login-card{background:#10182b;border:1px solid #202d49;border-radius:18px;padding:20px}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:12px}.panel h2,.tool h3{margin:0 0 8px}.upload-btn,button{background:#273654;color:#fff;border:1px solid #3b4d70;border-radius:10px;padding:11px 15px;font-weight:700;cursor:pointer;font-size:13px}.upload-btn,.primary{background:linear-gradient(120deg,#7652ee,#387fe9);border:0}.notice{margin-top:16px;padding:12px;background:#0b1221;border-radius:10px;color:#aab6d2;font-size:12px}.tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:18px}.tool span{color:#9c83ff;font-size:11px;font-weight:800}.tool h3{margin-top:10px}.tool p{font-size:12px;color:#8e9ab7;min-height:35px}input,select{width:100%;background:#090f1e;border:1px solid #293957;color:#edf1ff;border-radius:9px;padding:11px;margin:5px 0;font:inherit;font-size:13px}input[type=file]{font-size:11px}.tool button{width:100%;margin-top:8px}.ghost{background:transparent}.objects{max-height:260px;overflow:auto;margin-top:10px}.obj{padding:9px;border-bottom:1px solid #24304a;font-size:11px;overflow-wrap:anywhere}.obj b{color:#b7a4ff}.message{margin:18px 0;padding:12px;border-radius:10px;background:#10182b;color:#b9c8e9;font-size:13px;white-space:pre-wrap}.error{background:#3a1824;color:#ffb7c3;padding:10px;border-radius:9px;margin:12px 0}.login-body{min-height:100vh;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at top,#1b2350,#090d19 60%)}.login-card{width:min(100%,390px);text-align:center;padding:32px}.logo{width:64px;height:64px;margin:0 auto 18px;font-size:30px}.login-card h1{margin:5px}.login-card label{display:block;text-align:right;margin-top:20px;font-size:12px;color:#aeb9d4}.wide{width:100%;margin:14px 0}.login-card small,footer{color:#63708f;font-size:10px}footer{text-align:center;padding:30px}@media(max-width:650px){.tools{grid-template-columns:1fr}.hero{align-items:flex-start;flex-direction:column}.panel-head{align-items:flex-start;flex-direction:column}.upload-btn{width:100%;text-align:center}}</style></head><body class="login-body"><main class="login-card"><div class="logo">Z</div><p class="eyebrow">ZYRON UABE WEB</p><h1>مرحباً بك</h1><p class="muted">أدخل كلمة المرور للانتقال إلى مساحة العمل.</p>{% if error %}<div class="error">{{error}}</div>{% endif %}<form method="post" action="/login"><label>كلمة المرور</label><input name="password" type="password" placeholder="أدخل كلمة المرور" required autofocus><button class="primary wide">دخول آمن</button></form><small>© ZYRON OFC</small></main></body></html>'
INDEX_HTML = '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZYRON UABE WEB</title><style>*{box-sizing:border-box}body{margin:0;background:#090d19;color:#edf1ff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}header{height:72px;border-bottom:1px solid #202a43;background:#0d1324;display:flex;align-items:center;justify-content:space-between;padding:0 max(18px,calc((100% - 1100px)/2))}.brand{display:flex;align-items:center;gap:12px}.brand-mark,.logo{display:grid;place-items:center;background:linear-gradient(135deg,#8657ff,#3c9cff);font-weight:900;border-radius:14px;width:42px;height:42px;font-size:22px}.brand small{display:block;color:#8390b0;font-size:9px;letter-spacing:2px}.wrap{max-width:1100px;margin:30px auto;padding:0 16px}.hero{display:flex;align-items:center;justify-content:space-between;gap:15px;margin:30px 0}.eyebrow{color:#a58aff;font-size:11px;letter-spacing:2px;font-weight:800}.hero h1{font-size:clamp(26px,5vw,40px);margin:4px 0}.muted{color:#8e9ab7;font-size:13px}.status{border:1px solid #244c47;color:#73e4c3;background:#102a2a;padding:9px 13px;border-radius:30px;font-size:12px;white-space:nowrap}.status i{display:inline-block;width:7px;height:7px;background:#55ddb0;border-radius:50%;margin-left:6px}.panel,.tool,.login-card{background:#10182b;border:1px solid #202d49;border-radius:18px;padding:20px}.panel-head{display:flex;justify-content:space-between;align-items:center;gap:12px}.panel h2,.tool h3{margin:0 0 8px}.upload-btn,button{background:#273654;color:#fff;border:1px solid #3b4d70;border-radius:10px;padding:11px 15px;font-weight:700;cursor:pointer;font-size:13px}.upload-btn,.primary{background:linear-gradient(120deg,#7652ee,#387fe9);border:0}.notice{margin-top:16px;padding:12px;background:#0b1221;border-radius:10px;color:#aab6d2;font-size:12px}.tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:18px}.tool span{color:#9c83ff;font-size:11px;font-weight:800}.tool h3{margin-top:10px}.tool p{font-size:12px;color:#8e9ab7;min-height:35px}input,select{width:100%;background:#090f1e;border:1px solid #293957;color:#edf1ff;border-radius:9px;padding:11px;margin:5px 0;font:inherit;font-size:13px}input[type=file]{font-size:11px}.tool button{width:100%;margin-top:8px}.ghost{background:transparent}.objects{max-height:260px;overflow:auto;margin-top:10px}.obj{padding:9px;border-bottom:1px solid #24304a;font-size:11px;overflow-wrap:anywhere}.obj b{color:#b7a4ff}.message{margin:18px 0;padding:12px;border-radius:10px;background:#10182b;color:#b9c8e9;font-size:13px;white-space:pre-wrap}.error{background:#3a1824;color:#ffb7c3;padding:10px;border-radius:9px;margin:12px 0}.login-body{min-height:100vh;display:grid;place-items:center;padding:18px;background:radial-gradient(ellipse at top,#1b2350,#090d19 60%)}.login-card{width:min(100%,390px);text-align:center;padding:32px}.logo{width:64px;height:64px;margin:0 auto 18px;font-size:30px}.login-card h1{margin:5px}.login-card label{display:block;text-align:right;margin-top:20px;font-size:12px;color:#aeb9d4}.wide{width:100%;margin:14px 0}.login-card small,footer{color:#63708f;font-size:10px}footer{text-align:center;padding:30px}@media(max-width:650px){.tools{grid-template-columns:1fr}.hero{align-items:flex-start;flex-direction:column}.panel-head{align-items:flex-start;flex-direction:column}.upload-btn{width:100%;text-align:center}}</style></head><body><header><div class="brand"><div class="brand-mark">Z</div><div><b>ZYRON UABE</b><small>UNITY ASSET WORKSPACE</small></div></div><form method="post" action="/logout"><button class="ghost">خروج</button></form></header><main class="wrap"><section class="hero"><div><p class="eyebrow">WEB EDITION</p><h1>مساحة عمل Unity</h1><p class="muted">ارفع ملف Unity ثم اختر الأداة التي تريد استخدامها.</p></div><div class="status"><i></i> جاهز للعمل</div></section><section class="panel"><div class="panel-head"><div><h2>ملف العمل</h2><p class="muted" id="fileInfo">{{filename}}</p></div><label class="upload-btn">اختيار ملف Unity<input id="unityFile" type="file" hidden></label></div><div id="uploadStatus" class="notice">ارفع ملفاً للبدء. لا تغلق الصفحة أثناء المعالجة.</div></section><section class="tools"><article class="tool"><span>01</span><h3>قائمة PathID</h3><p>عرض PathID و Type و Name والبحث بينها.</p><input id="search" placeholder="بحث بالاسم أو النوع أو PathID"><button onclick="loadObjects()">عرض العناصر</button><div id="objects" class="objects"></div></article><article class="tool"><span>02</span><h3>استخراج TXT / JSON</h3><p>استخراج عنصر واحد أو عدة عناصر في ZIP.</p><input id="extractIds" placeholder="PathID — افصل بينها بفواصل"><select id="extractFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><button onclick="extractFiles()">استخراج الملفات</button></article><article class="tool"><span>03</span><h3>استبدال TXT / JSON</h3><p>استبدال عنصر واحد أو مجموعة باستخدام ملف واحد.</p><input id="replaceIds" placeholder="PathID — افصل بينها بفواصل"><select id="replaceFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><input id="replaceFile" type="file" accept=".txt,.json"><button onclick="replaceFiles()">تطبيق الاستبدال</button></article><article class="tool"><span>04</span><h3>استبدال جماعي ZIP</h3><p>يقرأ PathID من أسماء ملفات TXT/JSON داخل ZIP.</p><input id="massIds" placeholder="PathID المحددة"><select id="massFormat"><option value="txt">TXT</option><option value="json">JSON</option></select><input id="massFile" type="file" accept=".zip"><button onclick="replaceZip()">استبدال من ZIP</button></article><article class="tool"><span>05</span><h3>استخراج صور PNG</h3><p>استخراج كل الصور أو تحديدها عبر PathID أو Type أو Name.</p><select id="pngMode"><option value="all">كل الصور</option><option value="pathid">PathID</option><option value="type">Type</option><option value="name">Name</option></select><input id="pngValue" placeholder="قيمة التحديد (اتركها فارغة لاستخراج الكل)"><button onclick="pngExport()">استخراج PNG إلى ZIP</button></article><article class="tool"><span>06</span><h3>ضغط وحفظ</h3><p>إعادة حفظ ملف Unity بطريقة الضغط المطلوبة.</p><select id="packer"><option>original</option><option>lzma</option><option>lz4</option><option>lz4hc</option><option>none</option></select><button onclick="packFile()">إنشاء الملف النهائي</button></article></section><div id="message" class="message"></div><footer>ZYRON UABE WEB · © ZYRON OFC</footer></main><script>const $=id=>document.getElementById(id);function msg(t,err=false){$("message").textContent=t;$("message").style.color=err?"#ff9eae":"#b9c8e9"}async function api(url,opts={}){let r=await fetch(url,opts);let d=await r.json();if(!r.ok||!d.ok)throw Error(d.error||"حدث خطأ.");return d}async function upload(){let f=$("unityFile").files[0];if(!f)return;let fd=new FormData();fd.append("file",f);$("uploadStatus").textContent="جارٍ رفع وفحص الملف...";try{let d=await api("/upload",{method:"POST",body:fd});$("fileInfo").textContent=d.filename+" · "+d.count+" عنصر";$("uploadStatus").textContent="تم تحميل الملف بنجاح. عدد العناصر: "+d.count;msg("تم تجهيز ملف العمل.");}catch(e){$("uploadStatus").textContent=e.message;msg(e.message,true)}}$("unityFile").addEventListener("change",upload);async function loadObjects(){try{let d=await api("/objects?q="+encodeURIComponent($("search").value));$("objects").innerHTML=d.items.map(x=>`<div class="obj"><b>${x.path_id}</b> · ${esc(x.type)} · ${esc(x.name)}</div>`).join("")||"لا توجد نتائج";msg("عدد النتائج: "+d.total+(d.total>5000?" — عُرض أول 5000":""));}catch(e){msg(e.message,true)}}function esc(s){return String(s).replace(/[&<>"\']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;","\'":"&#39;"}[c]))}async function downloadResult(d){if(d.download)location.href=d.download;msg("اكتملت العملية. بدأ تنزيل الملف.");}async function extractFiles(){try{let d=await api("/extract",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ids:$("extractIds").value,format:$("extractFormat").value})});msg("تم استخراج "+d.count+" ملف.");downloadResult(d)}catch(e){msg(e.message,true)}}async function replaceFiles(){try{let f=$("replaceFile").files[0];if(!f)throw Error("اختر ملف التعديل.");let fd=new FormData();fd.append("file",f);fd.append("ids",$("replaceIds").value);fd.append("format",$("replaceFormat").value);let d=await api("/replace",{method:"POST",body:fd});msg("نجح استبدال "+d.success+" عنصر.\\n"+(d.failed||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function replaceZip(){try{let f=$("massFile").files[0];if(!f)throw Error("اختر ZIP.");let fd=new FormData();fd.append("file",f);fd.append("ids",$("massIds").value);fd.append("format",$("massFormat").value);let d=await api("/replace-zip",{method:"POST",body:fd});msg("نجح استبدال "+d.success+" عنصر.\\n"+(d.failed||[]).join("\\n"));downloadResult(d)}catch(e){msg(e.message,true)}}async function pngExport(){try{let d=await api("/png-export",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({selector:$("pngMode").value,value:$("pngValue").value})});msg("تم استخراج "+d.count+" صورة PNG.");downloadResult(d)}catch(e){msg(e.message,true)}}async function packFile(){try{let fd=new FormData();fd.append("packer",$("packer").value);let d=await api("/pack",{method:"POST",body:fd});msg("تم إنشاء الملف النهائي.");downloadResult(d)}catch(e){msg(e.message,true)}}</script></body></html>'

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
        ids=parse_ids(request.form.get("ids",""))
        f=request.files.get("file")
        if not f: raise ValueError("اختر ملف TXT أو JSON.")
        incoming=workdir()/("incoming_"+secure_filename(f.filename))
        f.save(incoming)
        env=ArisuFxPy.load(str(source))
        objmap={int(o.path_id):o for o in env.objects}
        text=incoming.read_text(encoding="utf-8")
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
                    asset=obj.parse_as_object(); asset.m_Script=text; asset.save()
                else:
                    data=parsed
                    if fmt=="txt":
                        data=json.loads(text)
                        if not isinstance(data,dict): raise ValueError("TXT لهذا النوع يجب أن يحتوي JSON object.")
                    obj.patch(json.loads(json.dumps(data)))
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
                    obj=objmap[pid]; content=tmp.read_text(encoding="utf-8")
                    if fmt=="txt" and typ(obj)=="TextAsset":
                        a=obj.parse_as_object(); a.m_Script=content; a.save()
                    else:
                        d=json.loads(content)
                        if not isinstance(d,dict): raise ValueError("يجب أن يكون JSON object")
                        obj.patch(d)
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
