"""Daily pull: fetch public new-grad listings, keep open CS roles, write jobs.json.
Usage: python3 pull.py jobs.json     (exits non-zero, writing nothing, if the data looks wrong)"""
import hashlib, html, json, re, sys, time, collections, subprocess

BASE = "https://raw.githubusercontent.com/%s/dev/.github/scripts/listings.json"
SOURCES = [("SimplifyJobs/New-Grad-Positions", True), ("vanshb03/New-Grad-2027", False)]  # (repo, required)
TABLES = ["speedyapply/2027-SWE-College-Jobs", "speedyapply/2027-AI-College-Jobs"]  # Markdown tables, some rows with pay
MAX_AGE_DAYS = 90
MIN_ROLES = 60
MAX_PER_COMPANY = 12  # so one employer with hundreds of posts cannot swamp the list

# Only these employers are kept. Edit freely: one name per comma, "Name=alias=alias" for other spellings.
# Tier 1: household-name tech, leading AI labs and top quant and finance firms.
TIER1 = """Google=Alphabet=Google DeepMind=DeepMind=YouTube, Apple, Microsoft=GitHub=LinkedIn, Amazon=Amazon Web Services=AWS=Twitch, Meta=Meta Platforms=Facebook,
Netflix, NVIDIA, Tesla, SpaceX, OpenAI, Anthropic, xAI, Databricks, Stripe, Palantir=Palantir Technologies, Uber, Airbnb, DoorDash, Lyft, Snap=Snapchat, Pinterest, Reddit, Spotify,
TikTok, ByteDance, Salesforce=Slack=Tableau, Adobe, Oracle, IBM=Red Hat, Intel, AMD=Advanced Micro Devices, Qualcomm, Cisco=Cisco Systems=Splunk, Broadcom=VMware, Atlassian, Snowflake,
Cloudflare, Datadog, MongoDB, ServiceNow, Workday, Intuit, PayPal=Simility a Paypal Service=Venmo, Block=Square=Cash App, Coinbase, Robinhood, Visa, Mastercard, Figma, Notion, Dropbox, Roblox,
Electronic Arts=EA, Nintendo=Nintendo of America, Sony=PlayStation=Sony Interactive Entertainment, Riot Games, Epic Games, Activision Blizzard=Activision=Blizzard Entertainment, Waymo, Samsung=Samsung Electronics=Samsung Research America, Shopify,
Zoom, Discord, Scale AI, Ramp, Plaid, Instacart, Perplexity AI=Perplexity, Mistral AI=Mistral, Rivian, X Development, Anduril=Anduril Industries,
Jane Street, Citadel=Citadel Securities, Two Sigma, Hudson River Trading, Jump Trading, D. E. Shaw=The D. E. Shaw Group=D E Shaw Research, Optiver, IMC Trading=IMC, DRW, Susquehanna International Group=Susquehanna=SIG,
Tower Research Capital, Five Rings, Akuna Capital, Point72, Millennium=Millennium Management, Bridgewater Associates, G-Research, Flow Traders,
Goldman Sachs, JPMorgan Chase=JP Morgan=J.P. Morgan=JPMorganChase=JPMorgan Chase & Co, Morgan Stanley, Capital One, Bloomberg, BlackRock, Blackstone, American Express, Disney=The Walt Disney Company=Walt Disney"""
# Tier 2: large, long-established or publicly traded employers with real engineering organisations.
TIER2 = """Dell Technologies=Dell, HP=HP Inc., Hewlett Packard Enterprise=HPE=Hewlett Packard, Micron Technology=Micron, Texas Instruments, Analog Devices, Applied Materials, KLA, Lam Research, ASML, Marvell=Marvell Technology,
NXP Semiconductors=NXP, Microchip Technology, GlobalFoundries, Arm, Synopsys, Cadence Design Systems=Cadence, Keysight Technologies=Keysight, Western Digital, Seagate Technology=Seagate, NetApp, Pure Storage, Nutanix, Super Micro Computer=Supermicro,
SAP, Siemens, Philips, Nokia, Ericsson, Hitachi, Bosch, Palo Alto Networks=Cortex by Palo Alto Networks, Fortinet, CrowdStrike, Zscaler, Okta, Rubrik, Trend Micro, Sophos,
Twilio, HubSpot, Autodesk, Zillow, Expedia Group=Expedia, Booking.com=Booking Holdings, eBay, Etsy, Wayfair, Chewy, Yelp, Duolingo, Affirm, SoFi, Chime, Toast, GitLab, Elastic, Confluent, HashiCorp, Asana, Box, DocuSign, Veeva Systems, Procore Technologies=Procore,
C3.ai, Unity=Unity Technologies, Garmin, Zoox, Cruise, Verily, Quora, ZipRecruiter, DraftKings, FanDuel, SeatGeek, StubHub, CoStar Group, Akamai=Akamai Technologies, Verisign, Gartner, Morningstar, Canonical, Trimble, Ciena, Motorola Solutions=Motorola, ViaSat, Applied Intuition, Verkada, ElevenLabs, Cerebras=Cerebras Systems, Cohere,
Lockheed Martin, Northrop Grumman, RTX=Raytheon=Collins Aerospace=Pratt & Whitney, Boeing, General Dynamics Mission Systems=General Dynamics=General Dynamics Information Technology=GDIT, L3Harris Technologies=L3Harris, BAE Systems, Leidos, SAIC, CACI, Booz Allen Hamilton=Booz Allen, Thales, Textron, Blue Origin, Shield AI, Johns Hopkins Applied Physics Laboratory=Johns Hopkins APL, MITRE=The MITRE Corporation, NASA=NASA Jet Propulsion Laboratory=Jet Propulsion Laboratory, Sandia National Laboratories, Lawrence Livermore National Laboratory, Los Alamos National Laboratory, Argonne National Laboratory, Draper, The Aerospace Corporation,
Honeywell=Honeywell Aerospace, General Motors=GM=GM Financial, Ford=Ford Motor Company, Toyota, Honda, General Electric=GE Aerospace=GE Vernova=GE HealthCare, Caterpillar, John Deere=Deere & Company, 3M, Cummins, Emerson Electric=Emerson, Eaton, Johnson Controls, Danaher, Rocket Lab=Rocket Lab Corporation, Sierra Nevada Corporation,
Bank of America, Wells Fargo, Citi=Citigroup, BNY=BNY Mellon, State Street, Barclays, UBS, Deutsche Bank, HSBC, Royal Bank of Canada=RBC, TD Bank=TD, Scotiabank, Fidelity Investments=Fidelity, Vanguard=The Vanguard Group, Charles Schwab, PNC, U.S. Bank, Truist, Discover, Fiserv, Nasdaq, NYSE=Intercontinental Exchange, LSEG=London Stock Exchange Group, Moody's, S&P Global, DTCC, The Federal Reserve System=Federal Reserve System=Federal Reserve Bank, LPL Financial Holdings=LPL Financial, Marshall Wace, Winton, Chicago Trading Company, Wolverine Trading, Old Mission, Rocket Companies,
State Farm, GEICO, Progressive, Allstate, Liberty Mutual, Travelers, Chubb, MetLife, Prudential, Zurich Insurance, Aflac, Manulife Financial=Manulife, Marsh & McLennan=Marsh McLennan,
Accenture, Deloitte, Ernst & Young=EY, PwC, KPMG, McKinsey=McKinsey & Company, Boston Consulting Group=BCG, Capgemini,
Walmart=Walmart Global Tech=Sam's Club, Target, The Home Depot=Home Depot, Lowe's, Costco, Best Buy, Kroger, CVS Health, Walgreens, Tesco, Starbucks, McDonald's, Nike, Procter & Gamble=P&G, PepsiCo, Coca-Cola=The Coca-Cola Company,
Johnson & Johnson, Pfizer, Merck, AstraZeneca, Genentech=Roche, Eli Lilly=Lilly, Moderna, Stryker, Medtronic, Abbott, Resmed, Mayo Clinic, UnitedHealth Group=Optum, Epic=Epic Systems, McKesson, Cencora,
AT&T, Verizon, T-Mobile, Comcast=NBCUniversal, Warner Bros. Discovery, Paramount, Hearst, FedEx, UPS, Delta Air Lines, United Airlines, American Airlines, Marriott, Dow Chemical Company=Dow, ExxonMobil, Chevron, Shell, BP, National Grid, Sherwin-Williams"""

