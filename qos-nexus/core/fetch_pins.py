"""Fetch only the four immutable companion source trees into the campaign workspace."""
from campaign import ROOT,PINS
from pathlib import Path
import subprocess
def git(p,*args):
    return subprocess.check_output(["git","-C",str(p),*args],text=True).strip()
def run():
    base=ROOT/"qos-nexus/repos";base.mkdir(exist_ok=True,parents=True)
    for slug,pin in PINS.items():
        if slug=="axiom-loop":continue
        p=base/slug
        if p.exists():
            if git(p,"rev-parse","HEAD")!=pin or git(p,"status","--porcelain"):raise ValueError("refusing to alter existing nonmatching or dirty companion "+slug)
        else:
            p.mkdir();git(p,"init","-q")
            git(p,"fetch","--depth=1",f"https://github.com/psalmprax/{slug}.git",pin)
            git(p,"checkout","--detach","FETCH_HEAD")
            if git(p,"rev-parse","HEAD")!=pin:raise ValueError("commit mismatch")
        print(slug,pin)
if __name__=="__main__":run()
