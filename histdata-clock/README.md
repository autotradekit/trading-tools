# histdata-clock

Shows what the clock of a HistData file really says, and finds a repeated or missing hour.

HistData documents its files as EST without daylight saving. In the files we sampled, the clock follows summer time.

Python 3.9 or newer, no packages (on Windows: `pip install tzdata`). The script reads files you already have and downloads nothing.

```
python3 histdata-clock.py HISTDATA_COM_ASCII_EURUSD_T202510.zip
```

It takes one or more tick or one-minute files in the Generic ASCII format, zip or csv.

## Output

EURUSD, October 2025, file downloaded on December 24, 2026:

```
First quote of the week: clock of the file, then New York time by the measured rule
  2025-10-05 Sun 17:00   17:00
  2025-10-12 Sun 17:00   17:00
  2025-10-19 Sun 17:00   17:00
  2025-10-26 Sun 16:00   17:00
Time goes back from 2025-10-26 19:59 to 2025-10-26 19:00, 1,494 rows are in the file twice
Hours without quotes inside trading weeks: 0
```

## How it works

- **First quote of the week.** Forex opens on Sunday at 17:00 New York time. In summer, a file in fixed EST shows 16:00 and a file in New York time shows 17:00. The second column converts the time with the rule we measured. It should stay near 17:00.
- **Time goes back.** When summer time ends, a file can hold one hour twice.
- **Hours without quotes.** Clock hours inside trading weeks that have no quote, with the first ten named. Gaps of more than 24 hours count as weekends and holidays.

The function `to_utc` converts HistData time to UTC by that rule: UTC-5 in winter and UTC-4 in summer, with the New York dates through 2018 and the European dates from 2019. We measured it on sampled files and HistData does not document it, so check your own files.

## License

[MIT](../LICENSE). Not trading advice. Questions: hello@autotradekit.com
