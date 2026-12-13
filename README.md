# PatchAlive

Is that used phone or router still getting security updates? PatchAlive records the answer on GenLayer, with the sentence from the maker's own page that supports it.

## Why GenLayer
Support pages are written for people: lists under headings, tables, different layouts per brand. Validators read the live page and each reach their own answer. They must agree on the status and the end date.

## What the contract does (`contract/patch_alive.py`)
- Accepts only exact official hosts per brand. Community, forum, answers and review paths are refused.
- Code finds the lines that name the exact model ("Pixel 8" is not "Pixel 8a"). The model only sees those lines and their surroundings.
- The quoted sentence must exist on the page, close to the model name. Each validator checks the leader's quote on its own copy.
- If an end date is given it must be written in the quote, and code compares it with the transaction date.
- A model that is not on the page, or an unclear page, gives UNKNOWN.
- Fetch or model failures save nothing.

Methods: `check_device(brand, model, url)`, `get_check(id)`, `find_mine(requester, brand, model, url)`, `find_latest(brand, model)`, `get_recent()`, `get_total()`.

Review fixes (v0.3.0):
- The website shows only the signed-in wallet's own check for the model and page it submitted (`find_mine`), saved after the transaction was sent. A later check of the same model by someone else, or from another source, can never replace it.
- Validators accept a result only if the stored quotation says the agreed status and no statement governing a mention of the model (nearest heading above it, or its table cells) says the opposite. Otherwise the result is UNKNOWN.
- Tests: `pytest tests/test_review_fixes.py` (no GenVM needed) covers both cases; `tests/test_patch_alive.py` is the direct-mode suite.

## Limits
- The answer reflects the page the user linked. An old but official page can be out of date, so every record shows its source link.
- When a page promises a number of years without a date, the result says what the page says and does not calculate the end date.
- Redirects are followed by the renderer and their final host is not checked.
- Pages that block automated reading cannot be checked.
- It is information, not a guarantee. No money is involved.

## Run
- Contract: load in GenLayer Studio and deploy (no constructor arguments).
- Website: put the address in `patchalive-site/config.js` and deploy that folder.
- Tests: `pip install genlayer-test==0.29.0 pytest` then `pytest tests` (mocked web and model).
