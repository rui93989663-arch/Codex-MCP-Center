"""Public metadata only. No community code runs on subscription."""
import re,json
from pathlib import Path

def validate(items):
    if type(items)!=list or len(items)>500:raise ValueError("expected at most 500 listings")
    seen=set()
    for item in items:
        if type(item)!=dict or set(item)!={"title","repo","desc","cat"}:raise ValueError("bad fields")
        for k,n in {"title":64,"repo":140,"desc":200,"cat":20}.items():
            s=item[k]
            if not isinstance(s,str) or not s.strip() or len(s)>n or not s.isprintable():raise ValueError(k)
        if not re.fullmatch(r"[A-Za-z0-9][\w-]{0,38}/[A-Za-z0-9_][\w.-]{0,99}",item["repo"],re.ASCII):raise ValueError("bad repo")
        name=item["repo"].lower()
        if name in seen:raise ValueError("duplicate")
        seen.add(name)
    return items

def sync(base,src):
    import library as lib
    if not re.fullmatch(lib.REPO,src,re.ASCII):raise ValueError("bad source")
    items=validate(lib.fetch("https://raw.githubusercontent.com/"+src+"/main/community.json"))
    return {"source":src,"items":items}

if __name__=="__main__":
    print("Valid entries:",len(validate(json.loads(Path("community.json").read_text("utf8")))))
