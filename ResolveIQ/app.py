"""ResolveIQ: dependency-free local helpdesk REST API."""
import json, os, sqlite3, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('RESOLVEIQ_DB',ROOT/'data'/'helpdesk.db'))
PRIORITIES={'Critical':4,'High':12,'Medium':24,'Low':72}
STATUSES=['Open','In progress','Resolved']
CATEGORIES=['Network','Access','Hardware','Software','Other']
def now(): return datetime.now(timezone.utc).replace(microsecond=0)
def stamp(d): return d.isoformat()
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def classify(text):
    text=text.lower()
    for category,words in [('Network',['wifi','wi-fi','internet','vpn','network']),('Access',['password','login','account','access','mfa']),('Hardware',['printer','laptop','keyboard','monitor','battery']),('Software',['app','software','crash','excel','install'])]:
        if any(w in text for w in words): return category
    return 'Other'
def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, requester TEXT NOT NULL, category TEXT NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL, assignee TEXT NOT NULL, created_at TEXT NOT NULL, due_at TEXT NOT NULL, resolved_at TEXT); CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE, message TEXT NOT NULL, created_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);''')
        if not c.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone():
            examples=[('VPN connection keeps dropping','Network','High','In progress','Ananya',-18),('Unable to reset password','Access','Medium','Open','Ravi',-3),('Laptop battery draining quickly','Hardware','Low','Open','Unassigned',-8),('Payroll application crashes','Software','Critical','In progress','Ananya',-2),('Printer offline on floor 2','Hardware','Medium','Resolved','Ravi',-30),('New employee access request','Access','Low','Resolved','Meera',-20),('Office Wi-Fi unavailable','Network','Critical','Open','Meera',-6),('Excel add-in installation','Software','Medium','Resolved','Ravi',-12)]
            for i,(title,cat,p,s,a,h) in enumerate(examples):
                created=now()+timedelta(hours=h); due=created+timedelta(hours=PRIORITIES[p]); resolved=stamp(created+timedelta(hours=2)) if s=='Resolved' else None
                cur=c.execute('INSERT INTO tickets(title,description,requester,category,priority,status,assignee,created_at,due_at,resolved_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(title,'Sample support request for demonstration.', ['Finance','Operations','Engineering'][i%3],cat,p,s,a,stamp(created),stamp(due),resolved)); c.execute('INSERT INTO activity(ticket_id,message,created_at) VALUES(?,?,?)',(cur.lastrowid,'Ticket created',stamp(created)))
            c.execute("INSERT INTO meta VALUES('seeded')")
def serialize(row):
    d=dict(row); end=d['resolved_at'] or stamp(now()); d['breached']=end>d['due_at']; return d
def all_tickets():
    with connect() as c: return [serialize(r) for r in c.execute('SELECT * FROM tickets ORDER BY id DESC')]
def stats(tickets):
    closed=[t for t in tickets if t['status']=='Resolved']; active=[t for t in tickets if t['status']!='Resolved']; return {'total':len(tickets),'active':len(active),'breached':sum(t['breached'] for t in active),'resolved':len(closed),'sla_compliance':round(100*sum(not t['breached'] for t in closed)/len(closed)) if closed else None,'by_status':{s:sum(t['status']==s for t in tickets) for s in STATUSES},'by_category':{s:sum(t['category']==s for t in tickets) for s in CATEGORIES}}
def field(data,key,default='',limit=200):
    v=data.get(key,default)
    if not isinstance(v,str) or len(v.strip())>limit: raise ValueError('Invalid '+key)
    return v.strip()
def create(data):
    title=field(data,'title'); description=field(data,'description',limit=3000); requester=field(data,'requester'); priority=field(data,'priority','Medium'); category=field(data,'category') or classify(title+' '+description); assignee=field(data,'assignee','Unassigned') or 'Unassigned'
    if not title or not requester or priority not in PRIORITIES or category not in CATEGORIES: raise ValueError('Title, requester and valid priority/category required')
    created=now()
    with connect() as c:
        cur=c.execute('INSERT INTO tickets(title,description,requester,category,priority,status,assignee,created_at,due_at) VALUES(?,?,?,?,?,?,?,?,?)',(title,description,requester,category,priority,'Open',assignee,stamp(created),stamp(created+timedelta(hours=PRIORITIES[priority])))); id=cur.lastrowid; c.execute('INSERT INTO activity(ticket_id,message,created_at) VALUES(?,?,?)',(id,'Ticket created',stamp(created))); return serialize(c.execute('SELECT * FROM tickets WHERE id=?',(id,)).fetchone())
def update(id,data):
    with connect() as c:
        old=c.execute('SELECT * FROM tickets WHERE id=?',(id,)).fetchone()
        if old is None: raise KeyError('Ticket not found')
        status=field(data,'status',old['status']); assignee=field(data,'assignee',old['assignee']) or 'Unassigned'
        if status not in STATUSES: raise ValueError('Invalid status')
        resolved=(old['resolved_at'] or stamp(now())) if status=='Resolved' else None
        c.execute('UPDATE tickets SET status=?,assignee=?,resolved_at=? WHERE id=?',(status,assignee,resolved,id)); c.execute('INSERT INTO activity(ticket_id,message,created_at) VALUES(?,?,?)',(id,f"Status: {old['status']} → {status}; Assignee: {assignee}",stamp(now()))); return serialize(c.execute('SELECT * FROM tickets WHERE id=?',(id,)).fetchone())
class Handler(BaseHTTPRequestHandler):
    def send_json(self,d,status=200):
        body=json.dumps(d).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(body)
    def body(self):
        length=int(self.headers.get('Content-Length','0'))
        if length<1 or length>65536: raise ValueError('Invalid request size')
        d=json.loads(self.rfile.read(length));
        if not isinstance(d,dict): raise ValueError('Expected JSON object')
        return d
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/api/tickets': return self.send_json(all_tickets())
        if path=='/api/stats': return self.send_json(stats(all_tickets()))
        if path=='/api/health': return self.send_json({'status':'ok'})
        m=re.fullmatch(r'/api/tickets/(\d+)/activity',path)
        if m:
            with connect() as c: return self.send_json([dict(r) for r in c.execute('SELECT * FROM activity WHERE ticket_id=? ORDER BY id DESC',(int(m[1]),))])
        assets={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','application/javascript')}
        if path in assets:
            name,mime=assets[path]; b=(ROOT/'static'/name).read_bytes(); self.send_response(200); self.send_header('Content-Type',mime+'; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(b); return
        self.send_json({'error':'Not found'},404)
    def do_POST(self):
        try:
            if self.path!='/api/tickets': return self.send_json({'error':'Not found'},404)
            self.send_json(create(self.body()),201)
        except (ValueError,TypeError) as e: self.send_json({'error':str(e)},400)
    def do_PATCH(self):
        try:
            m=re.fullmatch(r'/api/tickets/(\d+)',self.path)
            if not m: return self.send_json({'error':'Not found'},404)
            self.send_json(update(int(m[1]),self.body()))
        except KeyError: self.send_json({'error':'Ticket not found'},404)
        except (ValueError,TypeError) as e: self.send_json({'error':str(e)},400)
if __name__=='__main__':
    init(); host=os.environ.get('HOST','127.0.0.1'); port=int(os.environ.get('PORT','8000')); print(f'ResolveIQ: http://{host}:{port}',flush=True); ThreadingHTTPServer((host,port),Handler).serve_forever()
