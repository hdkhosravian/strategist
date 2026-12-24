"""Measured data for any question: the model names what to measure, code measures it.

A desk (desks.py) knows its field. For every other question, and next to a desk, the strong model picks services from the
catalogue below and gives each its subject. Code builds the address from that subject, reads the public data and computes
the figures. The model never supplies an address, and a subject that does not fit the service's pattern is refused.

Every service here is free, needs no key and answered from the owner's network on 2026-12-22.
"""
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import quote

from . import desks, market_desk
from .desks import _json, _section

MAX_PULLS = 8
TOPIC = r"[^\W_][\w .,'/+-]{1,90}"


def world_bank(country, indicator, today):
    url = f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}?format=json&per_page=70"
    rows = _json(url)[1]
    points = sorted((int(r["date"]), r["value"]) for r in rows if r["value"] is not None)
    name, place, (year, last) = rows[0]["indicator"]["value"], rows[0]["country"]["value"], points[-1]
    before = [f"{y}: {v:,.4g}" for n in (1, 5, 10) for y, v in [next(((y, v) for y, v in reversed(points) if y <= year - n), (None, None))] if y]
    high, low = max(points, key=lambda p: p[1]), min(points, key=lambda p: p[1])
    return _section(f"{name}, {place}", url, f"{year}-12-31", [
        f"World Bank, {name}, {place}: {year}: {last:,.4g}; earlier {'; '.join(before) or 'not reported'}. Highest since {points[0][0]}: {high[1]:,.4g} "
        f"({high[0]}); lowest: {low[1]:,.4g} ({low[0]})."])


