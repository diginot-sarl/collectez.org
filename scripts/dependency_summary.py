"""Public CI diagnostics: no environment variables, credentials, or audit descriptions."""
import json
from pathlib import Path
from urllib.parse import urlsplit

root=Path("dependency-review")
for name in ("pip-audit.json","npm-audit.json"):
    try:
        report=json.loads((root/name).read_text())
        if name=="pip-audit.json":
            for item in report["dependencies"]:
                vulns=item.get("vulns",[])
                if vulns:
                    print("PY-AUDIT",json.dumps({"name":item["name"],"version":item["version"],"count":len(vulns),"findings":[{"id":v["id"],"fix_versions":v.get("fix_versions",[])} for v in vulns]},ensure_ascii=True))
        else:
            print("NPM-AUDIT",json.dumps({"metadata":report.get("metadata",{}).get("vulnerabilities"),"findings":{k:{"severity":v.get("severity"),"fixAvailable":v.get("fixAvailable")} for k,v in report.get("vulnerabilities",{}).items()}},ensure_ascii=True))
    except (OSError,ValueError,KeyError,TypeError):
        print("AUDIT-REPORT-UNAVAILABLE",name)
# Lock is public registry metadata only. Reject arbitrary URLs before logging.
lock=json.loads((root/"package-lock.json").read_text())
for pkg in lock.get("packages",{}).values():
    url=pkg.get("resolved")
    if url:
        u=urlsplit(url)
        if u.scheme!="https" or u.hostname!="registry.npmjs.org" or u.username or u.password or u.query or u.fragment:
            raise RuntimeError("Non-public registry URL in lock; refusing log output")
# Print compact deterministic JSON in bounded chunks so it can be recovered
# from public CI logs without needing an artifact download credential.
raw=json.dumps(lock,ensure_ascii=True,separators=(",",":"))
for i in range(0,len(raw),1200):
    print(f"PUBLIC-NPM-LOCK {i//1200:04d} "+raw[i:i+1200])
print("PUBLIC-NPM-LOCK-END",len(raw))
