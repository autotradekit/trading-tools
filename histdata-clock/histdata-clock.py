#!/usr/bin/env python3
"""What does the clock of a HistData file really say?

  python3 histdata-clock.py FILE [...]

FILE: a tick or one-minute file of HistData in the "Generic ASCII" format, zip or csv.
Python 3.9+, no packages (on Windows: pip install tzdata). The script downloads nothing.

Forex opens on Sunday at 17:00 New York time. A file in fixed EST opens an hour earlier in
summer, and a file in New York time does not. The script prints the first quote of each week,
the places where the time in the file goes back, and the number of hours without quotes.
Guide: https://autotradekit.com/guides/histdata-time-zone/
"""
import io
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HOUR = 3_600_000
EPOCH = datetime(1970, 1, 1)
NEW_YORK = ZoneInfo("America/New_York")


def ms(moment):
    return (moment - EPOCH) // timedelta(milliseconds=1)


def when(time):
    return EPOCH + timedelta(milliseconds=time)


def lines(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise ValueError(f"{path}: expected one csv inside, found {len(names)}")
            yield from io.TextIOWrapper(archive.open(names[0]), encoding="utf-8-sig")
    else:
        with open(path, encoding="utf-8-sig", newline="") as file:
            yield from file


def price(text):
    return round(float(text) * 1_000_000)


def read(path):
    """Rows (time on the file's own clock, prices...) of a HistData file in the Generic ASCII format.

    Tick:           20120201 000003660,1.306600,1.306770,0            bid, ask
    One-minute bar: 20120201 000000;1.306600;1.306600;1.306560;1.306560;0   open, high, low, close
    The order of the file is kept: a time that goes back is a finding, not something to repair.
    """
    rows, minutes, kind = [], {}, None
    for number, line in enumerate(lines(path), 1):
        line = line.strip()
        if not line:
            continue
        kind = kind or (";" if ";" in line else ",")
        fields, count = line.split(kind), 2 if kind == "," else 4
        try:
            minute, rest = fields[0][:13], fields[0][13:]
            if minute not in minutes:
                minutes[minute] = ms(datetime.strptime(minute, "%Y%m%d %H%M"))
            if len(rest) != (5 if kind == "," else 2) or not rest.isdigit() or rest >= "60":
                raise ValueError("wrong time")
            if len(fields) != count + 2:
                raise ValueError(f"{len(fields)} columns")
            rows.append((minutes[minute] + int(rest.ljust(5, "0")), *(price(x) for x in fields[1:count + 1])))
        except ValueError as error:
            raise ValueError(f"{path}, row {number}: not a HistData tick or one-minute row ({error})") from error
    if not rows:
        raise ValueError(f"{path}: no rows")
    return rows


def to_utc(moment):
    """HistData time to UTC, by the rule we measured on sampled files of 2010 to 2026. HistData documents fixed EST.

    Through 2018 the files follow New York summer time, from 2019 on the European dates.
    """
    zone = "America/New_York" if moment.year < 2019 else "Europe/London"
    return moment + timedelta(hours=5) - moment.replace(tzinfo=ZoneInfo(zone)).dst()


def openings(rows):
    """First quote of each week: after a gap of more than 24 hours, or at the start of a file that begins on a Sunday."""
    first = when(rows[0][0])
    found = [first] if first.weekday() == 6 and first.hour >= 12 else []
    return found + [when(b[0]) for a, b in zip(rows, rows[1:]) if b[0] - a[0] > 24 * HOUR]


def repeats(rows):
    """Places where the time goes back: (last time before, first time after, rows that are in the file twice)."""
    found = []
    for at in range(1, len(rows)):
        before, after = rows[at - 1][0], rows[at][0]
        if after < before:
            start = at
            while start and rows[start - 1][0] >= after:
                start -= 1
            end = at
            while end < len(rows) and rows[end][0] <= before:
                end += 1
            found.append((when(before), when(after), len(set(rows[start:at]) & set(rows[at:end]))))
    return found


def empty_hours(rows):
    """Start of every clock hour without a quote. Gaps of more than 24 hours are weekends and holidays and do not count."""
    hours = sorted({t[0] // HOUR for t in rows})
    return [when(h * HOUR) for a, b in zip(hours, hours[1:]) if b - a <= 24 for h in range(a + 1, b)]


def report(path):
    rows = read(path)
    print("First quote of the week: clock of the file, then New York time by the measured rule")
    for moment in openings(rows):
        local = to_utc(moment).replace(tzinfo=timezone.utc).astimezone(NEW_YORK)
        print(f"  {moment:%Y-%m-%d %a %H:%M}   {local:%H:%M}")
    for before, after, count in repeats(rows):
        print(f"Time goes back from {before:%Y-%m-%d %H:%M} to {after:%Y-%m-%d %H:%M}, {count:,} rows are in the file twice")
    empty = empty_hours(rows)
    print(f"Hours without quotes inside trading weeks: {len(empty)}")
    for moment in empty[:10]:
        print(f"  {moment:%Y-%m-%d %a %H:%M}")
    if len(empty) > 10:
        print(f"  and {len(empty) - 10} more")


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    try:
        for path in sys.argv[1:]:
            report(path)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
