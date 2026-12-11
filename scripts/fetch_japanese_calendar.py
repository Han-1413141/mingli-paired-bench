"""Build monthly Japanese calendar anchors from fixed public dates, without case inputs."""

from __future__ import annotations

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://ap.hutime.org/cal/"


def fetch(params):
    url = URL + "?" + urlencode(params)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                return response.read()
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            sleep(attempt + 1)


def download(directory):
    directory.mkdir(parents=True, exist_ok=True)
    starts = {}
    # Every lunar month of 29 or 30 days contains a sampled date.
    for start, stop, calendar in [(1830, 1873, "1001.1"), (1873, 2007, "1002.1")]:
        for first in range(start, stop, 4):
            dates = [
                date(y, m, d)
                for y in range(first, min(first + 4, stop))
                for m in range(1, 13)
                for d in (1, 16)
            ]
            path = directory / f"{calendar}-{first}.json"
            if not path.exists():
                params = dict(
                    method="conv",
                    ical="101.1",
                    itype="date",
                    ival="\r\n".join(map(str, dates)),
                    ocal=calendar,
                    out="json",
                )
                raw = fetch(params)
                rows = json.loads(raw)
                if len(rows) != len(dates):
                    raise ValueError(f"Unexpected response for {first}")
                path.write_bytes(raw)
            rows = json.loads(path.read_bytes())
            if len(rows) != len(dates):
                raise ValueError(f"Incomplete calendar batch {first}")
            for observation, row in zip(dates, rows):
                match = re.search(r"年(閏?)(\d+)月(\d+)日$", row["text"])
                if not match:
                    raise ValueError(f"Unrecognized calendar date in batch {first}")
                leap, month, day = match.groups()
                month_start = str(observation - timedelta(days=int(day) - 1))
                label = [int(month), bool(leap)]
                if starts.setdefault(month_start, label) != label:
                    raise ValueError(f"Conflicting historical date {month_start}")
    entries = [[begin, *label] for begin, label in sorted(starts.items())]
    for row, following in zip(entries, entries[1:]):
        days = (date.fromisoformat(following[0]) - date.fromisoformat(row[0])).days
        if days not in (29, 30):
            raise ValueError(f"Discontinuous month before {following[0]}")
    output = directory / "month-starts.json"
    output.write_bytes(
        (json.dumps(entries, separators=(",", ":")) + "\n").encode("ascii")
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(download(parser.parse_args().out))
