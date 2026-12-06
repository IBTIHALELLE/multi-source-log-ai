import re
import sys
import pandas as pd

IP_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
NUM_RE = re.compile(r"\b\d+\b")

SSH_RE = re.compile(
    r"^(?P<ts>\w{3}\s+\d+\s+\d{2}:\d{2}:\d{2})\s+(?P<host>\S+)\s+"
    r"(?P<proc>[^\[:\s]+)(?:\[(?P<pid>\d+)\])?:\s+(?P<msg>.*)$"
)
APACHE_RE = re.compile(r"^\[(?P<ts>[^\]]+)\]\s+\[(?P<level>\w+)\]\s+(?P<msg>.*)$")


def normalize(msg):
    msg = IP_RE.sub("<IP>", msg)
    msg = NUM_RE.sub("<NUM>", msg)
    return msg.strip()


def read_openssh(path):
    rows, bad = [], 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            m = SSH_RE.match(line)
            if not m:
                bad += 1
                continue
            rows.append({
                "source": "OpenSSH",
                "text": normalize(m["msg"]),
                "label": "",
                "group_id": "",
                "timestamp": m["ts"],
                "text_raw": line,
            })
    return pd.DataFrame(rows), bad


def read_apache(path):
    rows, bad = [], 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            m = APACHE_RE.match(line)
            if not m:
                bad += 1
                continue
            rows.append({
                "source": "Apache",
                "text": normalize(m["msg"]),
                "label": "",
                "group_id": "",
                "timestamp": m["ts"],
                "level": m["level"],
                "text_raw": line,
            })
    return pd.DataFrame(rows), bad


if __name__ == "__main__":
    kind, raw, out = sys.argv[1:4]
    df, bad = (read_openssh if kind == "openssh" else read_apache)(raw)
    df.to_csv(out, index=False)
    print(f"{kind}: {len(df)} lignes ecrites, {bad} lignes non parsees -> {out}")