def research(topic, _, today):
    # The best title matches first, then the most cited among them: sorting everything by citations brings famous papers on other subjects.
    url = f"https://api.crossref.org/works?query.title={quote(topic)}&rows=40&select=title,issued,is-referenced-by-count,DOI,container-title"
    works = sorted(_json(url)["message"]["items"], key=lambda w: -w.get("is-referenced-by-count", 0))[:6]
    lines = [f"Crossref, the 40 scholarly works whose titles match '{topic}' best; the most cited of them show what the field builds on, not what is right:"]
    for work in works:
        year = ((work.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        lines.append(f"- {(work.get('title') or ['untitled'])[0][:170]} ({(work.get('container-title') or ['-'])[0][:80]}, {year}): cited "
                     f"{work.get('is-referenced-by-count', 0):,} times, https://doi.org/{work['DOI']}")
    return _section(f"Scholarly work on {topic}", url, today, lines)


def medical_papers(topic, _, today):
    base = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=lite&query="
    words = " AND ".join(re.findall(r"[^\W_]{3,}", topic))           # every word in the title or the abstract, or famous papers on other subjects lead
    topic_query = f"TITLE_ABS:({words})"
    count = lambda extra="": _json(base + quote(topic_query + extra) + "&pageSize=1")["hitCount"]
    top = _json(base + quote(topic_query) + "&pageSize=5&sort=CITED%20desc")["resultList"]["result"]
    trials, reviews = count(' AND PUB_TYPE:"Randomized Controlled Trial"'), count(' AND PUB_TYPE:"Meta-Analysis"')
    recent = count(f" AND FIRST_PDATE:[{today.year - 3}-01-01 TO {today}]")
    lines = [f"Europe PMC, papers that match '{topic}': {count():,} in all; randomised trials {trials:,}; meta-analyses {reviews:,}; since {today.year - 3}: "
             f"{recent:,}. The most cited:"]
    lines += [f"- {r.get('title', '')[:170]} ({r.get('journalTitle', '-')}, {r.get('pubYear', '-')}): cited {r.get('citedByCount', 0):,} times, "
              f"https://europepmc.org/article/{r.get('source', 'MED')}/{r['id']}" for r in top]
    return _section(f"Medical literature on {topic}", base + quote(topic_query), today, lines)


def clinical_trials(condition, treatment, today):
    base = "https://clinicaltrials.gov/api/v2/studies?countTotal=true&query.cond=" + quote(condition) + (f"&query.intr={quote(treatment)}" if treatment else "")
    count = lambda status: _json(f"{base}&pageSize=1&filter.overallStatus={status}&fields=NCTId")["totalCount"]
    done = _json(f"{base}&pageSize=5&filter.overallStatus=COMPLETED&sort=EnrollmentCount:desc"
                 "&fields=NCTId,BriefTitle,EnrollmentCount,PrimaryCompletionDate,HasResults")
    lines = [f"ClinicalTrials.gov, {condition}{' with ' + treatment if treatment else ''}: {done['totalCount']:,} completed studies, {count('RECRUITING'):,} recruiting. "
             "The largest completed:"]
    for study in done["studies"]:
        part = study["protocolSection"]
        people = (part.get("designModule") or {}).get("enrollmentInfo", {}).get("count")
        lines.append(f"- {part['identificationModule']['briefTitle'][:170]}: {people if people is None else format(people, ',')} participants, completed "
                     f"{((part.get('statusModule') or {}).get('primaryCompletionDateStruct') or {}).get('date', 'date not given')}, results "
                     f"{'posted' if study.get('hasResults') else 'not posted'}, https://clinicaltrials.gov/study/{part['identificationModule']['nctId']}")
    return _section(f"Clinical trials, {condition}{' with ' + treatment if treatment else ''}", base, today, lines)


def drug_label(name, _, today):
    url = f"https://api.fda.gov/drug/label.json?search=openfda.generic_name:%22{quote(name)}%22&limit=1"
    label = _json(url)["results"][0]
    part = lambda key, size=700: " ".join(label.get(key) or [])[:size]
    organ = re.findall(r"[^.]*\b(?:renal|kidney|eGFR|hepatic|liver)\b[^.]*\.", part("dosage_and_administration", 9000) + " " + part("contraindications", 4000))[:6]
    stamp = label.get("effective_time", "")
    lines = [f"US prescribing label of {name} (openFDA), version of {stamp or 'unknown date'}. A label is binding in the United States; other countries may differ."]
    lines += [f"{title}: {part(key)}" for title, key in (("Boxed warning", "boxed_warning"), ("Contraindications", "contraindications"),
                                                         ("Dosage", "dosage_and_administration")) if label.get(key)]
    lines += ["Kidney and liver limits in the label: " + " ".join(s.strip() for s in organ)] if organ else []
    return _section(f"Prescribing label of {name}", url, f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}" if len(stamp) == 8 else today, lines)


def fx(base, other, today):
    url = f"https://api.frankfurter.app/{today - timedelta(days=400)}..?from={base}&to={other}"
    rates = sorted((date.fromisoformat(day), values[other]) for day, values in _json(url)["rates"].items())
    (last_day, last), past = rates[-1], lambda days: next(v for d, v in reversed(rates) if d <= rates[-1][0] - timedelta(days=days))
    year = [v for d, v in rates if d >= last_day - timedelta(days=365)]
    return _section(f"{base} in {other}", url, last_day, [
        f"Reference rate of the European Central Bank, 1 {base} in {other}: {last:,.5g} on {last_day}; 30 days {last / past(30) - 1:+.1%}, 90 days "
        f"{last / past(90) - 1:+.1%}, one year {last / past(365) - 1:+.1%}; range of the year {min(year):,.5g} to {max(year):,.5g}."])


def stock(ticker, _, today):
    bars = None
    for kind in ("stocks", "etf"):
        bars = desks._quiet(market_desk.fund_history, ticker, 3, today, kind)
        if bars and len(bars) >= 260:
            break
    close, volume = [b[4] for b in bars], [b[5] for b in bars]
    move = lambda n: close[-1] / close[-1 - n] - 1
    usual = statistics.stdev(b / a - 1 for a, b in zip(close[-121:], close[-120:]))
    side = lambda n: "above" if close[-1] > statistics.mean(close[-n:]) else "below"
    return _section(f"Price and volume of {ticker}", f"https://www.nasdaq.com/market-activity/{kind}/{ticker.lower()}/historical", bars[-1][0], [
        f"{ticker} (Nasdaq data, closes not adjusted for dividends): {close[-1]:,.2f} on {bars[-1][0]}; 5 days {move(5):+.1%}, 20 days {move(20):+.1%}, 60 days "
        f"{move(60):+.1%}, 250 days {move(250):+.1%}; a usual day moves {usual:.1%}; {side(50)} its 50-day and {side(200)} its 200-day average; 52-week range "
        f"{min(b[3] for b in bars[-252:]):,.2f} to {max(b[2] for b in bars[-252:]):,.2f}; volume of the last 5 days "
        f"{statistics.mean(volume[-5:]) / statistics.mean(volume[-61:-1]):.2f} times the 60-day average."])


def github(repo, _, today):
    url = f"https://api.github.com/repos/{repo}"
    r = _json(url)
    return _section(f"Repository {repo}", url, (r.get("pushed_at") or str(today))[:10], [
        f"GitHub {repo}: {r['stargazers_count']:,} stars, {r['forks_count']:,} forks, {r['open_issues_count']:,} open issues and pull requests; created "
        f"{r['created_at'][:10]}, last push {(r.get('pushed_at') or '?')[:10]}; licence {(r.get('license') or {}).get('spdx_id') or 'none stated'}"
        f"{'; archived, no longer maintained' if r.get('archived') else ''}."])


def npm(package, _, today):
    url = "https://api.npmjs.org/downloads/point/{}/" + quote(package, safe="@/")
    week, month, year = (_json(url.format(span))["downloads"] for span in ("last-week", "last-month", "last-year"))
    return _section(f"npm package {package}", url.format("last-month"), today, [
        f"npm downloads of {package}: last week {week:,}, last month {month:,}, last year {year:,}. The last month ran at {month * 12 / year:.2f} times the "
        "yearly pace. Downloads include build machines, so they show use in projects, not the number of people."])


def pypi(package, _, today):
    url = f"https://pypistats.org/api/packages/{quote(package)}/recent"
    d = _json(url)["data"]
    return _section(f"PyPI package {package}", url, today, [
        f"PyPI downloads of {package}: last day {d['last_day']:,}, last week {d['last_week']:,}, last month {d['last_month']:,}. Downloads include build "
        "machines, so they show use in projects, not the number of people."])


# name: (what it measures and what its subject is, pattern of the subject, pattern of the detail, function)
SERVICES = {
    "world_bank": ("a yearly official figure of a country. subject: its ISO3 code, such as IRN or DEU. detail: the World Bank indicator code, such as "
                   "FP.CPI.TOTL.ZG (inflation), NY.GDP.MKTP.KD.ZG (growth), NY.GDP.PCAP.CD (income per head), SL.UEM.TOTL.ZS (unemployment), SP.POP.TOTL "
                   "(population), PA.NUS.FCRF (official exchange rate), FR.INR.LEND (lending rate)", r"[A-Z]{3}", r"[A-Z0-9.]{4,40}", world_bank),
    "research": ("how much scholarly work exists on a topic in any field, and which works are cited most. subject: the topic as it would stand in the "
                 "title of a paper, one to five words", TOPIC, "", research),
    "medical_papers": ("how many papers, randomised trials and meta-analyses exist on a medical question, and the most cited. subject: condition and "
                       "treatment, such as empagliflozin chronic kidney disease", TOPIC, "", medical_papers),
    "clinical_trials": ("registered clinical studies: how many are completed or recruiting, and the largest. subject: the condition. detail: the treatment, "
                        "or nothing", TOPIC, rf"(?:{TOPIC})?", clinical_trials),
    "drug_label": ("the official US prescribing label of a drug: boxed warning, contraindications, dosage, kidney and liver limits. subject: the generic "
                   "name, such as metformin", r"[A-Za-z][A-Za-z -]{2,60}", "", drug_label),
    "fx": ("an exchange rate over the last year, for the currencies the European Central Bank quotes (not the rial). subject: one currency code, such as "
           "USD. detail: the other, such as EUR", r"[A-Z]{3}", r"[A-Z]{3}", fx),
    "stock": ("price and volume of a share or fund listed in the United States over three years. subject: the ticker, such as AAPL", r"[A-Z][A-Z.]{0,5}", "", stock),
    "github": ("how alive a software project is: stars, open issues, last push, licence. subject: owner/name, such as python/cpython",
               r"[\w.-]{1,60}/[\w.-]{1,80}", "", github),
    "npm": ("how much a JavaScript package is used. subject: the package name", r"@?[\w.-]{1,80}(?:/[\w.-]{1,80})?", "", npm),
    "pypi": ("how much a Python package is used. subject: the package name", r"[\w.-]{1,80}", "", pypi),
}


def catalogue():
    return "\n".join(f"- {name}: {text}." for name, (text, *_) in SERVICES.items())


def run(pulls, today=None):
    """Sections for the pulls the model asked for. A pull that does not fit its service, or a service that does not answer,
    is named in `missing`. None when nothing was asked for."""
    today, jobs, missing = today or date.today(), {}, []
    for pull in pulls[:MAX_PULLS]:
        name, subject, detail = pull.get("service"), str(pull.get("subject") or "").strip(), str(pull.get("detail") or "").strip()
        spec = SERVICES.get(name)
        if not spec or not re.fullmatch(spec[1], subject) or not re.fullmatch(spec[2], detail):
            missing.append(f"{name} {subject[:40]} {detail[:40]}: not a pull this service can make")
        else:
            jobs[f"{name} {subject} {detail}".strip()] = (spec[3], subject, detail)
    if not jobs:
        return dict(sections=[], missing=missing) if missing else None
    with ThreadPoolExecutor(len(jobs)) as pool:
        found = dict(zip(jobs, pool.map(lambda job: desks._quiet(job[0], job[1], job[2], today), jobs.values())))
    old = {label: s["observed"][:4] for label, s in found.items() if s and s["observed"][:4].isdigit() and int(s["observed"][:4]) < today.year - 3}
    return dict(sections=[s for label, s in found.items() if s and label not in old],
                missing=missing + [f"{label}: no answer" for label, s in found.items() if not s]
                + [f"{label}: the newest figure is of {year}, too old to use" for label, year in old.items()])
