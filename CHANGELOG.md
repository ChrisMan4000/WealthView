# Changelog

The version number lives in one file, `version.js`, and is shown in the dashboard header, browser tab, intro, lock window and installer.

## v1.46 (2027-01-01)
Includes v1.45, which was not published on its own.
- **Groceries straight from Knuspr.** Click **Connect Knuspr** in the Groceries pop-up once and sign in on Knuspr's own page. New orders with their products then load by themselves. WealthView only reads, never sees your password and keeps the sign-in in the Windows Credential Manager. Order files exported from Knuspr (`.xlsx`) work too: set their folder as `knuspr_dir` in `config.json`.
- **Scanned PDFs are read.** Fund reports and insurance papers without readable text go through the OCR built into Windows, also when a page is tilted or upside down. Nothing leaves the PC. A fund value read this way is marked "read from a scan, please check".
- **Company facts for fund companies.** Headquarters, employees, founding year, management and fund round can be stored in the fund file and show in the cards and the pop-up.
- **Bank sync package included.** Setup installs `python-fints`, which the automatic bank sync needs, from pypi.org. Without internet, setup finishes and shows the command for later.
- **Refresh fixes.** The Refresh data button no longer stays grey when the fund file is missing, the insurance reader no longer locks the database, and a full refresh may take 10 minutes (was 4).
- **New fonts.** Saira Condensed for titles and Geist for sentences, bundled like IBM Plex Mono.

## v1.44 (2026-12-20)
- **HUD settings.** A gear button top left opens SYSTEM SETTINGS, like the J.A.R.V.I.S. HUD: map frame rate (60 / 30 / 10 / 1 fps), glow, blinking lights, spinning ring and scan lines on or off, how often quotes, watched shares and live connections update, pause while the tab is hidden, plus ECO and RESET. Saved per browser. The defaults look the same as before.
- **Top bar buttons** in J.A.R.V.I.S. style (cyan, amber on hover, amber fill when selected, range buttons joined).
- **Less CPU.** The glow check no longer runs every second for the clock. In a demo test the main thread was about 24 % busy with the defaults, about 7 % with ECO and about 4 % with ECO + 1 fps.

## v1.43 (2026-12-15)
- **Solid pop-ups.** An icon button next to Close makes the background of a pop-up solid, so the numbers behind it are hidden. The choice is remembered.
- **Airbnb box.** All Airbnb bookings from the bank and PayPal in one box: received, paid, net, monthly bars and the full list. A PayPal payment and its bank debit count once. It replaces the Cash flow box; the demo shows invented rows under a made-up name.
- **Over time** has two new buttons, **Cash flow** and **Flow**, which open the charts of the old Cash flow box.

## v1.42 (2026-12-14)
- **iPhone layout.** On phones the header and buttons wrap, the ring fills the screen width with its text inside, and charts are taller. Nothing scrolls sideways any more. Wider screens look the same as before.

## v1.41 (2026-12-14)
- **New look.** IBM Plex Mono (bundled, nothing loaded from the web), brighter colours, controls on the left, clock and reminders on the right, and a centred amber password box.
- **Demo with made-up names and logos.** Banks, exchanges, shops, insurers, funds and grocery products in demo mode are invented and get a drawn logo; the connection map uses example hosts. PayPal and the coin names stay.
- **Cash-flow pop-up** fits its window again: labels on the right were cut off on 2560-pixel-wide screens.
- **New screenshots**, all taken from demo mode, with the Groceries pop-up added.

## v1.40 (2026-12-12)
- **Groceries pop-up.** Wider, with three product columns and no scrollbar. Click a product under Frequency or Products to see only it in the Spend over time chart; **Show all** resets the chart.
- **Top pay shows real spending.** Investments are left out, and so are the names in `top_pay_exclude` (`config.json`, default `["paypal"]`).
- **Live badge for bank accounts.** Checking, savings and card accounts show Live when the bank connection worked; cooperative shares stay Static because the bank does not offer them over FinTS.

## v1.39 (2026-12-10)
- **Groceries in the database.** Online grocery orders (Knuspr export), their items, products and product pictures are stored in the local database. About 200 shop categories are grouped into 11 plain groups; the donut and heatmap fill the whole box. The demo has a Groceries button with real product photos and invented orders.
- **Recurring payments.** Top pay has a Recurring button: every monthly payment with its duration, total paid, how it is paid and its status.
- **Recent bookings** read "GLS & PayPal bookings"; a PayPal payment and the bank debit that paid it are one line, and a click opens the company pop-up.
- **Refresh with progress.** Refresh reads only new files, skips known ones and shows a live progress bar (stage, file, new / skipped).
- **Securities.** Pop-up charts use the free space, news shows 6 items, sell rows show gain, gain % and holding time (first in, first out); P/L counts only units you hold now.
- **Unusual bookings** find and remove double bank-sync bookings. **Over time** always shows the long history; the **Cash flow** pop-up is clickable.
- **Real estate.** The estimate blends a local and a city-wide price index (`apartment.blend_local`) and starts from your real purchase price, so the premium you paid is kept; a note under the value explains it.

