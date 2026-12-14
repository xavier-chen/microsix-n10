import subprocess, json, collections, concurrent.futures
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def fn(f):
    c = f.stem
    res = subprocess.run(
        [
            "cad",
            "step",
            "dfm",
            str(f),
            "--process",
            "printing",
            "--technology",
            "fdm",
            "--material",
            "tpu" if c.startswith("F") else "petg",
            "--nozzle",
            ".4",
            "--layer-height",
            ".16",
            "--json",
        ],
        text=True,
        capture_output=True,
    )
    try:
        j = json.loads(res.stdout)
        return c, {
            "status": j.get("status"),
            "errors": [
                dict((k, i.get(k)) for k in ("code", "message", "location"))
                for i in j.get("findings", [])
                if i.get("severity") == "error"
            ],
            "warnings": dict(
                collections.Counter(
                    i["code"] for i in j.get("findings", []) if i.get("severity") == "warning"
                )
            ),
        }
    except Exception:
        return c, {"parse_failure": res.stderr[:650]}


with concurrent.futures.ThreadPoolExecutor(3) as ex:
    result = dict(ex.map(fn, sorted((root / "hardware" / "打印件_STEP").glob("*.step"))))
(root / "checks" / "STEP_DFM.json").write_text(json.dumps(result, indent=2))
