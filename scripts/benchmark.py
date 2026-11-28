"""Portable measurements of existing manager operations; no speed claims for Android."""
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from termux_gui_config import initialize, resolve
from termux_gui_config.icons import IconRegistry, IconRenderer
from termux_gui_config.filetypes import load_catalog

def measure(f,n=10):
    times=[]
    for _ in range(n):
        start=time.perf_counter_ns()
        f()
        times.append((time.perf_counter_ns()-start)/1e6)
    return {"samples":n,"median_ms":round(statistics.median(times),3),"max_ms":round(max(times),3)}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        def fresh():
            with tempfile.TemporaryDirectory() as h:
                assert initialize(home=h,offline=True)["ok"]
        assert initialize(home=tmp,offline=True)["ok"]
        env={**os.environ,"HOME":tmp}
        for k in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_STATE_HOME","XDG_CACHE_HOME"):
            env.pop(k,None)
        def cli():
            subprocess.run([sys.executable,"-m","termux_gui_config","config","resolve","--json"],env=env,stdout=subprocess.DEVNULL,check=True)
        registry=IconRegistry(tmp)
        renderer=IconRenderer(registry)
        catalog=load_catalog(home=tmp)
        report={"platform":platform.platform(),"python":platform.python_version(),"fresh_bootstrap":measure(fresh,5),
                "idempotent_repair":measure(lambda:initialize(home=tmp,offline=True)),
                "sdk_resolve":measure(lambda:resolve(home=tmp)),
                "cold_cli":measure(cli),"icon_discovery":measure(registry.packs),
                "cached_icon":measure(lambda:renderer.get("file"),100),
                "classify_1000":measure(lambda:[catalog.primary(f"sample{i}.mp4") for i in range(1000)]),
                "peak_process_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
