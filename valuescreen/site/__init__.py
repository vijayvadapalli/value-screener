"""The site's data: every page as one JSON file, for the Svelte app in web/ to show.

Python decides what each page says – the numbers, the signals, the model's own sentences – and writes it as plain
data; web/ decides how it looks. Nothing here builds HTML.

    schema.py      the shape of every file (TypedDicts) – web/src/lib/types.ts is generated from it
    out.py         rich text, number clean-up, checking a page against its schema, writing the file
    lists.py       a list report (core, tech, oil, miners, watchlist, Nifty 50, Midcap 150) and its company pages
    screens.py     the US screen with its company pages, and the miners screen
    portfolios.py  the model portfolios

Public pages go to web/data/ (committed and published); private ones (research, decisions, holdings) to
web/data-private/, which git ignores and nothing deploys.
"""
