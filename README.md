# docpull

Pulls a company's public SEC documents into one organized folder:

| Folder | What | Source |
|---|---|---|
| `10-K/`, `10-Q/` | Annual and quarterly reports | EDGAR, last N years |
| `20-F/`, `40-F/` | Foreign issuer annual reports. For 40-F, the AIF, financial statements and MD&A exhibits are pulled and named | EDGAR, last N years |
| `6-K/` | Foreign issuer results releases, MD&A and interim financials. Other 6-Ks (notices, proxy material) are skipped | EDGAR, last N years |
| `Earnings Releases/` | EX-99 exhibits of 8-Ks filed under Item 2.02 | EDGAR, last N years |
| `Indentures/` | Base and supplemental indentures, officer's certificates setting note terms | See below |
| `Credit Agreements/` | Credit and loan agreements, amendments, intercreditor and collateral agreements | See below |
| `Transcripts/`, `Presentations/` | Earnings call and conference transcripts, investor presentations | Company website (see below) |
| `index.csv` | Every document with source (EDGAR or company website), form, dates, description, URL, download status and the date it was first pulled | |
| `new_documents.csv` | Documents the latest pull added to the folder | |
| `not_found.csv` | Debt documents the company lists as material contracts that were not found anywhere | 40-F filers only |

Files are saved as PDF (default) or as the original HTML.

## How debt documents are found

1. **Latest 10-K / 20-F / 40-F exhibit index.** The SEC has required hyperlinked exhibit indexes since 2017, including for exhibits incorporated by reference. So this index links to every material indenture and credit agreement still in force, even ones filed 10+ years ago. This is the main source.
2. **10-Qs filed after that annual report.** Same parsing, which picks up new debt docs filed with a 10-Q.
3. **8-Ks filed after the latest periodic report** under Item 1.01 or 2.03. EX-4 and EX-10 exhibits are classified from their opening text when EDGAR's description is generic.
4. **6-Ks** (foreign issuers). Exhibits whose title is an indenture or credit agreement.

Foreign issuers that file 40-F or 20-F (e.g. Canadian MJDS filers) often leave indentures out of the annual report. For them, two more EDGAR sources are searched across the company's full filing history:

5. **Registration statements (F-10, F-9, F-3, F-4, F-1).** Their hyperlinked exhibit lists, plus the indenture attached as Exhibit 7.1 (F-9/F-10) or 4.x (F-1/F-3/F-4).
6. **6-Ks filed within 30 days after a prospectus supplement (SUPPL, 424B2, 424B5).** Executed base and supplemental indentures are usually filed then, at closing.

Names come from the document's cover page where possible, e.g. `2012-08-08 Fifth Supplemental Indenture - 2.500% Notes due 2018, 3.750% Notes due 2023, 5.400% Notes due 2043.pdf`. Unexecuted templates from shelf registrations are prefixed `Form of`.

## Canadian companies: EDGAR, then the company website, then a "not found" report

For 40-F and 20-F filers the tool searches in this order:

1. **EDGAR**, as above.
2. **The company's website.** The address is taken from the Annual Information Form (AIF). The investor pages are crawled (same domain, robots.txt respected, 1 request per second, at most 80 pages) for transcripts, presentations, indentures and credit agreements. Reports already pulled from EDGAR are not downloaded again.
3. **A "not found" report.** Every AIF has a required Material Contracts section listing the contracts that are material and still in effect. Indentures and credit agreements in that list are matched by date against what steps 1 and 2 found. Anything unmatched is printed and written to `not_found.csv`, pointing you to SEDAR+.

SEDAR+ itself is not searched. It has no API, and its terms of use prohibit automated access.

`--site https://company.com/investors/` searches a website for any company, including US ones. `--no-site` skips the website.

### Canadian companies that are not on EDGAR

Companies listed only in Canada (e.g. Dye & Durham) have no EDGAR filings. Pass the name and the investor website:

```bash
docpull "Dye & Durham" --site https://dyedurham.com/investors/
```

Everything then comes from the website: AIF, MD&A, financial statements, press releases, circulars, presentations and transcripts. The not-found check reads the latest AIF PDF posted on the site.

Ticker lookup only knows US tickers. A Canadian ticker can match an unrelated US company (`DND` resolves to DND Technologies Inc.). The tool warns when the matched company has no recent filings. Use the company name for Canadian-only issuers.

## Setup

```bash
pip install -e .
```

```bash
playwright install chromium
```

SEC requires every automated request to identify you with a name and email. Set it once:

```bash
export SEC_USER_AGENT="Your Name your.email@example.com"
```

## Windows: double-click to run