R = lambda p: re.compile(p, re.I)
SENIOR = R(r"\b(senior|sr|staff|principal|lead|director|head|vp|vice president|architect|manager|mid[- ]?level|mid[- ]senior|experienced|intern|internship|co-?op|apprentice\w*|[2-9]|ii|iii|iv|v)\b(?!\s*(d|month|year|\+)\b)")
STAFF_OK = R(r"\b(member of (the )?technical staff|technical staff member)\b")
NOT_CS = R(r"technician|annotat|\brater\b|post-?doc|fellowship|research assistant|data (collect|entry)|robot operator|coordinator|marketing|sales|account exec|recruit|financ|nurse|clinical|accountant|mechanical|electrical engineer|civil|manufactur|trader\b|tracing|warehouse|customer (service|support)|labell?er|tutor|operations specialist|operator|supply chain|human resources|teacher|designer")
NEWGRAD = R(r"new[- ]?(college )?grad|graduate|early[- ]career|early[- ]talent|entry[- ]level|junior|\bjr\b|associate|university|campus|rotation|development program|leadership program|\b(engineer|developer|scientist|analyst|programmer|administrator)[ ,-]+(i|1)\b|\blevel (i|1)\b|class of|\b202[678]\b.*(grad|start|program)")
TRACKS = [  # first match wins
    ("Security", R(r"security|cyber|\bsoc analyst|penetration|cryptograph|vulnerab")),
    ("Quant", R(r"\bquant(s|itative)?\b")),
    ("Embedded", R(r"embedded|firmware|\bfpga software|device driver|\bbios\b|\bkernel\b")),
    ("AI and ML", R(r"machine learning|deep learning|\b(ai|ml|llm|nlp|genai)\b|artificial intelligence|computer vision|applied scientist|research (scientist|engineer)|reinforcement")),
    ("Data", R(r"\bdata (engineer|scien|analy|platform|infra|architect|develop)|analytics engineer|\bdata\b.*engineer|business intelligence (engineer|developer)|database")),
    ("Software", R(r"software|\bswe\b|\bsde\b|developer|full[- ]?stack|front[- ]?end|back[- ]?end|web engineer|mobile engineer|\b(ios|android)\b|devops|site reliability|\bsre\b|cloud|platform engineer|infrastructure engineer|systems? programmer|programmer|application engineer|product engineer|forward deployed engineer|solutions engineer|technical staff|test automation|\bqa\b|computer scien|technology (development|analyst|program)|information technology|distributed systems|compiler|network engineer")),
]
US_STATE = re.compile(r",\s*(A[LKZR]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|PR|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")