## v1.38 (2026-12-05)
- **Files are recognised by what is in them.** Bank, card, PayPal and depot exports no longer need a fixed file name; xlsx and JSON are read too.
- **Recent bookings** show bank, card and PayPal together. A PayPal payment and the bank debit that paid it appear once.
- **Cleaner spending.** Paying off the credit card is no longer counted as spending, and buying securities counts as investing.
- **Policy files in the insurance pop-up.** The PDFs of a policy open from there (after unlocking).
- **Fewer false data gaps.** A booking that arrives from both the bank connection and a download with a slightly different date is kept once.
- **File saving on Windows.** If Windows holds a file for a moment, saving now tries again instead of failing.

## v1.37 (2026-12-04)
- **"What is inside this fund" now also for a share you only watch.** The pop-up of a watched fund or ETF shows the same pie as an owned position: the top holdings with their weights, or the sector split when the fund publishes no company list. A normal share shows no such card.
- **The names come live.** For a watched fund the holdings are read from the fund look-through of the research step, together with the ongoing cost (TER) when it is published, so nothing has to be kept in a list by hand. The pie of an owned position still uses your own `fund_holdings.js`.

## v1.36 (2026-12-03)
- **The installer keeps your install folder.** Setup remembers where WealthView is installed and offers that folder again on a re-install, so a re-install can no longer create a second, empty copy in `%LOCALAPPDATA%` while your real install and all its data sit somewhere else. The remembered folder survives an uninstall.
- **No silent downgrade.** Before copying any file, setup reads the version already installed in the target folder. If that one is newer it names both versions and asks first, defaulting to No.

## v1.35 (2026-12-03)
- **Picks a Python that can actually reach the internet.** Setup now checks whether a Python's root-certificate store works and prefers one that does, and `start-wealthview.ps1` asks the `py` launcher before falling back to whatever `python.exe` is first on PATH. A Python bundled inside another program, with no certificates, made every HTTPS call fail: live prices, logos, research.
- **Logo lookups have a clock.** The online logo lookups of one refresh now stop after 90 seconds as well as after 60 names, so a slow or blocked network cannot stretch a refresh to a quarter of an hour. The remaining logos follow on later refreshes.

## v1.34 (2026-11-30)
- **Fund pie chart:** the pop-up of a fund, ETF or tracker can show a pie of the companies inside it (top holdings, the rest as Other). The data is your own list in `fund_holdings.js` (keyed by WKN); without it the pop-up says no list is available.
- **Watched shares show their own currency:** a US share shows e.g. `91,88 $` with the euro value in small text, so it matches Yahoo or your broker.

## v1.33 (2026-11-28)
- **Insurance box:** lists your active insurances with company logo, timeline and cost per month, and warns two weeks before one ends (top-bar chip, a Smart-suggestions tip and an orange row). Click an insurance for a summary and a table of what is included and what is excluded.
- **Reads your insurance folder:** each sub-folder is one contract (PDFs, read only). "Refresh data" reads only new or edited files; the results are stored in the database (`insurances`, `insurance_files`).
- **Local model optional:** with LM Studio the summary and the included / excluded lists are written (in a background job); without it plain text patterns find the premium, dates and company. Nothing leaves the PC.
- **Real cost from your bank bookings:** premium and interval are checked against payments to the insurer; a yearly premium without an end date gets its yearly renewal date.
- **Setup:** new "Insurance" tab in the dashboard Setup, and a new "Your insurances" page in the setup wizard (both editions).
- Demo mode shows five invented insurers.

## v1.32 (2026-11-27)
- **LM Studio starts on click:** the local model (LM Studio + Gemma 4) is no longer started when WealthView opens. It starts only when you click the Ask box (new `POST /api/ask/start`; at most once a minute, skipped when it already runs). Opening the dashboard is now lighter when you do not use the chat.

## v1.31 (2026-11-24)
- **Bond pop-up:** shows key terms (rate, term, payouts, issuer rights), expected payouts, risks and a firm-health box when terms are configured; the Alternatives box shows the next payout. Hidden when no terms are set.
- **Groceries pop-up:** spending on online grocery orders, opened from the "Spending by category" box (needs imported order data; hidden otherwise).
- **FinTS bank sync (read-only):** optional "Bank via FinTS" step in the setup wizard with a how-to; the app can never send payments or transaction commands.
- Setup and installer fixes since v1.24; installer rebuilt at v1.31.

## v1.24 (2026-11-19)
- **Rating column** (Strong buy / Buy / Hold / Reduce / Sell) in the Securities and Crypto boxes: the same meta-score as the position pop-up, loaded in the background and remembered for 12 hours.
- **Chat:** answers may be twice as long (`max_tokens` 8192, `timeout_s` 360); a small "delete chat" button clears the chat and the model's memory of it (the X only hides it).

