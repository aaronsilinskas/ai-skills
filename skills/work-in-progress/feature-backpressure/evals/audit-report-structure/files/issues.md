# Issues export: filekit

Every issue in filekit's own tracker, newest first.

## #11 sync refuses my backup drive after I restored it on a new laptop (open, 2026-11-02)

I copied my backup drive over from my old machine and now `filekit sync` says the destination holds files filekit didn't write. Everything in there was written by filekit. I have to pass `--force` every time.

## #7 export to CSV for our accountant (closed, 2026-06-20)

Our accountant needs the index as a spreadsheet. Fixed in 0.3.0 by `export --format csv`.

## #4 sync is slow on a folder of 40,000 photos (closed, 2026-04-11)

Most of the time goes to listing the folder. Fixed in 0.1.1.