def country(loc):
    l = loc.lower()
    if "canada" in l or re.search(r",\s*(ON|BC|QC|AB|MB|SK|NS|NB)\b", loc): return "Canada"
    if re.search(r"\buk\b|united kingdom|england|scotland", l): return "UK"
    if US_STATE.search(loc) or re.search(r"\busa?\b|united states|^(nyc|sf|la)\b|nyc|new york|maryland|pennsylvania|indiana|carolina|illinois|wisconsin|michigan|california|texas|florida|virginia|georgia|ohio|massachusetts|colorado|arizona|minnesota|new jersey|san francisco|seattle|washington", l): return "US"
    return "Remote" if "remote" in l else "Other"

def track(title, cat):
    if NOT_CS.search(title): return None
    for name, rx in TRACKS:
        if rx.search(title):
            if cat == "Hardware" and name not in ("Embedded", "Security", "AI and ML") and not R("software|developer|devops").search(title): return None
            return name
    return "Software" if cat == "Software" and R("engineer").search(title) else None

def fetch(repo):
    # curl honours the session's proxy and certificate settings
    out = subprocess.run(["curl", "-fsSL", "--retry", "4", "--max-time", "120", BASE % repo], capture_output=True, check=True)
    return json.loads(out.stdout)

def canon(name):
    n = re.sub(r"[^a-z0-9& ]", "", name.lower().replace("-", " "))
    return " ".join(re.sub(r"\b(inc|llc|ltd|plc|corp|corporation|co|company|the)\b", " ", n).split()) or n

def employers():
    out = {}
    for tier, text in ((2, TIER2), (1, TIER1)):
        for entry in text.replace("\n", " ").split(","):
            names = [n.strip() for n in entry.split("=") if n.strip()]
            for n in names: out[canon(n)] = (tier, names[0])
    return out

def fetch_table(repo):
    """Rows of a speedyapply table, in the listings.json shape plus "pay" (a typical yearly figure per employer)."""
    text = subprocess.run(["curl", "-fsSL", "--retry", "4", "--max-time", "120",
        f"https://raw.githubusercontent.com/{repo}/main/NEW_GRAD_USA.md"], capture_output=True, check=True).stdout.decode()
    rows = []
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if "<strong>" not in line or len(c) not in (5, 6): continue
        age, links, pay = re.fullmatch(r"(\d+)d", c[-1]), re.findall(r'href="(https://[^"]+)"', c[-2]), re.fullmatch(r"\$(\d+)k/yr", c[3])
        if not age or not links: continue
        url = html.unescape(links[-1])
        rows.append(dict(company_name=html.unescape(re.sub("<.*?>", "", c[0])), title=html.unescape(c[1]), url=url, active=True, is_visible=True,
            locations=[re.sub(r" \+\d+$", "", c[2])], date_posted=int(time.time()) - int(age[1]) * 86400, id=hashlib.sha1(url.encode()).hexdigest()[:20],
            usa=True, pay=int(pay[1]) * 1000 if len(c) == 6 and pay else None))
    if not rows: raise ValueError("no rows parsed")
    return rows

