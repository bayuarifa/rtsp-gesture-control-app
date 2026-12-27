import html, json, math, os, queue, re, secrets, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

STOP = threading.Event()
FRESH = 1.5
EVENT = 'rtsp_gesture_detected'
LABELS = set('Open_Palm Closed_Fist Thumb_Up Thumb_Down Victory Pointing_Up ILoveYou'.split())
MODELS = Path(__file__).with_name('models')


def url(row):
    parts = urlsplit(row['rtsp_url'].strip())
    if parts.scheme != 'rtsp' or not parts.hostname or parts.username is not None or parts.fragment:
        raise ValueError('Invalid RTSP URL')
    _ = parts.port
    user, pw = row.get('username') or '', row.get('password') or ''
    if bool(user) != bool(pw): raise ValueError('Enter username and password together')
    auth = f'{quote(user,safe="")}:{quote(pw,safe="")}@' if user else ''
    return urlunsplit(parts._replace(netloc=auth+parts.netloc))


def cameras_from(rows):
    result = {}
    for row in rows:
        if not row.get('enabled',True): continue
        cid = row['id']
        if not re.fullmatch(r'[a-z0-9_]{1,40}',cid) or cid in result:
            raise ValueError('Camera IDs must be unique: a-z, 0-9, _ (1-40)')
        try: url(row)
        except (TypeError,KeyError,ValueError): raise ValueError(f'Invalid RTSP settings for {cid}') from None
        result[cid] = row
    return result


class Gate:
    def __init__(self,frames,cooldown):
        self.frames,self.cooldown,self.sent = frames,cooldown,{}
        self.reset()

    def reset(self):
        self.pose,self.count,self.latched,self.empty,self.last = None,0,None,None,None

    def accept(self,pose,allowed,now):
        if self.last is not None and now-self.last>FRESH: self.reset()
        self.last = now
        if pose is None:
            self.pose,self.count = None,0
            if self.empty is None: self.empty = now
            if now-self.empty>=.7: self.latched = None
            return False
        self.empty = None
        if not allowed:
            self.pose,self.count = None,0
            return False
        if pose!=self.pose: self.pose,self.count = pose,0
        self.count += 1
        if self.count<self.frames or self.latched==pose or now-self.sent.get(pose,-math.inf)<self.cooldown:
            return False
        self.latched,self.sent[pose] = pose,now
        return True


def permitted(required,score): return not required or (score is not None and score>=.60)


def event_data(row,pose): return dict(camera_id=row['id'],room=row.get('room') or row['id'],gesture=pose)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None


def publish(data):
    token = os.environ['SUPERVISOR_TOKEN']
    request = Request(f'http://supervisor/core/api/events/{EVENT}',method='POST',data=json.dumps(data).encode(),headers={'Authorization':f'Bearer {token}','Content-Type':'application/json'})
    with build_opener(ProxyHandler({}),NoRedirect()).open(request,timeout=4) as response:
        return response.status


class Feed(threading.Thread):
    def __init__(self,cv,row):
        super().__init__(daemon=True)
        self.cv,self.cid,self.url = cv,row['id'],url(row)
        self.lock,self.latest,self.sequence = threading.Lock(),(None,0,0),0

    def snapshot(self):
        with self.lock: return self.latest

    def run(self):
        cv = self.cv
        while not STOP.is_set():
            cap = None
            try:
                cap = cv.VideoCapture(self.url,cv.CAP_FFMPEG,[cv.CAP_PROP_OPEN_TIMEOUT_MSEC,6000,cv.CAP_PROP_READ_TIMEOUT_MSEC,4000])
                if not cap.isOpened(): raise RuntimeError('open')
                first = True
                while not STOP.is_set():
                    ok,frame = cap.read()
                    if not ok or frame is None or not frame.size: raise RuntimeError('read')
                    with self.lock:
                        self.sequence += 1
                        self.latest = (frame,time.monotonic(),self.sequence)
                    if first:
                        print(f'[{self.cid}] FIRST_FRAME')
                        first = False
            except Exception as exc: print(f'[{self.cid}] RTSP_RECONNECT {type(exc).__name__}')
            finally:
                with self.lock: self.latest = (None,0,self.sequence)
                if cap is not None: cap.release()
            STOP.wait(2)


def resize(cv,frame,width):
    h,w = frame.shape[:2]
    return frame if w<=width else cv.resize(frame,(width,max(1,round(h*width/w))),interpolation=cv.INTER_AREA)


