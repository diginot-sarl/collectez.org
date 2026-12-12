"""Public CI diagnostics: no environment variables, credentials, or audit descriptions."""
import json
from pathlib import Path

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
