"""Read-only scoring of frozen proofs as results arrive from OpenLigaDB."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import fsum, log
from pathlib import Path
from urllib.request import urlopen
from .core import CLASSES
from .lab import canonical
from .openligadb import LEAGUES, parse

END = datetime(2027,3,1,tzinfo=timezone.utc)


def monitor(record, payloads, now):
    if now.utcoffset() is None:
        raise ValueError("Timezone-aware evaluation time required")
    d={k:v for k,v in record.items() if k != "digest"}
    if sha256(canonical(d)).hexdigest() != record["digest"]:
        raise ValueError("Snapshot digest mismatch")
    issue=datetime.fromisoformat(record["issued_at"])
    indexed={}
    for league,body in payloads.items():
        for f,names,result,finished in parse(body,league,2026):
            indexed[f.id]=(f,names,result,finished)
    rows=[]
    for g in record["games"]:
        at=datetime.fromisoformat(g["kickoff_source_utc"])
        if at<=issue:
            raise ValueError("Non-prospective prediction")
        source=indexed.get(g["id"])
        status="not_in_feed"
        actual=None
        if g["league"]=="pt.1":
            status="awaiting_separate_portugal_review"
        elif source:
            f,names,result,finished=source
            if at!=f.kickoff or g["teams"]!=names:
                status="changed_identity_or_kickoff"
            elif result and result.available_at<=now:
                status="resolved"
                actual=result.outcome
            else:
                status="waiting_final_result"
        rows.append({"id":g["id"],"league":g["league"],"status":status,"actual":actual,
                     "selection":g["selection"],"probabilities_milli":g["1x2_milli"]})
    scored=[r for r in rows if r["actual"] is not None]
    selected=[r for r in scored if r["selection"] is not None]
    m=len(scored)
    n=len(selected)
    log_loss=fsum(-log(max(r["probabilities_milli"][CLASSES.index(r["actual"])]/1000,1e-15)) for r in scored)
    brier=fsum((x/1000-(k==r["actual"]))**2 for r in scored for x,k in zip(r["probabilities_milli"],CLASSES))
    return {"as_of":now.isoformat(),"source":"OpenLigaDB (ODbL 1.0): https://www.openligadb.de/en/license",
            "snapshot_digest":record["digest"],"fixtures":len(rows),"resolved":m,"selected_resolved":n,
            "coverage":sum(r["selection"] is not None for r in rows)/len(rows),
            "selective_accuracy":sum(r["selection"]==r["actual"] for r in selected)/n if n else None,
            "log_loss":log_loss/m if m else None,"brier":brier/m if m else None,"games":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--local",type=Path,help="Directory containing 2026-{league}.json files; offline verification")
    a=p.parse_args()
    now=datetime.now(timezone.utc)
    if a.local is None and now>=END:
        print("Monitoring window closed. No network request made.")
        return
    record=json.loads(a.record.read_bytes())
    payload={}
    for league in LEAGUES:
        if a.local:
            payload[league]=json.loads((a.local/f"2026-{league}.json").read_bytes())
        else:
            url=f"https://api.openligadb.de/getmatchdata/{league}/2026"
            with urlopen(url,timeout=25) as response:
                payload[league]=json.loads(response.read(5_000_001))
    result=monitor(record,payload,now)
    a.output.write_bytes(canonical(result)+b"\n")
    print(f"Resolved {result['resolved']} of {result['fixtures']}; "
          f"{result['selected_resolved']} resolved with a selection. "
          "Nine Portuguese games are not evaluated by this feed.")


if __name__=="__main__":
    main()