class Models:
    def __init__(self,cv,np,mp):
        self.cv,self.np,self.mp = cv,np,mp
        self.lock = threading.Lock()
        self.detect = cv.FaceDetectorYN.create(str(MODELS/'yunet.onnx'),'',(320,320),.85)
        self.face = cv.FaceRecognizerSF.create(str(MODELS/'sface.onnx'),'')
        vision = mp.tasks.vision
        self.hand = vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(MODELS/'gesture.task')),running_mode=vision.RunningMode.IMAGE,num_hands=1))

    def feature(self,frame,min_px):
        with self.lock:
            frame = resize(self.cv,frame,1920)
            h,w = frame.shape[:2]
            self.detect.setInputSize((w,h))
            _,faces = self.detect.detect(frame)
            if faces is None or len(faces)!=1 or min(faces[0][2:4])<min_px: return None
            aligned = self.face.alignCrop(frame,faces[0])
            vector = self.face.feature(aligned).ravel().astype('float32')
            n = self.np.linalg.norm(vector)
            return vector/n if self.np.isfinite(n) and n>0 else None

    def gesture(self,frame,confidence):
        rgb = self.cv.cvtColor(resize(self.cv,frame,768),self.cv.COLOR_BGR2RGB)
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=rgb)
        hands = self.hand.recognize(image).gestures
        if not hands or not hands[0]: return None
        top = hands[0][0]
        return top.category_name if top.category_name in LABELS and top.score>=confidence else None


class Profile:
    def __init__(self,models,feeds,path):
        self.models,self.feeds,self.path = models,feeds,path
        self.lock = threading.Lock()
        self.active,self.refs,self.msg,self.generation = False,None,'Belum ada wajah terdaftar.',0
        if path.exists():
            try:
                refs = models.np.load(path,allow_pickle=False)
                if refs.shape!=(5,128) or not models.np.isfinite(refs).all(): raise ValueError()
                self.refs,self.msg = refs,'Wajah sudah terdaftar.'
            except (ValueError,OSError): self.msg = 'Profil tidak bisa dibaca. Daftarkan ulang.'

    def status(self):
        with self.lock: return self.active,self.refs,self.msg,self.generation

    def start(self,cid):
        with self.lock:
            if self.active or cid not in self.feeds: return False
            self.active,self.msg = True,'Hadapkan wajah ke kamera.'
            self.generation += 1
        threading.Thread(target=self.enroll,args=(cid,),daemon=True).start()
        return True

    def enroll(self,cid):
        msg = 'Gagal mengambil 5 sampel. Dekatkan wajah. Pastikan hanya satu wajah terlihat.'
        try:
            if STOP.wait(3): return
            camera = self.feeds[cid]
            end,seen,refs = time.monotonic()+12,camera.snapshot()[2],[]
            while len(refs)<5 and time.monotonic()<end and not STOP.is_set():
                frame,stamp,seq = camera.snapshot()
                if frame is not None and seq!=seen and time.monotonic()-stamp<FRESH:
                    seen = seq
                    vec = self.models.feature(frame,80)
                    if vec is not None and (not refs or float(vec@refs[0])>=.65):
                        refs.append(vec)
                        with self.lock: self.msg = f'Sampel: {len(refs)}/5'
                STOP.wait(.65)
            if len(refs)==5 and not STOP.is_set():
                refs = self.models.np.stack(refs)
                tmp = self.path.with_suffix('.tmp')
                fd = os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
                with os.fdopen(fd,'wb') as handle: self.models.np.save(handle,refs,allow_pickle=False)
                os.replace(tmp,self.path)
                with self.lock: self.refs = refs
                msg = 'Wajah berhasil didaftarkan. Aktifkan require_face pada kamera pilihan.'
        except Exception as exc: print(f'FACE_ENROLL_ERROR {type(exc).__name__}')
        finally:
            with self.lock: self.active,self.msg = False,msg

    def delete(self):
        with self.lock:
            if self.active: return False
            self.path.unlink(missing_ok=True)
            self.path.with_suffix('.tmp').unlink(missing_ok=True)
            self.refs,self.msg = None,'Data wajah dihapus.'
            self.generation += 1
            return True

    def score(self,frame,refs):
        vec = self.models.feature(frame,30)
        return None if vec is None else sorted(float(v) for v in refs@vec)[-2]


