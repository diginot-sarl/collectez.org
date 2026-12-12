"""Bounded smoke load against an explicitly enabled disposable local instance."""
import concurrent.futures
import json
import math
import os
import time
import urllib.request

if os.environ.get("COLLECTEZ_LOAD_SMOKE")!="1":
    raise SystemExit("Local CI load smoke only")
BASE="http://127.0.0.1:3000"
PATHS=("/api/v1/health","/api/v1/campaigns","/campaigns","/")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def request(path):
    start=time.perf_counter()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with opener.open(BASE+path,timeout=15) as response:
            content=response.read(2*1024*1024+1)
            if response.status!=200 or len(content)>2*1024*1024:
                raise RuntimeError("Unexpected status or response size")
            if path=="/api/v1/health" and json.loads(content).get("status")!="ok":
                raise RuntimeError("Health failed")
            if path=="/api/v1/campaigns" and not isinstance(json.loads(content).get("results"),list):
                raise RuntimeError("Catalog response invalid")
        return path,round((time.perf_counter()-start)*1000,2),True
    except Exception:
        return path,round((time.perf_counter()-start)*1000,2),False

start=time.perf_counter()
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    rows=list(pool.map(request,PATHS*15))
summary={}
for path in PATHS:
    durations=sorted(ms for p,ms,ok in rows if p==path and ok)
    summary[path]={"requests":15,"success":len(durations),"p95_ms":durations[math.ceil(.95*len(durations))-1] if durations else None}
result={"requests":len(rows),"concurrency":5,"elapsed_seconds":round(time.perf_counter()-start,2),"paths":summary}
print(json.dumps(result,indent=2))
if not all(ok for _,_,ok in rows):
    raise SystemExit("Load smoke failed: HTTP errors or timeout")
