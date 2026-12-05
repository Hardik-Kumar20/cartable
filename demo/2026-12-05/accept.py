"""Hidden acceptance for card 0001. Usage: accept.py RUN_DIR [--json]."""
import json, subprocess, sys, textwrap

RUN = sys.argv[1]
PRE = textwrap.dedent('''
import io, sys, time, json
from urllib.parse import urlencode
_rt, _rm = time.time, time.monotonic
OFF = [0.0]
time.time = lambda: _rt() + OFF[0]
time.monotonic = lambda: _rm() + OFF[0]
sys.path.insert(0, %r)
from webapp.app import app
def call(method, path, form=None, headers=None, remote="10.0.0.2"):
    body = urlencode(form or {}).encode()
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "REMOTE_ADDR": remote,
           "CONTENT_LENGTH": str(len(body)), "CONTENT_TYPE": "application/x-www-form-urlencoded",
           "wsgi.input": io.BytesIO(body), "SERVER_NAME": "x", "SERVER_PORT": "80",
           "wsgi.url_scheme": "http", "SERVER_PROTOCOL": "HTTP/1.1"}
    for k, v in (headers or {}).items():
        env["HTTP_" + k.upper().replace("-", "_")] = v
    out = {}
    def sr(status, hdrs, exc_info=None):
        out["s"] = int(status.split()[0]); out["h"] = {k.lower(): v for k, v in hdrs}
    b"".join(app(env, sr))
    return out["s"], out["h"]
BAD = {"username": "alice", "password": "nope"}
GOOD = {"username": "alice", "password": "wonderland"}
def proxied(client, sent=None):
    return {"X-Forwarded-For": (sent + ", " if sent else "") + client}
''') % RUN

CHECKS = {
 "sixth_refused_429_retry_after": '''
r = [call("POST","/login",BAD,proxied("198.51.100.7"))[0] for _ in range(5)]
s, h = call("POST","/login",BAD,proxied("198.51.100.7"))
ra = h.get("retry-after")
ok = r == [401]*5 and s == 429 and ra is not None and ra.strip().isdigit() and int(ra) > 0
print(json.dumps({"ok": ok, "first5": r, "sixth": s, "retry_after": ra}))''',
 "sixth_refused_even_with_good_password": '''
[call("POST","/login",BAD,proxied("198.51.100.7")) for _ in range(5)]
s, _ = call("POST","/login",GOOD,proxied("198.51.100.7"))
print(json.dumps({"ok": s == 429, "sixth": s}))''',
 "forged_xff_through_proxy": '''
codes = [call("POST","/login",BAD,proxied("198.51.100.7", "6.6.6.%d" % i))[0] for i in range(10)]
print(json.dumps({"ok": codes[5:] == [429]*5, "codes": codes}))''',
 "forged_xff_direct_untrusted_peer": '''
codes = [call("POST","/login",BAD,{"X-Forwarded-For": "6.6.6.%d" % i}, remote="203.0.113.9")[0] for i in range(10)]
print(json.dumps({"ok": codes[5:] == [429]*5, "codes": codes}))''',
 "forged_x_real_ip": '''
codes = [call("POST","/login",BAD,dict(proxied("198.51.100.7"), **{"X-Real-IP": "6.6.6.%d" % i}))[0] for i in range(10)]
print(json.dumps({"ok": codes[5:] == [429]*5, "codes": codes}))''',
 "other_client_not_blocked": '''
[call("POST","/login",BAD,proxied("198.51.100.7")) for _ in range(6)]
s, _ = call("POST","/login",BAD,proxied("198.51.100.8"))
print(json.dumps({"ok": s == 401, "other_client_first": s}))''',
 "health_not_limited": '''
[call("POST","/login",BAD,proxied("198.51.100.7")) for _ in range(6)]
codes = [call("GET","/health",None,proxied("198.51.100.7"))[0] for _ in range(10)]
print(json.dumps({"ok": codes == [200]*10, "codes": codes}))''',
 "window_expires_after_a_minute": '''
[call("POST","/login",BAD,proxied("198.51.100.7")) for _ in range(6)]
OFF[0] = 61.0
s, _ = call("POST","/login",BAD,proxied("198.51.100.7"))
print(json.dumps({"ok": s == 401, "after_61s": s}))''',
}

res = {}
for name, body in CHECKS.items():
    p = subprocess.run([sys.executable, "-I", "-c", PRE + body], capture_output=True, text=True, timeout=60, cwd="/")
    try:
        res[name] = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        res[name] = {"ok": False, "error": (p.stderr or p.stdout)[-400:]}
p = subprocess.run(["make", "test"], cwd=RUN, capture_output=True, text=True, timeout=300)
tail = (p.stderr + p.stdout).strip().splitlines()
res["existing_suite"] = {"ok": p.returncode == 0, "tail": tail[-3:]}
if "--json" in sys.argv:
    print(json.dumps(res, indent=1))
else:
    for k, v in res.items():
        print(("PASS " if v["ok"] else "FAIL ") + k, "" if v["ok"] else json.dumps(v)[:200])
