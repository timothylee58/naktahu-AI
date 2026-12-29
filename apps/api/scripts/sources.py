"""
Version-controlled registry of ingestion sources for document_chunks — the
table rag_node's hybrid_search actually queries (Trap #14: scripts/ingest.py
feeds dosm_documents, which live RAG does NOT read).

Before this module, ingestion sources existed only as --feed-url arguments in
someone's shell history: nothing in the repo recorded which URLs had been
ingested, with which domain/ministry attribution, or whether a source was an
RSS feed or a plain HTML page. This registry is that record.

It is a typed Python module rather than a JSON/YAML data file so it gets the
same pyflakes + type coverage as the rest of the codebase, and so
scripts/ingest_feed.py can validate entries against its own _VALID_DOMAINS at
import time in tests.

Usage:
    python -m scripts.ingest_feed --source invest-malaysia-gov --dry-run

Adding a source: append a Source(...) below. Domain MUST be one of the
canonical domains in migration 016 as widened by migration 026, renamed
by migration 027, further widened by migration 030, and by migration 037
(Trap #6: government, education, legal, finance, healthcare, epf, tax,
business, immigration, culture, parliament, property, welfare) — never
invent a new one here. URLs must be real, verified pages; never guess a
feed URL.

The property/business/epf/legal entries below were found via WebSearch
(confirmed as real, indexed, official .gov.my / statutory-body domains —
not phishing lookalikes) but NOT content-verified via a direct fetch,
since this repo's sandbox blocks outbound HTTPS to gov.my domains at the
network egress proxy (not a site issue — a deliberate environment
restriction, see .github/workflows/ingest-sources.yml's header comment).
The scheduled ingestion workflow defaults every one of these to
--dry-run until a human confirms the parsed content looks right and
flips it to a real run — see that workflow for the exact mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal, Optional

SourceKind = Literal["rss", "html", "pdf"]
SourceTier = Literal["official", "community"]
SourceLanguage = Literal["bm", "en", "zh"]


@dataclass(frozen=True)
class Source:
    """One ingestion source. `name` is the CLI selector (--source <name>)."""

    name: str
    url: str
    kind: SourceKind
    domain: str
    ministry: str
    language: SourceLanguage
    notes: str
    # Not published yet: the ingester and health check report the source as
    # UPCOMING (with a countdown) instead of fetching it before this date, so
    # a scheduled run can't record a pre-publication 404 as source rot.
    available_from: Optional[date] = None
    # Why the source cannot be ingested right now (a dead URL, or a host that
    # refuses GitHub's runners). Scheduled runs and the health check skip it so
    # a known-broken site does not turn the whole job red every week; an
    # explicit `--source <name>` dispatch still tries it. Empty/None = healthy.
    known_broken: Optional[str] = None
    # When the document was announced/tabled. A PDF has no per-item publish date
    # the way an RSS entry does, so this is what ingest_feed stamps on every
    # chunk's announced_date (migration 052): it lets an answer say "announced
    # on {date}, effective {date}". None = unknown (left unset, never guessed).
    announced_date: Optional[date] = None
    # Tag each chunk with its own domain (ingest_feed.route_domain) instead of
    # stamping the whole document with `domain` — for documents like the
    # Budget speech that span finance, tax, welfare, education, etc.
    # `domain` stays the fallback for chunks no rule matches.
    route_domains: bool = False
    # Provenance guards, enforced by ingest_feed for sources that opt in. The
    # registry's url/ministry are what get stamped on every chunk, so without
    # these a redirect or a stale file at the same path would still be filed
    # as the official document.
    # Every host the fetch passes through (redirects included) must be this
    # domain or a subdomain of it, else the run aborts.
    require_host_suffix: Optional[str] = None
    # Each term must appear in the PDF's own text within its first pages (the
    # title and fallback name are NOT searched: the source name itself says
    # "2027"). Empty = no check.
    identity_terms: tuple[str, ...] = ()
    # Name of a source-specific HTML extractor (scripts/html_extractors.py) for a
    # site the generic one mishandles; None = generic. It fails loudly if the
    # page's structure changes.
    extractor: Optional[str] = None
    # How validity dates are taken from the text (scripts/effective_dates.py):
    #   "text"        every phrase it finds (the default; right for a notice or a feed item)
    #   "future_only" keep a start date only if it is in the future, and its end date only
    #                 with it. For an announcement document: a future start marks a chunk
    #                 "announced, not yet in force", while past dates in its "current position"
    #                 paragraphs describe the existing rule and must not expire or backdate it.
    #   "future_start" as future_only, but never an end date: a budget measure has a start
    #                 and no stated expiry, so a parsed end would wrongly expire it.
    #   "off"         no dates from text. For a ruling full of worked examples about past years.
    date_inference: str = "text"
    # Human-readable page label used in chunk titles (and so in citations), instead
    # of the source name.
    title: Optional[str] = None
    # Stamped on every chunk as document_chunks.source_tier (migration 059) and
    # shown to users as an Official/Community badge. "official" = a government
    # body or statutory/government-owned agency; "community" = civil society or
    # private-sector pages. A source whose ministry says it is NOT a government
    # body MUST be "community" (enforced by tests/test_sources_tier.py).
    tier: SourceTier = "official"

    def is_available(self, today: Optional[date] = None) -> bool:
        return self.available_from is None or (today or date.today()) >= self.available_from


SOURCES: tuple[Source, ...] = (
    Source(
        name="invest-malaysia-gov",
        url="https://www.investmalaysia.gov.my",
        kind="html",
        domain="business",
        ministry="Malaysian Investment Development Authority (MIDA)",
        language="en",
        notes=(
            "National investment-promotion portal (MIDA). HTML landing page, not a "
            "feed — ingested via --kind html. Feeds the business/grant/investor "
            "answer surfaces."
        ),
    ),

    # ── property (migration 030) ────────────────────────────────────────────
    Source(
        name="jkptg-home",
        url="https://www.jkptg.gov.my/en/",
        kind="html",
        domain="property",
        ministry="Jabatan Ketua Pengarah Tanah dan Galian (JKPTG)",
        language="en",
        notes="Federal land administration department homepage.",
    ),
    Source(
        name="jkptg-e-tanah",
        url="https://www.jkptg.gov.my/en/penerbitan/e-tanah",
        kind="html",
        domain="property",
        ministry="Jabatan Ketua Pengarah Tanah dan Galian (JKPTG)",
        language="en",
        notes="JKPTG's own e-Tanah system explainer page (not the login portal).",
    ),
    Source(
        name="jkptg-strata-faq",
        url="https://www.jkptg.gov.my/en/soalan-lazim-3/104-faq/hakmilik-strata/pengurusan-skim-strata",
        kind="html",
        domain="property",
        ministry="Jabatan Ketua Pengarah Tanah dan Galian (JKPTG)",
        language="en",
        notes="JKPTG FAQ page on strata scheme management.",
    ),
    Source(
        name="dbkl-commissioner-of-buildings",
        url="https://www.dbkl.gov.my/en/departments/jabatan-penilaian-dan-pengurusan-harta",
        kind="html",
        domain="property",
        ministry="Dewan Bandaraya Kuala Lumpur (DBKL)",
        language="en",
        notes=(
            "DBKL Valuation and Property Management Department page, which hosts the "
            "Commissioner of Buildings (COB) division — state-level strata enforcement "
            "example. The old /pesuruhjaya-bangunan-cob/ page returned 404; confirm in "
            "the dry-run preview that this page still describes the COB."
        ),
    ),

    # ── business (SSM — registration/compliance beyond the MIDA investment pages) ──
    Source(
        name="ssm-home",
        url="https://www.ssm.com.my/",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes="Companies Commission of Malaysia homepage.",
    ),
    Source(
        name="ssm-annual-submission",
        url="https://www.ssm.com.my/Pages/Register_Business_Company_LLP/Company/Annual-Submission.aspx",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes="Official page on annual return / annual submission requirements for registered companies.",
    ),
    Source(
        name="ssm-starting-company",
        url="https://www.ssm.com.my/Pages/Register_Business_Company_LLP/Company/Starting_Company.aspx",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes=(
            "Official overview of incorporating a company under the Companies Act 2016: company types, "
            "director/promoter requirements for Sdn. Bhd. vs Bhd., direct incorporation vs name reservation. "
            "Fills the gap behind the 'how do I register a Sdn Bhd' query, which previously matched only ROB (sole proprietor) pages."
        ),
    ),
    Source(
        name="ssm-submitting-incorporation",
        url="https://www.ssm.com.my/Pages/Register_Business_Company_LLP/Company/Submitting-Incorporation-Company.aspx",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes="Official step-by-step for submitting incorporation particulars (CRS/MyCoID, Super Form, company secretary within 30 days).",
    ),
    Source(
        name="ssm-submitting-incorporation-bm",
        url="https://www.ssm.com.my/bm/Pages/Register_Business_Company_LLP/Company/Submitting-Incorporation-Company.aspx",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="bm",
        notes="Bahasa Malaysia version of ssm-submitting-incorporation, so BM queries match BM chunks.",
    ),
    Source(
        name="ssm-incorporation-guidelines",
        url="https://www.ssm.com.my/Pages/Legal_Framework/GUIDELINES/Guidelines-For-Incorporation-of-A-Local-Company.pdf",
        kind="pdf",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes=(
            "SSM guideline PDF: CRS portal steps for the three incorporation routes and the fees (RM1,000 incorporation, "
            "RM10 agency data sharing, RM50 name reservation). Confirm fees in the dry-run preview before going live."
        ),
    ),

    # ── epf (EIS/SOCSO employer registration + contribution facts — migration 030's domain split) ──
    Source(
        name="perkeso-home",
        url="https://www.perkeso.gov.my/en/",
        kind="html",
        domain="epf",
        ministry="Pertubuhan Keselamatan Sosial (PERKESO/SOCSO)",
        language="en",
        notes="PERKESO homepage.",
    ),
    Source(
        name="perkeso-employer-registration",
        url="https://perkeso.gov.my/en/our-services/employer-employee/employer-registration/",
        kind="html",
        domain="epf",
        ministry="Pertubuhan Keselamatan Sosial (PERKESO/SOCSO)",
        language="en",
        notes="Employer registration requirements (30-day rule, Form 1/2, ASSIST Portal).",
    ),
    Source(
        name="perkeso-contribution-rates",
        url="https://www.perkeso.gov.my/en/rate-of-contribution.html",
        kind="html",
        domain="epf",
        ministry="Pertubuhan Keselamatan Sosial (PERKESO/SOCSO)",
        language="en",
        notes="SOCSO + EIS contribution rate schedules.",
    ),
    Source(
        name="perkeso-contributions-overview",
        url="https://www.perkeso.gov.my/en/our-services/employer-employee/contributions.html",
        kind="html",
        domain="epf",
        ministry="Pertubuhan Keselamatan Sosial (PERKESO/SOCSO)",
        language="en",
        notes="Contributions overview — EIS 0.2%/0.2% employer/employee split, wage ceiling.",
    ),

    # ── legal (termination rights, Employment Act, EIS *claims* — migration 030's domain split) ──
    Source(
        name="agc-employment-act-1955",
        url="https://lom.agc.gov.my/act-detail.php?type=amendment&act=A1651&lang=BI",
        kind="html",
        domain="legal",
        ministry="Attorney General's Chambers (AGC) — Laws of Malaysia",
        language="en",
        notes=(
            "AGC federal legislation portal's Employment Act 1955 detail page — the "
            "authoritative statute-text source. The full text itself is a linked PDF, "
            "not scrapeable via --kind html; this page's metadata/amendment history is."
        ),
    ),
    Source(
        name="jtksm-retrenchment-faq",
        url="https://jtksm.mohr.gov.my/en/frequently-asked-questions/employees-retrenchment",
        kind="html",
        domain="legal",
        ministry="Jabatan Tenaga Kerja Semenanjung Malaysia (JTKSM) / MOHR",
        language="en",
        notes="Official retrenchment FAQ — termination benefit calculation, VSS, notice obligations.",
    ),
    Source(
        name="jtksm-retrenchment-forms",
        url="https://jtksm.mohr.gov.my/en/services/employees-retrenchment/employees-retrenchment-forms",
        kind="html",
        domain="legal",
        ministry="Jabatan Tenaga Kerja Semenanjung Malaysia (JTKSM) / MOHR",
        language="en",
        notes="Retrenchment notification procedure (Borang PK) and requirements.",
    ),
    Source(
        name="perkeso-eis-benefits-application-guide",
        known_broken="Returns 404 from GitHub's runners (run 20); a web search still lists this URL, so it may be stale. Find the live page before re-enabling.",
        url="https://www.perkeso.gov.my/en/online/contributor/faedah-sip-new/eis-benefits-application-guide.html",
        kind="html",
        domain="legal",
        ministry="Pertubuhan Keselamatan Sosial (PERKESO/SOCSO) — EIS",
        language="en",
        notes=(
            "PERKESO's EIS benefits CLAIMS/application process page — deliberately "
            "tagged 'legal' not 'epf' (this is the claims procedure, distinct from "
            "the employer-registration facts tagged 'epf' above)."
        ),
    ),

    # ── tax incentives (Pioneer Status / ITA / RA — statutory, not grant_database) ──
    # Confirmed real via WebSearch (returned live content snippets: "Pioneer
    # Status (PS) provides income tax exemption of 70%-100% of statutory
    # income for 5 to 10 years"; "Investment Tax Allowance (ITA) offers an
    # allowance of 60%-100% on qualifying capital expenditure") — but NOT
    # content-verified via a direct fetch, same sandbox-egress restriction
    # as the property/business/epf/legal sources above (mida.gov.my is
    # blocked by this environment's network egress proxy, not a site
    # issue). Deliberately routed into document_chunks (RAG), not
    # grant_database: Pioneer Status/ITA/RA are percentage-of-income /
    # percentage-of-capex statutory tax reliefs, not fixed-MYR-band grants —
    # grant_database's amount_min_myr/amount_max_myr schema doesn't fit
    # them, and forcing a numeric "amount" would mean guessing a figure
    # that isn't actually what the incentive grants. RAG lets chat/agents
    # answer questions about them with a real citation instead.
    Source(
        name="mida-tax-incentives-overview",
        url="https://www.mida.gov.my/setting-up-content/incentives/",
        kind="html",
        domain="tax",
        ministry="Malaysian Investment Development Authority (MIDA)",
        language="en",
        notes=(
            "Pioneer Status and Investment Tax Allowance (ITA) overview — "
            "exemption/allowance percentages and duration under the Promotion "
            "of Investments Act 1986."
        ),
    ),
    Source(
        name="mida-reinvestment-allowance",
        url="https://www.mida.gov.my/setting-up-content/expand-and-diversify/",
        kind="html",
        domain="tax",
        ministry="Malaysian Investment Development Authority (MIDA)",
        language="en",
        notes=(
            "Reinvestment Allowance (RA) — incentive for existing companies "
            "expanding, modernising, or diversifying manufacturing/processing "
            "activity, under Schedule 7A of the Income Tax Act 1967."
        ),
    ),

    # ── government (cost-of-living / social assistance — Ihsan MADANI) ─────
    # Confirmed real via WebSearch: the official one-stop portal for social
    # welfare/cost-of-living assistance under the National Cost of Living
    # Action Council (NACCOL), Ministry of Domestic Trade and Cost of Living
    # (KPDN) — cross-referenced against malaysia.gov.my's own "low-income
    # families" persona page linking to this exact domain, not a lookalike.
    # NOT content-verified via a direct fetch — this sandbox's network
    # egress proxy returns EGRESS_BLOCKED for ihsanmadani.gov.my specifically
    # (confirmed via both curl and WebFetch this session), same restriction
    # documented for the property/business/epf/legal/tax sources above.
    # Classified "government" (general civic-assistance portal spanning
    # several programme types — electricity rebates, food aid, education
    # financing, entrepreneurship grants) rather than a narrower domain like
    # "finance" or "business", since no single one of those covers the
    # portal's actual scope.
    Source(
        name="ihsan-madani-home",
        url="https://ihsanmadani.gov.my/",
        kind="html",
        domain="welfare",
        ministry="National Cost of Living Action Council (NACCOL) / KPDN",
        language="bm",
        notes="Ihsan MADANI portal homepage — entry point for the full assistance catalogue.",
    ),
    Source(
        name="ihsan-madani-inisiatif",
        url="https://ihsanmadani.gov.my/inisiatif",
        kind="html",
        domain="welfare",
        ministry="National Cost of Living Action Council (NACCOL) / KPDN",
        language="bm",
        notes=(
            "Index of assistance initiatives across categories (education, "
            "income/entrepreneurship, housing, utilities) — the main listing "
            "page RAG needs for cross-programme questions."
        ),
    ),
    # These two category segments ("pendapatan", "pendidikan") are the only
    # two independently corroborated by this repo's own earlier WebSearch
    # results (/inisiatif/pendapatan/inisiatif-pendapatan-rakyat-ipr and
    # /inisiatif/pendidikan/program-sulung both came back as real, indexed
    # scheme-detail URLs, not just from a user-supplied description) — the
    # user reported these as the two highest-volume categories (income and
    # education) but also named 6 more category segments (Perumahan,
    # Utiliti, Pengangkutan, etc.) that have no independent corroboration
    # here. Deliberately NOT adding those 6: a plausible-looking but wrong
    # slug is a silently broken source entry, not a harmless guess, on a
    # page whose whole job is aggregating real citations.
    Source(
        name="ihsan-madani-faq",
        url="https://ihsanmadani.gov.my/faq",
        kind="html",
        domain="welfare",
        ministry="National Cost of Living Action Council (NACCOL) / KPDN",
        language="bm",
        notes="Official FAQ — eligibility/registration process questions (eKasih linkage, how to check status).",
    ),

    # ── education domain — first-ever entries ──────────────────────────────
    # Registered zero sources until now (confirmed by grep before adding
    # these), despite study_agent/nodes.py's explain_node and
    # generate_quiz_node both calling query_rag_findings(..., "education",
    # ...) on every request — the agent has been architecturally live with
    # no real content backing it, silently degrading to citation-less
    # LLM-only answers. Found via WebSearch (this sandbox blocks direct
    # fetch to moe.gov.my/lp.moe.gov.my, confirmed again when trying —
    # EGRESS_BLOCKED via WebFetch, curl CONNECT tunnel 403), same
    # not-content-verified caveat as the property/business/epf/legal
    # entries above. All five are Lembaga Peperiksaan Malaysia (LPM) —
    # the statutory exam board under KPM, not a third-party exam-prep site.
    Source(
        name="lpm-spm-overview",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/index.php/peperiksaan-pentaksiran/peringkat-menengah-atas/sijil-pelajaran-malaysia-spm",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes="Official SPM overview — structure, subjects, assessment components.",
    ),
    Source(
        name="lpm-makluman-spm",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/index.php/makluman-spm",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes="Official SPM announcements index — the actual source of truth for exam-cycle changes, not a third-party recap.",
    ),
    Source(
        name="lpm-takwim-pentaksiran-2026",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/index.php/makluman-spm/1405-takwim-pentaksiran-pusat-tingkatan-5-peperiksaan-sijil-pelajaran-malaysia-spm-tahun-2026-dan-tingkatan-4-peperiksaan-spm-tahun-2027",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes="Central-assessment calendar for Form 5 SPM 2026 and Form 4 SPM 2027 candidates.",
    ),
    Source(
        name="lpm-jadual-waktu-spmu-2026",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/index.php/jadual-waktu/1436-jadual-waktu-peperiksaan-sijil-pelajaran-malaysia-ulangan-spmu-2026ngan-2026",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes="SPM Ulangan (repeat/resit) 2026 exam timetable page.",
    ),
    Source(
        name="lpm-home",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes="LPM portal home — general exam-board contact/structure info, catch-all for queries the more specific pages above don't cover.",
    ),
    # Registered from a user-supplied source (URL + the official PDF itself,
    # "JWP_SPM_2026_18_OGOS_2026.pdf"), not found via WebSearch — this one IS
    # content-verified: pdftotext was run directly against the PDF in this
    # session and confirmed a real LPM/KPM "Jadual Waktu Peperiksaan SPM 2026"
    # document (spoken/oral papers 26–29 Oct and 2–5 Nov 2026; written papers
    # 23 Nov–17 Dec 2026). Distinct from lpm-jadual-waktu-spmu-2026 above,
    # which is the SPM *Ulangan* (resit) 2026 timetable — a different exam
    # cycle, different candidates, different page.
    Source(
        name="lpm-jadual-waktu-spm-2026",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://lp.moe.gov.my/index.php/jw-spm/1447-jadual-waktu-peperiksaan-sijil-pelajaran-malaysia-2026",
        kind="html",
        domain="education",
        ministry="Lembaga Peperiksaan Malaysia (LPM) / Kementerian Pendidikan Malaysia (KPM)",
        language="bm",
        notes=(
            "SPM 2026 (regular, non-resit) exam timetable. Content-verified via "
            "the official JWP SPM 2026 PDF: oral/speaking-listening tests 26-29 "
            "Oct and 2-5 Nov 2026; written papers 23 Nov-17 Dec 2026."
        ),
    ),

    # ── First registrations for 5 domains that had ZERO sources ─────────────
    # government/finance/healthcare/immigration/culture — found via WebSearch,
    # confirmed as real official ministry domains (.gov.my, verified against
    # each ministry's own name, not a lookalike). Same not-content-verified
    # caveat as every other WebSearch-found entry in this file: this sandbox
    # blocks direct fetch to all of these (re-confirmed — WebFetch/curl both
    # 403 on malaysia.gov.my, mof.gov.my, moh.gov.my, imi.gov.my, motac.gov.my).
    # Two pages per domain: the general portal (broad coverage, catch-all) and
    # one topic-specific page (the thing people actually search for).
    Source(
        name="mygovernment-portal-home",
        url="https://www.malaysia.gov.my/en",
        kind="html",
        domain="government",
        ministry="MyGovernment / National Digital Department (JDN)",
        language="en",
        notes="Central government-services directory — the single broadest 'which agency handles X' catch-all.",
    ),
    Source(
        name="mygovernment-services-noncitizen",
        url="https://rai.malaysia.gov.my/digital-services/apply---i-services-registration-service-provider--user",
        kind="html",
        domain="government",
        ministry="MyGovernment / National Digital Department (JDN)",
        language="en",
        notes="Non-citizen-facing government services index (immigration/employment/education/healthcare cross-references).",
    ),
    Source(
        name="mof-portal-home",
        url="https://www.mof.gov.my/portal/en",
        kind="html",
        domain="finance",
        ministry="Kementerian Kewangan Malaysia (MOF)",
        language="en",
        notes="MOF official portal — fiscal/tax policy, budget announcements, exemption guidelines.",
    ),
    Source(
        name="mof-belanjawan-portal",
        url="https://belanjawan.mof.gov.my/en",
        kind="html",
        domain="finance",
        ministry="Kementerian Kewangan Malaysia (MOF)",
        language="en",
        notes="Federal Budget portal — Budget Speech text, fiscal outlook, revenue/expenditure estimates.",
    ),
    Source(
        name="moh-portal-home",
        url="https://www.moh.gov.my/en",
        kind="html",
        domain="healthcare",
        ministry="Kementerian Kesihatan Malaysia (KKM)",
        language="en",
        notes="MOH official portal — public health programmes, facility directory.",
    ),
    Source(
        name="moh-directory",
        url="https://www.moh.gov.my/en/directory",
        kind="html",
        domain="healthcare",
        ministry="Kementerian Kesihatan Malaysia (KKM)",
        language="en",
        notes="Government clinic/hospital directory — the actual 'where do I go' lookup, not just ministry-org info.",
    ),
    Source(
        name="imi-portal-home",
        url="https://www.imi.gov.my/index.php/en/home/",
        kind="html",
        domain="immigration",
        ministry="Jabatan Imigresen Malaysia (JIM)",
        language="en",
        notes="Immigration Department official portal home.",
    ),
    Source(
        name="imi-visa-services",
        url="https://www.imi.gov.my/index.php/en/main-services/visa/",
        kind="html",
        domain="immigration",
        ministry="Jabatan Imigresen Malaysia (JIM)",
        language="en",
        notes="Visa services page — pass/permit types, the highest-volume immigration query category.",
    ),

    # ── Named e-service + SPO sources — back the immigration_navigator
    # agent's new reference-generation and enquiry-drafting tracks (see
    # that agent's module docstring). URLs confirmed real via WebSearch
    # against the actual imigresen-online.imi.gov.my/eapp.imi.gov.my
    # domains, not content-verified via direct fetch (same sandbox
    # restriction as imi-portal-home above). Deliberately excludes
    # "eservices.imi.gov.my.esarvice.online", which surfaced in one search
    # result — the real eservices.imi.gov.my domain suffixed onto an
    # unrelated host, a lookalike-domain pattern; never register or link it.
    Source(
        name="jim-eservices-hub",
        url="https://imigresen-online.imi.gov.my/eservices/main",
        kind="html",
        domain="immigration",
        ministry="Jabatan Imigresen Malaysia (JIM)",
        language="en",
        notes="Main e-Services hub — entry point for MM2H, PVIP, and other login-gated JIM online applications.",
    ),
    Source(
        name="jim-pvip-faq",
        url="https://imigresen-online.imi.gov.my/eservices/doc/FAQ_PVIP.pdf",
        kind="html",
        domain="immigration",
        ministry="Jabatan Imigresen Malaysia (JIM)",
        language="en",
        notes="Official Malaysia Premium Visa Programme (PVIP) FAQ — requirements, fees, and the authorised-agency application model.",
    ),
    Source(
        name="motac-portal-home",
        url="https://www.motac.gov.my/en/",
        kind="html",
        domain="culture",
        ministry="Kementerian Pelancongan, Kesenian dan Kebudayaan (MOTAC)",
        language="en",
        notes="MOTAC official portal — tourism/arts/culture/heritage/museum/archives remit.",
    ),
    Source(
        name="motac-policy",
        url="https://www.motac.gov.my/en/profile/policy",
        kind="html",
        domain="culture",
        ministry="Kementerian Pelancongan, Kesenian dan Kebudayaan (MOTAC)",
        language="en",
        notes="Ministry policy page — heritage-designation and cultural-preservation policy specifics.",
    ),

    # ── "Edisi Kemerdekaan" seasonal AI lens (Aug25-Sep20) — the two
    # sub-topics that have a real, verifiable official source today: 1957
    # Merdeka history and MA63 (Malaysia Day). Both found via WebSearch on
    # confirmed .gov.my domains (Arkib Negara, JPM/BHESS, MyGOV) — same
    # not-content-verified caveat as every other WebSearch-found entry here.
    # Deliberately NOT registering parade-logistics or JPJ-discount
    # sources for this lens: no real official source was found for either
    # in this session, and inventing one would violate this file's own
    # "URLs must be real, verified pages; never guess" rule — the frontend
    # lens surfaces only the sub-topics that have sources.
    Source(
        name="arkib-pengisytiharan-kemerdekaan",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://pustakailmu.arkib.gov.my/index.php/ms/pustaka-ilmu/imbasan-fakta/dokumen-perisytiharan-kemerdekaan",
        kind="html",
        domain="culture",
        ministry="Arkib Negara Malaysia (National Archives)",
        language="bm",
        notes="Official 31 Aug 1957 Proclamation of Independence document and its historical context.",
    ),
    Source(
        name="arkib-menjejaki-31-ogos-1957",
        known_broken="Times out from GitHub's runners even after retries (run 20, 2026-10-15); the host likely blocks them. Needs a different network path, e.g. running the ingest from Railway.",
        url="https://pustakailmu.arkib.gov.my/index.php/ms/pustaka-ilmu/jendela-sejarah/menjejaki-31-ogos-1957",
        kind="html",
        domain="culture",
        ministry="Arkib Negara Malaysia (National Archives)",
        language="bm",
        notes="Narrative history of the 31 Aug 1957 independence ceremony at Stadium Merdeka.",
    ),
    Source(
        name="bhess-perjanjian-ma63",
        url="https://bhess.jpm.gov.my/index.php/perjanjian-ma63/",
        kind="html",
        domain="culture",
        ministry="Bahagian Hal Ehwal Sabah & Sarawak (BHESS), Jabatan Perdana Menteri (JPM)",
        language="bm",
        notes="Official JPM page on the Malaysia Agreement 1963 (MA63) — the Hari Malaysia / 16 Sep source.",
    ),
    Source(
        name="mygov-rukun-negara",
        url="https://www.malaysia.gov.my/my/government/learn-about-malaysia/rukun-negara",
        kind="html",
        domain="culture",
        ministry="MyGovernment Portal (MAMPU)",
        language="bm",
        notes="Official Rukun Negara text — the 5 national principles and their formation context (est. 1970).",
    ),

    # ── "Who's my MP" knowledge expansion — the `parliament` domain had ZERO
    # registered sources despite already having a full Hansard
    # speeches/votes pipeline (scripts/ingest_parliament/), a mp_profiles
    # schema (migration 025), and read endpoints (routers/parliament.py) —
    # what it never had was a source that actually answers "who is my MP",
    # since nothing seeds mp_profiles with the 222-constituency roster in
    # the first place. Two complementary sources, not duplicates: MyMP is
    # the constituency-lookup/roster/bio source (who represents me); the
    # Parliament portal is the speeches/bills/voting-history source the
    # existing Hansard pipeline already scrapes from, registered here so
    # it's finally visible to check_domain_coverage.py and
    # ingest-sources.yml instead of living only inside a separate,
    # never-run pipeline script.
    Source(
        name="mymp-portal-home",
        url="https://mymp.org.my/",
        kind="html",
        domain="parliament",
        ministry="MyMP (MCCHR — Malaysian Centre for Constitutionalism and Human Rights; civil-society, NOT a government body)",
        tier="community",
        language="en",
        notes=(
            "Constituency-to-MP lookup and MP biographies for all 222 Dewan Rakyat "
            "seats — exactly the 'who is my MP' gap. Ministry field is deliberately "
            "labelled non-governmental: this must never be cited or badged as an "
            "official .gov.my source. Found via WebSearch, confirmed as the real "
            "MyMP/MCCHR project (not a lookalike domain) but not content-verified "
            "via direct fetch in this sandbox."
        ),
    ),
    Source(
        name="parlimen-hansard-dewan-rakyat",
        known_broken='The server sends an incomplete TLS certificate chain, so verification fails (run 20). TLS verification is not disabled; scripts/ingest_parliament has its own fetcher.',
        url="https://www.parlimen.gov.my/hansard-dewan-rakyat.html",
        kind="html",
        domain="parliament",
        ministry="Parlimen Malaysia",
        language="bm",
        notes=(
            "The same official Hansard index scripts/ingest_parliament/"
            "fetch_hansard.py already scrapes for speeches/bills/voting-history "
            "(that pipeline's own HANSARD_LIST_URL) — registered here so this "
            "domain's real content source is visible in this catalog and to "
            "check_domain_coverage.py, not only inside that separate script. "
            "Confirmed reachable per fetch_hansard.py's own Trap #11 note "
            "(parlimen.gov.my is unreachable from THIS sandbox specifically, "
            "proxy-blocked, not a dead URL)."
        ),
    ),

    # ── DOSM (Department of Statistics Malaysia) + KPDN (Ministry of
    # Domestic Trade and Cost of Living) + one more SSM page — multi-domain
    # knowledge-base expansion. URLs confirmed real via WebSearch (dosm.gov.my,
    # open.dosm.gov.my, kpdn.gov.my, ssm.com.my all resolved to the actual
    # official portals, not lookalikes) but NOT content-verified via direct
    # fetch — same sandbox-egress restriction as every other WebSearch-found
    # entry in this file (see module docstring). DOSM's own statistics span
    # population, economic, and social data with no single narrower domain
    # fitting all of it, so — like mygovernment-portal-home — it's tagged
    # "government" rather than "finance". KPDN's own portal is tagged
    # "business" (trade-licensing/consumer-protection remit); its
    # cost-of-living assistance programme is already covered separately by
    # the "welfare"-tagged Ihsan MADANI entries above, which KPDN also runs.
    Source(
        name="dosm-portal-home",
        url="https://www.dosm.gov.my/",
        kind="html",
        domain="government",
        ministry="Jabatan Perangkaan Malaysia (DOSM)",
        language="en",
        notes="National statistics department's official portal — population, economic, and social statistics catalogue.",
    ),
    Source(
        name="opendosm-home",
        url="https://open.dosm.gov.my/",
        kind="html",
        domain="government",
        ministry="Jabatan Perangkaan Malaysia (DOSM)",
        language="en",
        notes="OpenDOSM — DOSM's open-data catalogue/dashboard platform (CPI, GDP, population, labour force series).",
    ),
    Source(
        name="kpdn-portal-home",
        known_broken='The server drops the TLS handshake mid-connection (run 20), even after retries.',
        url="https://www.kpdn.gov.my/en/home",
        kind="html",
        domain="business",
        ministry="Kementerian Perdagangan Dalam Negeri dan Kos Sara Hidup (KPDN)",
        language="en",
        notes="Ministry of Domestic Trade and Cost of Living official portal — trade licensing, consumer protection, price-control enforcement.",
    ),
    Source(
        name="ssm-ezbiz-online",
        url="https://www.ssm.com.my/Pages/Services/Registration-of-Business-(ROB)/EzBiz-Online.aspx",
        kind="html",
        domain="business",
        ministry="Suruhanjaya Syarikat Malaysia (SSM)",
        language="en",
        notes="Official explainer page for EzBiz, SSM's online sole-proprietorship/partnership registration, renewal, and termination service.",
    ),

    # ── property domain — open transacted-price data sources (NAPIC/JPPH,
    # OpenDOSM, data.gov.my). Registered on user request as a follow-up to
    # the "where's the open MY property listing data" question. Important
    # honesty note, not a caveat to silently drop: NONE of these are a
    # listings feed (active for-sale/for-rent ads) — no such open dataset
    # exists for Malaysia (PropertyGuru/iProperty/Mudah are proprietary,
    # no open API, ToS forbids scraping — exactly why property_concierge
    # doesn't attempt live listing sourcing, see its module docstring).
    # These three are TRANSACTED-PRICE / statistical sources instead:
    #   - napic-open-sales-data: NAPIC/JPPH's actual open-data offering.
    #     Confirmed via WebSearch that only aggregate/summary sales data is
    #     free here — individual-transaction records are paid and
    #     restricted to registered valuers/agents (per JPPH's own site).
    #   - opendosm-data-catalogue / datagovmy-dashboards: general dataset
    #     catalogue/dashboard index pages, registered here rather than a
    #     dedicated "house price index" sub-page — WebSearch did not turn
    #     up a confirmed URL for one on either platform, and per this
    #     file's own rule, a plausible-looking guessed URL is not
    #     registered. If DOSM/data.gov.my publish a dedicated housing
    #     dataset later, replace these with that specific page.
    # Same not-content-verified-via-direct-fetch caveat as every other
    # WebSearch-found entry in this file (sandbox egress restriction).
    Source(
        name="napic-open-sales-data",
        url="https://napic.jpph.gov.my/en/open-sales-data",
        kind="html",
        domain="property",
        ministry="Jabatan Penilaian dan Perkhidmatan Harta (JPPH) — National Property Information Centre (NAPIC)",
        language="en",
        notes=(
            "NAPIC's open sales-transaction data offering — median price, price-per-sqft, "
            "and yearly trends by state/area. Aggregate/summary level is free; individual "
            "transaction records are paid and restricted to registered valuers/agents."
        ),
    ),
    Source(
        name="opendosm-data-catalogue",
        url="https://open.dosm.gov.my/data-catalogue",
        kind="html",
        domain="property",
        ministry="Jabatan Perangkaan Malaysia (DOSM)",
        language="en",
        notes=(
            "OpenDOSM's full dataset catalogue index — registered here (rather than a "
            "dedicated house-price-index page, which WebSearch could not confirm a URL "
            "for) so RAG can at least point to where DOSM's housing/property-adjacent "
            "series, if any, would be listed."
        ),
    ),
    Source(
        name="datagovmy-dashboards",
        url="https://data.gov.my/dashboard",
        kind="html",
        domain="property",
        ministry="Malaysia Government Open Data Portal (data.gov.my)",
        language="en",
        notes=(
            "data.gov.my's dashboard index — the general open-data catalogue entry "
            "point; no dedicated property/housing dataset URL was confirmed via "
            "WebSearch, so the catalogue itself is registered rather than a guessed page."
        ),
    ),

    # ── Startup funding/tax-incentive landscape (business + tax domains) —
    # user-requested update. grant_database (migration 020, refreshed by 050)
    # already carries the structured fixed-amount programmes; these seven
    # cover the pieces RAG needs and grant_database's schema doesn't fit:
    # the national funding directory (many programmes, no single amount),
    # Cradle Fund's own site (referenced as agency/source_url by SEVEN
    # existing grant_database rows — CIP Spark/Sprint, Angel Tax Incentive —
    # yet never registered here, so chat could never answer a general
    # "tell me about Cradle Fund" question with a real citation), and the
    # two statutory tax-exemption mechanisms (Malaysia Digital Tax Incentive,
    # Angel Tax Incentive) — percentage/exemption-based, not fixed-MYR-band
    # grants, same reasoning migration 020's own comment gives for routing
    # Pioneer Status/ITA to RAG instead of grant_database.
    # All six domains (mystartup.gov.my, cradle.com.my, mdec.my, mranti.my,
    # mban.com.my, mosti.gov.my) reconfirmed blocked by this session's own
    # network egress proxy via direct curl (000/connection-never-completes on
    # every one) — same not-content-verified-via-direct-fetch caveat as
    # every other WebSearch-found entry in this file. Each URL below is
    # corroborated by at least one independent WebSearch result (a named
    # news outlet, an official press-release PDF snippet, or the programme's
    # own page surfacing in search), not guessed from a plausible pattern.
    Source(
        name="mystartup-national-fundings",
        url="https://www.mystartup.gov.my/investor/national-fundings",
        kind="html",
        domain="business",
        ministry="MYStartup — national project by the Ministry of Science, Technology and Innovation (MOSTI), developed by Cradle Fund",
        language="en",
        notes=(
            "Official national startup-funding directory — the single "
            "broadest 'what funding exists' catch-all, spanning government "
            "and private programmes grant_database's per-row schema can't "
            "list exhaustively."
        ),
    ),
    Source(
        name="cradle-fund-home",
        url="https://www.cradle.com.my/",
        kind="html",
        domain="business",
        ministry="Cradle Fund Sdn Bhd (MOSTI-established, focal agency for Malaysia's startup ecosystem)",
        language="en",
        notes=(
            "Cradle Fund's own portal — agency behind CIP Spark, CIP Sprint, "
            "Cradle Elevate and the Angel Tax Incentive (four grant_database/"
            "tax-domain entries), never itself registered as a RAG source "
            "until now."
        ),
    ),
    Source(
        name="cradle-elevate",
        url="https://cradle.com.my/elevate.html",
        kind="html",
        domain="business",
        ministry="Cradle Fund Sdn Bhd",
        language="en",
        notes=(
            "Cradle Elevate programme detail page — the bridging equity "
            "programme added to grant_database by migration 050. RAG source "
            "backs the same programme_name/source_url that row cites."
        ),
    ),
    Source(
        name="mranti-home",
        url="https://mranti.my/",
        kind="html",
        domain="business",
        ministry="Malaysian Research Accelerator for Technology & Innovation (MRANTI) — merger of Technology Park Malaysia and MaGIC",
        language="en",
        notes=(
            "MRANTI's own portal — incubation, co-working, the National "
            "Technology & Innovation Sandbox, and other free/subsidised "
            "founder resources. The 'free recommended resources' gap: "
            "nothing pointed chat at Malaysia's own central incubator "
            "before this entry."
        ),
    ),
    Source(
        name="mdec-malaysia-digital-tax-incentive",
        url="https://www.mdec.my/malaysiadigital/tax-incentive",
        kind="html",
        domain="tax",
        ministry="Malaysia Digital Economy Corporation (MDEC)",
        language="en",
        notes=(
            "Malaysia Digital (MD) Tax Incentive — the outcome-based tiered "
            "scheme (Investment Tax Allowance track) that replaced the "
            "MSC-era Pioneer Status route for digital-economy companies "
            "from 31 May 2024. Statutory exemption, not a grant-amount "
            "programme — routed to tax RAG for the same reason migration "
            "020 keeps Pioneer Status/ITA/RA out of grant_database."
        ),
    ),
    Source(
        name="cradle-angel-tax-incentive",
        url="https://www.cradle.com.my/angel-tax-incentive/",
        kind="html",
        domain="tax",
        ministry="Angel Tax Incentive Office (ATIO), a unit under Cradle Fund Sdn Bhd, under the Ministry of Finance",
        language="en",
        notes=(
            "Official Angel Tax Incentive page — accredited angel investors "
            "get an income tax exemption equal to their investment (RM5,000-"
            "RM500,000 range per WebSearch corroboration). Exemption "
            "mechanism, not a startup-facing grant amount, hence tax domain "
            "not business/grant_database."
        ),
    ),
    Source(
        name="mban-angel-tax-incentive",
        url="https://mban.com.my/angel-tax-incentive/",
        kind="html",
        domain="tax",
        ministry="Malaysian Business Angel Network (MBAN) — private-sector accreditation body for angel investors under the Angel Tax Incentive framework, NOT a government body",
        tier="community",
        language="en",
        notes=(
            "MBAN accredits the individual angel investors and clubs the "
            "Angel Tax Incentive applies to. Ministry field is deliberately "
            "labelled non-governmental, same pattern as mymp-portal-home "
            "above — this must never be cited or badged as an official "
            ".gov.my source, only as the accreditation body's own page."
        ),
    ),

    # ── tax: LHDN company / SME income tax ──────────────────────────────────
    # Why these exist: the tax corpus held only a hand-written individual-tax
    # summary (YA2023, no dates), so "what is the SME corporate tax rate?" was
    # answered from individual-tax chunks and came back wrong (a flat 24% with
    # an invented RM9,000 company relief). These are LHDN's own pages for
    # companies, so SME/company questions retrieve the actual rule.
    # URLs came from a web search of LHDN's site, NOT a direct fetch: this
    # sandbox cannot reach hasil.gov.my (DNS fails), so the first live run must
    # confirm each returns 200 (`check_sources`) before anything is trusted.
    # Chunks are stamped with the page's own text, never typed figures, and
    # tax-domain ingestion queues supersede candidates against older tax chunks
    # (python -m scripts.review_supersede --list).
    Source(
        name="lhdn-company-tax-rates",
        url="https://www.hasil.gov.my/en/syarikat/kadar-cukai-syarikat/",
        kind="html",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="en",
        notes="LHDN 'Tax Rate of Company' — resident company and SME income tax rates.",
        extractor="lhdn_accordion",
        title="Company Income Tax Rates (LHDN)",
    ),
    Source(
        name="lhdn-sme-tax",
        url="https://www.hasil.gov.my/en/syarikat/sme/",
        kind="html",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="en",
        notes="LHDN SME page — who qualifies as an SME and how SME income is taxed.",
        extractor="lhdn_accordion",
        title="SME — Company Income Tax (LHDN)",
    ),
    Source(
        name="lhdn-corporate-tax-overview",
        url="https://www.hasil.gov.my/en/syarikat/cukai-korporat/",
        kind="html",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="en",
        notes="LHDN corporate tax overview for companies (filing, payment, deadlines).",
    ),
    Source(
        name="lhdn-pr-8-2025-micro-small-medium-companies",
        known_broken='PDF URL returns 404 (run 20) and no verified replacement is known; find it via the Public Rulings index on hasil.gov.my.',
        url="https://www.hasil.gov.my/wp-content/uploads/pr-8-2025-tax-treatment-for-micro-small-and-medium-companies.pdf",
        kind="pdf",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="en",
        identity_terms=("8/2025",),
        require_host_suffix="hasil.gov.my",
        notes=(
            "LHDN Public Ruling No. 8/2025 — tax treatment for micro, small and "
            "medium companies; the authoritative definition of an SME and the "
            "rates that apply to it. UNVERIFIED: the URL was supplied by the user, not seen by the "
            "build sandbox; the earlier /media/fo1ptejq/ URL returned 404 from a GitHub runner on "
            "2026-10-14. check_sources decides. Do not use the 2025-07-18 consultation draft."
        ),
        date_inference="off",
    ),
    Source(
        name="lhdn-ku-8-2025-syarikat-mikro-kecil-sederhana",
        url="https://www.hasil.gov.my/wp-content/uploads/ku-8-2025-layanan-cukai-bagi-syarikat-mikro-kecil-dan-sederhana.pdf",
        kind="pdf",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="bm",
        identity_terms=("8/2025",),
        require_host_suffix="hasil.gov.my",
        notes=(
            "Ketetapan Umum No. 8/2025 — Bahasa Melayu edition of the SME tax-treatment ruling. "
            "UNVERIFIED: the URL was supplied by the user, not seen by the build sandbox; "
            "check_sources decides."
        ),
        date_inference="off",
    ),
    Source(
        name="lhdn-individual-tax-rates",
        url="https://www.hasil.gov.my/en/individu/kadar-cukai/",
        kind="html",
        domain="tax",
        ministry="Lembaga Hasil Dalam Negeri (LHDN)",
        language="en",
        notes=(
            "LHDN 'Tax Rate' page for individuals (resident scale for YA2023-YA2025, older years "
            "archived on the same page). The old hand-written 'Individual Income Tax Rates' chunks "
            "(YA2023, undated) cite .../individual-life-cycle/how-to-declare-income/tax-rate/, which "
            "returns 404 (check_sources, 2026-10-14), so those citations point nowhere: ingest this "
            "page and retire them via the supersede queue. "
            "NOTE: the lhdn-company-tax-rates run showed the HTML scraper drops table figures on "
            "LHDN pages, so read the dry-run output for the actual rates (digits and RM bands) "
            "before a live run; if they are missing, do not ingest it."
        ),
        require_host_suffix="hasil.gov.my",
        extractor="lhdn_accordion_current",
        title="Individual Income Tax Rates (LHDN)",
    ),

    # ── Replacements for the old hand-written "Individual Income Tax Rates" chunk ─────────────
    # That one chunk mixed reliefs, e-filing deadlines, RPGT, stamp duty and SST under a rate-table
    # title and cited a dead URL, so a question on any of them scored low on relevance even when the
    # chunk held the answer (live eval 2026-11-16: form-be-deadline correct at confidence 0.37,
    # sst-registration-threshold correct at 0.55). One official source per topic instead. Page
    # structures were read with scripts/inspect_page.py on 2026-11-16; the build sandbox cannot reach
    # these hosts, so read each dry-run's previews before a live run.
    Source(
        name="lhdn-tax-reliefs",
        url="https://www.hasil.gov.my/en/individu/pelepasan-cukai/",
        kind="html", domain="tax", ministry="Lembaga Hasil Dalam Negeri (LHDN)", language="en",
        notes=(
            "LHDN 'Tax Relief' page: one accordion item (table) per year of assessment (11 tables). "
            "Holds the spouse relief (RM4,000) and the EPF + life insurance combined limit (RM7,000, EPF "
            "RM4,000 within it) that the old chunk quoted only as 'up to RM7,000'. Only the CURRENT year is "
            "ingested (lhdn_accordion_current): ten past years of near-identical tables filled the top-5 "
            "retrieval slots and pushed the current one out; migration 061 removes those already ingested."
        ),
        require_host_suffix="hasil.gov.my", extractor="lhdn_accordion_current", title="Individual Tax Reliefs (LHDN)",
    ),
    Source(
        name="lhdn-withholding-tax",
        url="https://www.hasil.gov.my/en/perundangan/cukai-pegangan/",
        kind="html", domain="tax", ministry="Lembaga Hasil Dalam Negeri (LHDN)", language="en",
        notes=(
            "LHDN 'Withholding Tax' page (accordion with one rate table): section 109 rates on payments "
            "to non-residents, e.g. royalties 10%. No page told the corpus this before."
        ),
        require_host_suffix="hasil.gov.my", extractor="lhdn_accordion", title="Withholding Tax (LHDN)",
    ),
    Source(
        name="lhdn-rpgt-rates",
        url="https://www.hasil.gov.my/en/ckht/kadar-cukai-keuntungan-harta-tanah/",
        kind="html", domain="tax", ministry="Lembaga Hasil Dalam Negeri (LHDN)", language="en",
        notes=(
            "LHDN 'RPGT Rates' page: three tables (Part I, II and III disposers of Schedule 5 RPGTA), each "
            "rate by holding period and disposal date. Part I from 1.1.2022: 30% within 2 years and in the "
            "3rd year, 20% in the 4th, 15% in the 5th, 0% from the 6th. Plain text-editor content, not an "
            "accordion, hence the lhdn_content extractor."
        ),
        require_host_suffix="hasil.gov.my", extractor="lhdn_content", title="Real Property Gains Tax Rates (LHDN)",
        date_inference="off",
    ),
    Source(
        name="customs-sst-registering-business",
        url="https://mysst.customs.gov.my/registering-business/",
        kind="html", domain="tax", ministry="Jabatan Kastam Diraja Malaysia (Royal Malaysian Customs)", language="en",
        notes=(
            "MySST 'Registering Business': Essential Addons accordion (10 items, tables of thresholds by "
            "category: sales tax and service tax RM500,000, higher thresholds for some services). The old "
            "chunk answered the SST threshold from a rate-table page."
        ),
        require_host_suffix="customs.gov.my", extractor="eael_accordion", title="SST: Registering a Business (Customs)",
    ),
    Source(
        name="customs-sst-faq-business",
        url="https://mysst.customs.gov.my/faq-business/",
        kind="html", domain="tax", ministry="Jabatan Kastam Diraja Malaysia (Royal Malaysian Customs)", language="en",
        notes=(
            "MySST business FAQ (a ~1 MB page: one accordion item per question). Dry-run first and check the "
            "chunk count before a live run: it adds a lot of text to a corpus where tax chunks are few."
        ),
        require_host_suffix="customs.gov.my", extractor="eael_accordion", title="SST: Business FAQ (Customs)",
    ),
    Source(
        name="lhdn-stamp-duty-first-schedule-guideline",
        url="https://www.hasil.gov.my/wp-content/uploads/garis-panduan-pengenaan-duti-setem-jadual-pertama-as-1949.pdf",
        kind="pdf", domain="tax", ministry="Lembaga Hasil Dalam Negeri (LHDN)", language="bm",
        notes=(
            "LHDN guideline on charging stamp duty under the First Schedule of the Stamp Act 1949 (Bahasa "
            "Malaysia PDF, 47 pages). Section C.2.1 (p. 11) states the item 32(a) transfer tiers (RM1 per RM100 "
            "on the first RM100,000, RM2 up to RM500,000, RM3 up to RM1 million, RM4 above), and 32(aa)/32(ab) "
            "the foreign-buyer rates (RM4, and RM8 on residential from 1 January 2026). Checked 2026-11-16. "
            "(LHDN's 'Stamp Duty FAQ' PDF was dropped: it is about e-Stamp procedure, not rates.)"
        ),
        require_host_suffix="hasil.gov.my", identity_terms=("duti setem",), date_inference="off",
    ),
    Source(
        name="lhdn-filing-programme-2026",
        url="https://www.hasil.gov.my/wp-content/uploads/rf-filing-programme-for-2026.pdf",
        kind="pdf", domain="tax", ministry="Lembaga Hasil Dalam Negeri (LHDN)", language="en",
        notes=(
            "LHDN return form filing programme for 2026 (years of assessment 2025): due dates and e-Filing "
            "grace periods by form and category, e.g. Form BE 30 April + 15 May e-Filing, Form B 30 June + "
            "15 July. A table PDF: read the dry-run, text extraction may scramble it. Dated for the 2026 "
            "filing season, so it needs replacing each year (a candidate for a scheduled check)."
        ),
        require_host_suffix="hasil.gov.my", identity_terms=("filing programme",), date_inference="off",
    ),
)

# ── Belanjawan 2026 (Budget 2026) — tabled 10 October 2025 ──────────────
# Budget 2026 is the baseline Budget 2027 changes: questions like "what is the
# individual tax relief?" need both, or an answer states a 2026 rule as if the
# 2027 announcement did not exist (or the reverse). Same five documents and
# naming MOF used for 2027 (these 2026 paths are the pattern the 2027 URLs were
# derived from, and the 2027 files then resolved and ingested), but THESE URLS
# WERE NOT FETCHED: the build sandbox cannot reach belanjawan.mof.gov.my. Run
# `python -m scripts.check_sources` and read a dry-run before any live ingest;
# a 404 means MOF named a file differently, so fix the URL, never guess further.
# require_host_suffix / identity_terms stop a redirect or stale file at the same
# path from being filed as the 2026 Budget. The tax-measures appendix (where the
# effective years of the tax changes are stated) is not listed for the same
# reason as the 2027 one: its filename is not predictable. Add it from MOF's
# Budget 2026 download page.
_BUDGET_2026_TABLED = date(2025, 10, 10)
_BUDGET_2026_BASE = "https://belanjawan.mof.gov.my/pdf/belanjawan2026"

BUDGET_2026_SOURCES: tuple[Source, ...] = (
    Source(
        name="belanjawan-2026-ucapan-bm",
        url=f"{_BUDGET_2026_BASE}/ucapan/ub26.pdf",
        kind="pdf", domain="finance", ministry="Kementerian Kewangan Malaysia (MOF)", language="bm",
        notes="Ucapan Belanjawan 2026 — the original-language Budget speech.",
        announced_date=_BUDGET_2026_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2026",),
    ),
    Source(
        name="belanjawan-2026-speech-en",
        url=f"{_BUDGET_2026_BASE}/ucapan/bs26.pdf",
        kind="pdf", domain="finance", ministry="Kementerian Kewangan Malaysia (MOF)", language="en",
        notes="Budget 2026 speech — MOF's English translation of ub26.pdf.",
        announced_date=_BUDGET_2026_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2026",),
    ),
    Source(
        name="belanjawan-2026-fiscal-outlook-en",
        url=f"{_BUDGET_2026_BASE}/revenue/fiscal_outlook_2026.pdf",
        kind="pdf", domain="finance", ministry="Kementerian Kewangan Malaysia (MOF)", language="en",
        notes="Fiscal Outlook 2026 — revenue, expenditure, Medium-Term Fiscal Framework.",
        announced_date=_BUDGET_2026_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2026",),
    ),
    Source(
        name="belanjawan-2026-tinjauan-fiskal-bm",
        url=f"{_BUDGET_2026_BASE}/hasil/tinjauan_fiskal_2026.pdf",
        kind="pdf", domain="finance", ministry="Kementerian Kewangan Malaysia (MOF)", language="bm",
        notes="Tinjauan Fiskal 2026 — BM edition of the Fiscal Outlook.",
        announced_date=_BUDGET_2026_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2026",),
    ),
    Source(
        name="belanjawan-2026-economic-outlook-en",
        url=f"{_BUDGET_2026_BASE}/economy/economic-2026.pdf",
        kind="pdf", domain="finance", ministry="Kementerian Kewangan Malaysia (MOF)", language="en",
        notes="Economic Outlook 2026 — macro context behind the Budget's figures.",
        announced_date=_BUDGET_2026_TABLED, route_domains=False,
        require_host_suffix="mof.gov.my", identity_terms=("2026",),
    ),
)

# ── Belanjawan 2027 (Budget 2027) — tabled 9 October 2026 ───────────────
# These URLs are PREDICTED, not verified: they follow the exact paths MOF
# used for Budget 2026 (belanjawan2026/ucapan/ub26.pdf, bs26.pdf,
# revenue/fiscal_outlook_2026.pdf, hasil/tinjauan_fiskal_2026.pdf,
# economy/economic-2026.pdf), with 2026 → 2027. The PDFs don't exist until
# tabling day, so available_from holds them back until then; from 9 Oct a
# 404 in check_sources means MOF changed the naming and the URL needs fixing
# here — never cite a guessed URL that didn't resolve. The tax-measures PDF is
# deliberately absent: its filename changed between 2025 and 2026, so it
# can't be predicted and must be added once it's published.
_BUDGET_2027_TABLED = date(2026, 10, 9)
_BUDGET_2027_BASE = "https://belanjawan.mof.gov.my/pdf/belanjawan2027"
_MOF = "Kementerian Kewangan Malaysia (MOF)"

BUDGET_2027_SOURCES: tuple[Source, ...] = (
    Source(
        name="belanjawan-2027-ucapan-bm",
        url=f"{_BUDGET_2027_BASE}/ucapan/ub27.pdf",
        kind="pdf", domain="finance", ministry=_MOF, language="bm",
        notes="Ucapan Belanjawan 2027 — the original-language Budget speech.",
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2027",),
    ),
    Source(
        name="belanjawan-2027-speech-en",
        url=f"{_BUDGET_2027_BASE}/ucapan/bs27.pdf",
        kind="pdf", domain="finance", ministry=_MOF, language="en",
        notes="Budget 2027 speech — MOF's English translation of ub27.pdf.",
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2027",),
    ),
    Source(
        name="belanjawan-2027-fiscal-outlook-en",
        url=f"{_BUDGET_2027_BASE}/revenue/fiscal_outlook_2027.pdf",
        kind="pdf", domain="finance", ministry=_MOF, language="en",
        notes="Fiscal Outlook 2027 — revenue, expenditure, Medium-Term Fiscal Framework.",
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2027",),
    ),
    Source(
        name="belanjawan-2027-tinjauan-fiskal-bm",
        url=f"{_BUDGET_2027_BASE}/hasil/tinjauan_fiskal_2027.pdf",
        kind="pdf", domain="finance", ministry=_MOF, language="bm",
        notes="Tinjauan Fiskal 2027 — BM edition of the Fiscal Outlook.",
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=True,
        require_host_suffix="mof.gov.my", identity_terms=("2027",),
    ),
    Source(
        name="belanjawan-2027-economic-outlook-en",
        url=f"{_BUDGET_2027_BASE}/economy/economic-2027.pdf",
        kind="pdf", domain="finance", ministry=_MOF, language="en",
        notes="Economic Outlook 2027 — macro context behind the Budget's figures.",
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=False,
        require_host_suffix="mof.gov.my", identity_terms=("2027",),
    ),
    Source(
        name="belanjawan-2027-tax-measures",
        url=f"{_BUDGET_2027_BASE}/ucapan/tax-measures.pdf",
        kind="pdf", domain="tax", ministry=_MOF, language="en",
        notes=(
            "Budget 2027 tax measures (appendices): states the year of assessment each change "
            "starts, which the speech does not. UNVERIFIED: the URL was supplied by the user, "
            "not seen by the build sandbox; check_sources decides."
        ),
        available_from=_BUDGET_2027_TABLED, announced_date=_BUDGET_2027_TABLED, route_domains=False,
        require_host_suffix="mof.gov.my",
        # The contents page names the document but never the year, so check for its title.
        # The year comes from the pinned mof.gov.my host and the /belanjawan2027/ path; read
        # the dry-run preview for the years of assessment before a live ingest.
        identity_terms=("income tax rates for resident individual",),
        date_inference="future_start",
    ),
)

# The Budget 2027 tax-measures appendix (belanjawan-2027-tax-measures) states which year of
# assessment each change starts, which the speech does not. Its URL was supplied by a person, not
# fetched by the build sandbox: confirm it with check_sources and read a dry-run before a live
# ingest. Do not ingest secondary summaries (PwC, Deloitte, news): citations must be official.

# ── tax: Program Khas Pengakuan Sukarela (PKPS) Duti Setem 2026 ─────────────────────
# A penalty waiver for late-stamped instruments (executed 1 Jan 2023 - 31 Dec 2025), not a duty
# exemption: the duty stays payable. Originally 1 Jan - 30 Jun 2026, extended on 26 Jun 2026 to
# 31 Dec 2026. Official HASiL documents only; secondary summaries (law firms, press) are not
# ingested because citations must be official.
# All four URLs returned HTTP 200 on 23 Dec 2026. The guideline and the statement were ingested
# that day (openai embedding column only). Both FAQs are held back: see their known_broken note.
# The programme ends 31 Dec 2026: after that, review the chunks (scripts.review_supersede) so
# answers stop describing it as open. date_inference is "off" because the text is full of
# instrument-date windows (2023-2025) that must not be read as validity dates.
_LHDN = "Lembaga Hasil Dalam Negeri (LHDN)"
_HASIL_UPLOADS = "https://www.hasil.gov.my/wp-content/uploads"

PKPS_SOURCES: tuple[Source, ...] = (
    Source(
        name="lhdn-pkps-guideline",
        url=f"{_HASIL_UPLOADS}/garis-panduan-operasi-layanan-khas-penalti-di-bawah-seksyen-47a-akta-setem-1949-bagi-program-khas-pengakuan-sukarela-duti-setem-2026-1.pdf",
        kind="pdf", domain="tax", ministry=_LHDN, language="bm",
        notes="Operational guideline for PKPS Duti Setem 2026: s.47A penalty remission, eligibility, period (updated 29 Jun 2026).",
        title="Garis Panduan Operasi PKPS Duti Setem 2026 (LHDN)",
        require_host_suffix="hasil.gov.my", identity_terms=("pengakuan sukarela",),
        date_inference="off",
    ),
    Source(
        name="lhdn-pkps-faq-bm",
        url=f"{_HASIL_UPLOADS}/soalan-lazim-faq-pengecualian-penalti-program-pengakuan-khas-sukarela-pkps-duti-setem-2026.pdf",
        kind="pdf", domain="tax", ministry=_LHDN, language="bm",
        notes="LHDN FAQ (BM) on the PKPS Duti Setem 2026 penalty waiver: who qualifies, how to claim, audit protection.",
        title="Soalan Lazim PKPS Duti Setem 2026 (LHDN)",
        require_host_suffix="hasil.gov.my", identity_terms=("pengakuan sukarela",),
        date_inference="off",
        known_broken="28 Jan 2026 edition still says PKPS ends 30 Jun 2026; superseded by the 31 Dec extension. Do not ingest.",
    ),
    Source(
        name="lhdn-pkps-faq-en",
        url=f"{_HASIL_UPLOADS}/FAQ_Penalty_Exemption_Under_The_Special_Voluntary_Disclosure_Programme_PKPS_For_Stamp_Duty_2026.pdf",
        kind="pdf", domain="tax", ministry=_LHDN, language="en",
        notes="LHDN FAQ (EN) on the Special Voluntary Disclosure Programme (PKPS) for stamp duty 2026.",
        title="FAQ: PKPS Stamp Duty 2026 Penalty Exemption (LHDN)",
        require_host_suffix="hasil.gov.my", identity_terms=("voluntary disclosure",),
        date_inference="off",
        known_broken="28 Jan 2026 edition still says PKPS ends 30 Jun 2026; superseded by the 31 Dec extension. Do not ingest.",
    ),
    Source(
        name="lhdn-pkps-extension-statement",
        url=f"{_HASIL_UPLOADS}/20260626-kenyataan-media-hasil-lanjutan-pkps-duti-setem-sehingga-31-dis-2026.pdf",
        kind="pdf", domain="tax", ministry=_LHDN, language="bm",
        notes="LHDN media statement of 26 Jun 2026 extending PKPS Duti Setem from 30 Jun to 31 Dec 2026.",
        title="Kenyataan Media: Lanjutan PKPS Duti Setem hingga 31 Disember 2026 (LHDN)",
        announced_date=date(2026, 6, 26),
        require_host_suffix="hasil.gov.my", identity_terms=("pengakuan sukarela",),
        date_inference="off",
    ),
)

SOURCES = SOURCES + BUDGET_2026_SOURCES + BUDGET_2027_SOURCES + PKPS_SOURCES

SOURCES_BY_NAME: dict[str, Source] = {s.name: s for s in SOURCES}


def scheduled_sources() -> tuple[Source, ...]:
    """Sources a scheduled run should try: everything not marked known_broken."""
    return tuple(s for s in SOURCES if not s.known_broken)


def get_source(name: str) -> Source:
    """Look up a registered source by name, or raise with the valid choices."""
    try:
        return SOURCES_BY_NAME[name]
    except KeyError:
        raise KeyError(
            f"unknown source {name!r} — registered sources: "
            f"{', '.join(sorted(SOURCES_BY_NAME))}"
        ) from None