norm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"new (college )?grad( 202\d)?|early careers?|\b202\d\b|\(.*?\)", " ", s.lower())).split()
clean = lambda u: u.split("?")[0].rstrip("/").removesuffix("/apply")

def main(dest):
    now, jobs, ok, seen, why = time.time(), [], [], set(), collections.Counter()
    known, unlisted = employers(), collections.Counter()
    pays, urls = {}, set()
    for repo, required, get in [(r, q, fetch) for r, q in SOURCES] + [(r, False, fetch_table) for r in TABLES]:
        try: rows = get(repo)
        except Exception as e:
            if required: sys.exit(f"FAILED: {repo}: {e}")
            print("warning: skipped", repo, e, file=sys.stderr); continue
        ok.append(repo); mine = set()
        for x in sorted(rows, key=lambda x: -x.get("date_posted", 0)):
            if not (x.get("active") and x.get("is_visible")): continue
            if x.get("pay") and canon(x["company_name"]) in known: pays[canon(x["company_name"])] = x["pay"]
            title, co = " ".join(x["title"].split()), x["company_name"].strip()
            if now - x["date_posted"] > MAX_AGE_DAYS * 86400: why["old"] += 1; continue
            if not str(x.get("url", "")).startswith("https://"): why["link"] += 1; continue
            if SENIOR.search(STAFF_OK.sub("", re.sub(r"\b20\d\d\b", "", title))): why["senior"] += 1; continue
            t = track(title, x.get("category"))
            if not t: why["not cs"] += 1; continue
            tier, group = known.get(canon(co), (None, None))
            if not tier: why["smaller employer"] += 1; unlisted[co] += 1; continue
            locs = x.get("locations") or []
            pair = (group, " ".join(sorted(norm(title))))
            if pair in seen or clean(x["url"]) in urls or x["url"] in mine or (pair, tuple(locs)) in mine: why["duplicate"] += 1; continue
            mine |= {x["url"], (pair, tuple(locs)), pair}
            jobs.append(dict(id=x["id"], company=co, group=group, title=title, url=x["url"], locations=locs,
                countries=["US"] if x.get("usa") else sorted({country(l) for l in locs}), remote=any("remote" in l.lower() for l in locs),
                tier=tier, track=t, newgrad=bool(NEWGRAD.search(title)), degrees=x.get("degrees") or [d for d in ("Bachelor's", "Master's", "PhD") if d.lower() in title.lower()],
                sponsorship=x.get("sponsorship") or "Other", posted=int(x["date_posted"])))
        urls |= {clean(m) for m in mine if isinstance(m, str)}
        seen |= {m for m in mine if isinstance(m, tuple) and isinstance(m[0], str)}
    if len(jobs) < MIN_ROLES: sys.exit(f"FAILED: only {len(jobs)} roles, expected at least {MIN_ROLES}")
    for j in jobs: j["pay"] = pays.get(canon(j["company"]), pays.get(canon(j["group"]))) if "US" in j["countries"] else None
    # Per employer keep the best few: explicit new grad titles first, then newest.
    by = collections.defaultdict(list)
    for j in jobs: by[j["group"]].append(j)
    kept = [j for v in by.values() for j in sorted(v, key=lambda j: (not j["newgrad"], -j["posted"]))[:MAX_PER_COMPANY]]
    why["over company cap"] = len(jobs) - len(kept); jobs = kept
    jobs.sort(key=lambda j: (-j["posted"], j["company"]))
    meta = dict(meta=True, pulled=int(now), sources=ok, roles=len(jobs))
    with open(dest, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in [meta] + jobs) + "\n]\n")
    print(json.dumps(dict(roles=len(jobs), companies=len(by), with_pay=sum(bool(j["pay"]) for j in jobs), employers_with_pay=len(pays), busiest_unlisted=unlisted.most_common(8), newest_day=sum(now - j["posted"] < 86400 for j in jobs), sources=ok,
        tracks=collections.Counter(j["track"] for j in jobs), dropped=why)))

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "jobs.json")