1. Install Python 3.10+ from python.org/downloads. On the first installer screen, tick **"Add python.exe to PATH"**.
2. Download this repository as a ZIP and unzip it.
3. Double-click **`Start Document Puller.bat`**. The first run installs everything (a few minutes, needs internet). Later runs start straight away.
4. A browser tab opens with the form. Keep the black window open while you use it. Closing it stops the tool.

## Web page (no command line)

```bash
docpull-web
```

This opens a page in your browser with a form: company, optional investor website, how far back, and checkboxes for debt documents and earnings releases. Click **Pull documents**, watch the progress log, then click **Download zip**. The results page also lists any debt documents to look up on SEDAR+.

- If `SEC_USER_AGENT` is not set, the page asks for your name and work email once and remembers it in the browser.
- If a name matches several companies, the page shows them as buttons to pick from.
- **Save into folder** (optional): the full path of a folder on your computer, e.g. `C:\Filings`. Documents go straight into it and only new ones are downloaded (see "Repeat pulls" below). The page remembers the folder. Leave it blank to get a zip of everything instead. It only works when the page runs on your own computer, not with `--host 0.0.0.0` from another machine.
- One pull runs at a time. A second request waits for the first to finish.
- Pulls are kept in `output/web/` for 7 days, then deleted the next time the page is started.
- By default only the computer running it can open the page. `docpull-web --host 0.0.0.0` lets others on the network use it at `http://<computer-name>:8765/`. There is no login, so only do this on a trusted internal network, and check with IT first.

## Usage

```bash
docpull CVNA
```

```bash
docpull AAPL MSFT TECK --years 5 --out ~/Documents/filings
```

Other inputs and options:

- Private SEC filers without a ticker: pass the company name (`docpull "Univision Holdings"`) or the CIK (`docpull 1640579`). If a name matches several entities, the candidates and their CIKs are printed.
- `--dry-run` lists what would be downloaded.
- `--format html` keeps the original files (faster, no browser needed).
- `--forms 10-K,10-Q` limits periodic forms.
- `--no-earnings` and `--no-debt` skip those categories.

## Repeat pulls: only new documents

Pull again into the same folder (web page: same **Save into folder**; command line: same `--out`) and only documents not pulled before are downloaded.

- **How it knows.** Each document's source URL is recorded in the company folder's `index.csv`. A later pull skips every URL already there.
- **Which folder.** Give either the folder that holds your company folders (e.g. `C:\Filings`, which then gets `C:\Filings\CVNA - CARVANA CO`) or a company folder itself, such as one unzipped from an earlier pull. A folder holding another company's documents is refused.
- **Moved or renamed files.** A file moved to another subfolder is found by name. A file that was renamed or deleted is not downloaded again either. It is marked `pulled before, not in folder` in `index.csv`. To get it back, delete its row from `index.csv` and pull again.
- **Failed downloads** are retried on the next pull.
- **What is new.** The results page and console list the new files. `new_documents.csv` lists them too and is replaced on each pull. `index.csv` has a `first_pulled` date for every document.
- **Older documents stay listed.** Rows for documents now outside the lookback window are kept in `index.csv`.

## Known limitations

- **Research reports and earnings call transcripts are not included.** They are licensed content. Adding them requires API access from a vendor (e.g. Bloomberg, S&P Capital IQ) and is not built yet.
- **144A-for-life and private-company debt docs** are generally not on EDGAR and cannot be pulled.
- **Annual reports filed before 2017** have no hyperlinked exhibit index, so older debt docs need the 8-K scan or a manual check. A warning is printed when an annual report has no hyperlinks.
- **Debt docs for foreign issuers come from full history, not just what is in force.** Indentures for notes that have since been repaid are included. Check maturities before relying on a document.
- **Foreign issuers' credit agreements** are often not filed on EDGAR at all. Canadian issuers usually file them on SEDAR+ only, when they file them at all.
- **Canadian SEDAR+ filings** are not searched (no API; terms prohibit automated access). `not_found.csv` lists the debt documents to look up there manually.
- **The not-found check covers debt documents listed in the AIF only.** A supplemental indenture is not checked individually when the AIF lists it together with its base indenture. Items without a date cannot be matched and are always reported.
- **Company websites vary.** The crawl uses link text and file names, so a site that labels documents oddly or loads them with JavaScript may return little. Website documents are filtered by the year in their file name or link text, not exact date. Files with no year in the name fall back to the upload folder's year, so a few older documents can slip into the window.
- **AIF items without their own date are always reported as not found**, even if a matching document was found. Many AIFs (e.g. Dye & Durham's) describe contracts by name only, so there is nothing reliable to match on.
- Classification uses keyword rules. Unusual titles can be missed or misfiled. `index.csv` lists the source URL for every file so you can check.

## Tests

```bash
pip install -e ".[dev]"
```

```bash
pytest
```