def serve(profile,rows):
    token = secrets.token_urlsafe(32)
    class UI(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def guard(self):
            if self.client_address[0]=='172.30.32.2': return True
            self.send_error(403)
            return False
        def do_GET(self):
            if not self.guard(): return
            active,refs,msg,_ = profile.status()
            opts = ''.join(f'<option value="{cid}">{html.escape(row.get("room") or cid)} ({cid})</option>' for cid,row in rows.items())
            disabled = ' disabled' if active or not opts else ''
            delete = ' disabled' if active or refs is None else ''
            refresh = '<meta http-equiv="refresh" content="2">' if active else ''
            field = f'<input type="hidden" name="token" value="{token}">'
            page = f'''<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{refresh}<title>Daftarkan wajah</title></head>
<body style="font:1rem system-ui;color-scheme:light dark;margin:1.5rem;max-width:42rem"><h1>Daftarkan wajah</h1><p role="status">{html.escape(msg)}</p>
<p>Pilih kamera, klik tombol, lalu dekatkan wajah. Pastikan hanya wajah Anda yang terlihat. Pendaftaran baru mengganti profil sebelumnya. Foto tidak disimpan.</p>
<form method="post">{field}<label for="cid">Kamera</label> <select id="cid" name="cid"{disabled}>{opts}</select> <button name="op" value="enroll"{disabled}>Daftarkan wajah</button></form>
<hr><form method="post">{field}<label><input type="checkbox" name="confirm" value="yes" required{delete}> Konfirmasi penghapusan profil</label> <button name="op" value="delete"{delete}>Hapus data wajah</button></form></body></html>'''.encode()
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            self.send_header('Content-Length',str(len(page)))
            self.end_headers()
            self.wfile.write(page)
        def do_POST(self):
            if not self.guard(): return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0<size<=2048: raise ValueError()
                self.connection.settimeout(5)
                data = parse_qs(self.rfile.read(size).decode(),max_num_fields=8)
            except (OSError,ValueError): self.send_error(400); return
            if not secrets.compare_digest(data.get('token',[''])[0].encode(),token.encode()): self.send_error(403); return
            op = data.get('op',[''])[0]
            if op=='enroll' and profile.start(data.get('cid',[''])[0]): pass
            elif op=='delete' and data.get('confirm')==['yes'] and profile.delete(): pass
            else: self.send_error(409); return
            self.send_response(303)
            self.send_header('Location','./')
            self.end_headers()
    server = ThreadingHTTPServer(('0.0.0.0',8099),UI)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


def transmit(outbox,profile):
    while not STOP.is_set():
        try: stamp,generation,data = outbox.get(timeout=.25)
        except queue.Empty: continue
        active,_,_,current = profile.status()
        if active or generation!=current or time.monotonic()-stamp>FRESH: continue
        cid = data['camera_id']
        try: print(f'[{cid}] EVENT {data["gesture"]}: HTTP {publish(data)}')
        except HTTPError as exc: print(f'[{cid}] EVENT_FAILED HTTP {exc.code}')
        except Exception as exc: print(f'[{cid}] EVENT_FAILED {type(exc).__name__}')


def run(smoke=False):
    import cv2 as cv
    import mediapipe as mp
    import numpy as np
    cv.setNumThreads(1)
    models = Models(cv,np,mp)
    if smoke:
        blank = np.zeros((320,320,3),dtype=np.uint8)
        assert cv.videoio_registry.hasBackend(cv.CAP_FFMPEG)
        assert models.gesture(blank,.5) is None and models.feature(blank,30) is None
        assert models.face.feature(np.zeros((112,112,3),dtype=np.uint8)).size==128
        models.hand.close()
        return
    for signum in (signal.SIGTERM,signal.SIGINT): signal.signal(signum,lambda *_:STOP.set())
    opts = json.loads(Path('/data/options.json').read_text())
    mode = opts.get('mode','monitor')
    rows = cameras_from(opts.get('cameras',[]))
    feeds = {cid:Feed(cv,row) for cid,row in rows.items()}
    profile = Profile(models,feeds,Path('/data/face_profile.npy'))
    server = serve(profile,rows)
    outbox = queue.Queue(maxsize=32)
    threading.Thread(target=transmit,args=(outbox,profile),daemon=True).start()
    for feed in feeds.values(): feed.start()
    gates = {cid:Gate(opts.get('confirm_frames',1),opts.get('cooldown_seconds',2)) for cid in rows}
    shown,seen,next_at = {},{},{}
    print(f'RTSP Gesture Control 1.0 | {mode} | {len(feeds)} feed(s)')
    if not feeds: print('Tambahkan kamera via Configuration, lalu restart app.')
    try:
        while not STOP.is_set():
            for cid,feed in feeds.items():
                now = time.monotonic()
                if now<next_at.get(cid,0): continue
                frame,stamp,seq = feed.snapshot()
                if frame is None or now-stamp>FRESH: gates[cid].reset(); continue
                if seq==seen.get(cid): continue
                seen[cid],next_at[cid] = seq,now+1/opts.get('fps_per_camera',5)
                active,refs,_,generation = profile.status()
                if active: gates[cid].reset(); continue
                try:
                    pose = models.gesture(frame,opts.get('confidence',.5))
                    required = rows[cid].get('require_face',False)
                    score = profile.score(frame,refs) if required and pose and refs is not None else None
                    allowed = permitted(required,score)
                    flag = (' | FACE VERIFIED' if allowed else ' | FACE BLOCKED') if required and pose else ''
                    if shown.get(cid)!=(pose,flag):
                        shown[cid] = (pose,flag)
                        print(f'[{cid}] GESTURE {pose or "None"}{flag}')
                    if gates[cid].accept(pose,allowed,now) and mode=='event' and time.monotonic()-stamp<FRESH:
                        try: outbox.put_nowait((stamp,generation,event_data(rows[cid],pose)))
                        except queue.Full: print(f'[{cid}] EVENT_QUEUE_FULL')
                except Exception as exc:
                    gates[cid].reset()
                    print(f'[{cid}] PROCESS_ERROR {type(exc).__name__}')
            STOP.wait(.025)
    finally:
        STOP.set()
        server.shutdown()
        server.server_close()
        models.hand.close()


if __name__=='__main__': run('--smoke-test' in sys.argv)
