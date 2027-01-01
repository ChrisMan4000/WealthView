<h1 align="center">
  <img src="assets/banner.gif" alt="WealthView" width="720">
</h1>

<p align="center"><em>Your whole portfolio in one Iron-Man-style dashboard. Local-first, read-only, no cloud.</em></p>

<p align="center">
  <a href="docs/screenshots/01-hud.png"><img src="docs/screenshots/01-hud.png" alt="WealthView dashboard at 5120x1440 (demo mode, invented numbers)" width="100%"></a>
  <br><sub>The dashboard at 5120x1440. Click the image to see it full size.</sub>
</p>

> All screenshots in this repository show **demo mode** (v1.41) with invented numbers, invented companies and drawn logos.

---

## 🧭 What is WealthView?

WealthView aggregates bank accounts, securities, crypto, private-equity holdings and real estate into one live dashboard that runs **on your own PC**. It is a small Python program (standard library only) that serves a single HTML page on `127.0.0.1`; your files are read, never changed, and your balances never leave the machine.

It is the sibling of [IronMan-JARVIS](https://github.com/ChrisMan4000/IronMan-JARVIS): same HUD look, same local-first spirit.

<p align="center">
  <a href="https://github.com/ChrisMan4000/WealthView/releases/latest/download/WealthView-Installer.exe">
    <img src="docs/download-button.svg" alt="Install WealthView (download WealthView-Installer.exe for Windows)" width="350">
  </a>
  <br>
  <sub><a href="https://github.com/ChrisMan4000/WealthView/releases">all releases</a> &middot; SHA-256 below</sub>
</p>
<p align="center">
  <img alt="version" src="https://img.shields.io/badge/version-v1.46-0a84ff?style=flat-square">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-brightgreen?style=flat-square">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows-0078d4?style=flat-square&logo=windows">
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white">
  <img alt="dependencies" src="https://img.shields.io/badge/dependencies-none-orange?style=flat-square">
  <img alt="javascript" src="https://img.shields.io/badge/frontend-vanilla%20JS-f7df1e?style=flat-square&logo=javascript&logoColor=black">
  <img alt="sqlite" src="https://img.shields.io/badge/database-SQLite-003b57?style=flat-square&logo=sqlite&logoColor=white">
  <img alt="local first" src="https://img.shields.io/badge/local--first-no%20cloud-2ea44f?style=flat-square&logo=homeassistant&logoColor=white">
  <a href="#-code-quality"><img alt="desloppify score" src="https://img.shields.io/badge/desloppify-82.7%20(strict%2078.7)-7a8f45?style=flat-square"></a>
  <img alt="tested in germany" src="https://img.shields.io/badge/tested%20in-Germany%20only-dd0000?style=flat-square">
</p>

## ⬇️ Download

| | |
|---|---|
| **[WealthView-Installer.exe](https://github.com/ChrisMan4000/WealthView/releases/latest/download/WealthView-Installer.exe)** | Windows setup wizard (Inno Setup), v1.46, about 3.0 MB |
| SHA-256 | `ce58f7883bbdf7ffdd17c22078c56aa3939a8e59494ef8bfbbb63b71a8713bf2` |

The wizard checks your PC (Python 3.10+, optional LM Studio for the Ask box), asks which folders hold your bank exports, your residence (for the tax estimate) and a password (4 to 1024 characters), and adds a desktop shortcut. It appears in *Windows Settings > Apps*; uninstall can keep or delete your data. The public edition contains **no personal data**.

> 🇩🇪 **Tested only in Germany.** WealthView has been used and tested only with German bank exports (German Bank CSVs), German locale and number formats, EUR and German tax rules. Other countries, banks and currencies may need adjustments.

## ✨ Features

- 💰 **Gross and net assets** in a live ring, with change since first investment per asset class
- 📈 **Over time:** daily recorded history, saved-vs-market split, spending against your own norm, recurring costs
- 📊 **Securities:** positions, buys/sells on the price chart, rule-based meta-score, news; allocation by type, theme, country, sector, currency
- 🚀 **Private equity:** venture-fund capital account and company pop-ups, crowd investments valued at cost
- 🪙 **Crypto:** Coinbase balances with FIFO cost basis (view-only API key)
- 💸 **Cash flow:** categories you can fix with editable rules, Sankey pop-up, unusual-booking alerts
- 🛒 **Groceries:** spending on online grocery orders by group, product and order frequency, with a product filter and an optional direct link to Knuspr (sign-in on Knuspr's own page, read only; shown when order data is in the database; the demo has invented orders)
- 🧮 **Portfolio analysis:** performance, risk, exposure, liquidity, tax (Germany), costs and income
- 💬 **Ask your data:** questions answered by a free local model that writes read-only queries, run through [LM Studio](https://lmstudio.ai): download any of the latest open-source LLMs from Meta, Google, Microsoft, OpenAI, Alibaba or Mistral and use them at no cost
- 🌐 **Network map:** every outbound connection WealthView itself makes, host and time only
- 🛡️ **Insurances:** active contracts from your insurance folder with logo, timeline and monthly cost, a reminder two weeks before one ends, and a summary of what is included and excluded (local model optional)
- 🔔 **Update reminder** chip when new bank exports are due, automatic import of new files
- 🙈 **Privacy blur**, demo mode, keyboard shortcuts (P blur, R refresh, F fullscreen, Esc close)

## 🖼️ Screenshots

Every box and pop-up below is zoomed in so the text is readable. All data is invented demo data.

**Insurances**: active contracts with timeline and cost per month; the orange row ends within two weeks. Click one for the summary and what is included / excluded.

<p align="center"><a href="docs/screenshots/10-insurance.png"><img src="docs/screenshots/10-insurance.png" alt="Insurance box (demo, invented insurers)" width="70%"></a></p>
<p align="center"><a href="docs/screenshots/11-insurance-popup.png"><img src="docs/screenshots/11-insurance-popup.png" alt="Insurance pop-up: summary, included, excluded" width="70%"></a></p>

**Heatmap**: every panel with a **▦ Heat** button turns into a heatmap (here: securities, colour = gain against cost, size = current value).

<p align="center"><a href="docs/screenshots/05-heatmap.png"><img src="docs/screenshots/05-heatmap.png" alt="Securities heatmap" width="100%"></a></p>

**Cash flow**: where your money goes, from income through categories down to payees.

<p align="center"><a href="docs/screenshots/06-cash-flow.png"><img src="docs/screenshots/06-cash-flow.png" alt="Cash flow Sankey" width="100%"></a></p>

**Groceries**: spend over time, by group and by product; click a product to see only it in the chart.

<p align="center"><a href="docs/screenshots/12-groceries.png"><img src="docs/screenshots/12-groceries.png" alt="Groceries pop-up (demo, invented orders)" width="100%"></a></p>

<table>
  <tr>
    <td width="50%"><a href="docs/screenshots/03-securities.png"><img src="docs/screenshots/03-securities.png" alt="Securities box"></a><br><sub>Securities: positions, gain, live quotes</sub></td>
    <td width="50%"><a href="docs/screenshots/04-position.png"><img src="docs/screenshots/04-position.png" alt="Position pop-up"></a><br><sub>Position pop-up: buys on the chart, meta-score, news</sub></td>
  </tr>
  <tr>
    <td colspan="2"><a href="docs/screenshots/02-over-time.png"><img src="docs/screenshots/02-over-time.png" alt="Over time"></a><br><sub>Over time: recorded history, saved vs market, spending against your norm</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="docs/screenshots/07-example-fund.png"><img src="docs/screenshots/07-example-fund.png" alt="Venture fund overview"></a><br><sub>Venture-fund portfolio overview</sub></td>
    <td width="50%"><a href="docs/screenshots/08-analysis.png"><img src="docs/screenshots/08-analysis.png" alt="Portfolio analysis: performance"></a><br><sub>Portfolio analysis: performance</sub></td>
  </tr>
  <tr>
    <td colspan="2"><a href="docs/screenshots/09-risk.png"><img src="docs/screenshots/09-risk.png" alt="Portfolio analysis: risk"></a><br><sub>Portfolio analysis: risk, drawdown, correlation, stress test</sub></td>
  </tr>
</table>

## 🧹 Code quality

The code was cleaned up with [desloppify](https://github.com/peteromallet/desloppify), a code-quality scanner for AI-assisted code: duplicated code, unclear names, unsafe patterns and weak tests are scored, fixed and re-scored. The suite has hundreds of automated tests and the code is checked with mypy, pyflakes and bandit.

<p align="center"><img src="docs/desloppify-scorecard.png" alt="Desloppify score 82.7, strict 78.7" width="90%"></p>

## 🔒 Privacy

- Runs on `127.0.0.1:8780` only and checks the `Host` header; nothing is reachable from other computers.
- Your source folders (bank exports, PayPal, reports) are **only read, never changed**.
- WealthView does make outbound calls (full list in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#10-outbound-connections-and-network-log)): market data (Yahoo Finance), headlines (Google News), company facts (Wikidata and company websites), inflation data (Eurostat), a server-location lookup (ip-api.com), web searches only when the Ask box asks for one, Coinbase if you add a view-only key, Knuspr if you connect it, pypi.org once during setup (bank sync package), and **logo lookups that send merchant domains and coin symbols to icon services**. Set `"logo_lookup": false` in `config.json` to switch the logo lookups off. Only hosts and times are logged, never content.
- Access is protected by a password stored as a salted PBKDF2 hash. The installer asks for 4 to 1024 characters; `python server.py --set-pin` accepts any non-empty password, so choose a strong one. It is a convenience lock: the local database `wealthview.db` is **not encrypted**.
- No transactions are possible; WealthView cannot move money.
- Tax estimates cover Germany only. Rule-based hints are not financial or tax advice.

## 🛠️ Run from source

Python 3.10+ and nothing else (Node.js 18+ only for the optional Coinbase balances):

```powershell
copy config.default.json config.json
python server.py --set-pin      # sets your password (asked twice, hidden)
python server.py                # then open http://127.0.0.1:8780/
```

Demo mode (invented numbers) works without a password; click **Real numbers** to unlock your data. Settings live in `config.json`; defaults are documented in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 📚 Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): technical architecture (layers, data flow, security model)
- [`CHANGELOG.md`](CHANGELOG.md): what changed per version

## 🤝 Contributing

Issues and pull requests are welcome. Please never attach real bank exports, balances or screenshots of real data; use demo mode for screenshots.

## 📄 License

[MIT](LICENSE) © ChrisMan4000

<p align="center">
  <a href="https://www.buymeacoffee.com/ChrisCathode"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20Beer&emoji=&slug=ChrisCathode&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a Beer"></a>
</p>