## v1.23 (2026-11-15)
- **House or apartment in Germany:** the value follows the Bundesbank's official house price index for the kind of area you pick (7 largest cities, other cities, towns and rural districts, Germany average); your own price per m² overrides it. Immowelt/ImmoScout are not used (no public interface).
- **Funds:** a folder of reports (CSV, PDF; unknown PDF layouts are read by your local LM Studio model and checked against the text), or the price by ISIN and units, or a typed value.

## v1.22 (2026-11-14)
- Typed assets count in the ring and allocation; real names and Yahoo symbols from the WKN (OpenFIGI); Coinbase read in plain Python (no Node.js); connection test button in Setup; pop-ups scale without scroll bars; boxes sit next to each other without gaps; the Ask box no longer invents rent income.

## v1.21 (2026-11-14)
- API connections for every kind of source (Coinbase, Binance, Kraken; keys in the Windows Credential Manager); larger small fonts for high-resolution screens; clearer apartment form; new animated installer logo and orange "Start WealthView" box.

## v1.20 (2026-11-13)
- **Setup screen** in the dashboard (Setup button): add, rename, re-point, switch off or remove banks, investments and crypto places; folder picker; sub-folder switch; no bank names built in.
- **Automatic CSV reader** for bank, card, depot and crypto exports of any layout, with one plain question when unsure (remembered per layout).
- **Typed-in assets:** house or apartment (value follows the Eurostat house price index, labelled "estimate", or your own value), loan (annuity), fund, other investment, and typed balances. They flow into net worth, totals and the new "Typed in" box. New server endpoints `/api/setup/*`.
- **Fix categories:** a correction is passed on to all bookings of the same company (except clearly different amounts); long lists update reliably; "Update dashboard now".
- Depot and crypto boxes for files read by the automatic reader (the old GLS / Coinbase setup is used first when present).
- `fund_title` setting for the fund panel name. Installer: no pre-filled bank names; texts point to Setup.
- Demo mode and the screenshots show invented fund figures; the fund is called "Example Fund".

## v1.19 (2026-11-13)
- Sources and accounts: the database now keeps a neutral list of *sources* (each thing you set up: a bank, an investment, a crypto place, with its folder or API) and of the *accounts* found inside them (current account, card, depot ...). Every booking, payment row and depot position points to its account. First step towards setting up any mix of banks and investments.
- Any number of source folders; sub-folders are read too (4 levels deep). An existing setup keeps reading exactly the same files as before.
- An existing database is upgraded automatically on the first refresh: a backup copy `data/wealthview.db.pre-accounts.bak` is written first, then everything changes in one step. If anything fails, nothing is changed and System status says "database upgrade postponed".
- System status shows the number of sources and accounts; its database line no longer names a bank.
- Ask answers show **bold** text as bold; small layout fix at the bottom of the grid.
- The dashboard is otherwise unchanged.

## v1.18 (2026-11-12)
- New logo "brain chart": a brain outline whose neurons are the points of a rising chart. New `icons/wealthview.ico` (16 to 256 px) and `icons/wealthview.png`, new installer corner image, new README banner (`assets/banner.png`). No code change.

## v1.17 (2026-11-12)
- Ask bar is now the last item of the centre column (no more overlay on the network map); the ring shrinks on short screens (minimum 12 rem). Mic and Ask buttons are stacked.
- Ask: `max_tokens` raised from 900 to 4096 and `timeout_s` set to 180, because thinking models spend the allowance on reasoning; empty replies now give a clear message plus a "Details:" line instead of "No answer."
- Pop-ups are half the screen wide (52 rem to 98 vw) and as tall as their content.
- Venture-fund overview shows companies in 4 rows.
- Installers: password minimum is 4 characters; two editions (public, private) from one codebase.

## v1.16 (2026-11-11)
- Windows installers (Inno Setup wizard) and an adaptive dashboard: `profile.json` decides which boxes a given installation shows.
- Source-plugin registry with a generic CSV column mapper; free-text password instead of a numeric PIN.
- Public payload built from an allowlist and checked by a leak scan before every release.
- First-refresh logo lookup from the user's own merchants, with a fail-closed privacy filter.

## v1.15 (2026-11-11)
- Cash-flow period selector and Sankey pop-up; editable category rules.
- Ask box knows the whole portfolio and can search the web using search words only.
- German tax model: full basic allowance, section 32a tariff, Günstigerprüfung, sale tax on owner-occupied property.

## v1.08 to v1.14
- Local SQLite database filled automatically from monthly downloads, folder watcher, "Over time" insights, Ask box on a local model, deny-by-default API gate, audit log, layered package layout, type annotations.

## v1.00 to v1.07
- Dashboard, local server, refresh pipeline, position pop-ups with research, wealth-manager analysis, Coinbase cost basis, world map of the app's own connections.
