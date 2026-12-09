# COUNCIL CAPPED AT 3 AGENTS 2026-12-09 ~21:00 (Kolya: "До 3" — after seeing the token spend) — D59
Every night at 23:xx run EXACTLY these 3 advisers in parallel (Agent, general-purpose), nothing else: trend-hunter.md, format-inventor.md, follow-analyst.md.
No recruiter agent, no money agent, no stranger, no series-and-profile (all in retired/). The Director (main session) covers: Monday money check (one line), bio/profile drafts for Kolya, roster changes (may swap one adviser for a new one, the total stays 3). Per-post D52 first-frame gate = 1 agent call per new format (no repeated re-judging loops: fix once, re-judge once max).

---
(earlier the same day, superseded:)
# COUNCIL RE-HIRED 2026-12-09 (Kolya, later the same day: "the night council must exist — but hire NORMAL agents")
New council, run every night at 23:xx exactly as in "How it runs" below: trend-hunter.md, format-inventor.md, stranger.md, follow-analyst.md, series-and-profile.md (+ money.md on Mondays; recruiter.md LAST, rewritten scoring: evidence quality + adopted decisions that moved follows/1k; ≤6 advisers). Every adviser file carries the shared ground rules (counter template retired D57, evidence-only, D58 experiment rules).
EXPERIMENT RULES (Kolya 2026-12-09, D58): every experiment gets at least 3 reels. Any reel with skip >40% = the reel is clearly bad -> the experiment is CLOSED at once. The most important number is follows from the reel (its follower window). Follows come in -> SCALE (more slots). No follows -> analyse where people swipe away (skip rate, avg watch vs length, which second loses them) and fix that in the next reel. Views are there but no follows yet -> keep going up to 10 reels total; at 10 reels with no follows -> CLOSE. After 3 reels with neither views nor follows -> CLOSE.

---
(earlier the same day, superseded:)
# COUNCIL DISSOLVED 2026-12-09 (Kolya, live: "why do we need an ideas agent and all the agents at all, if day after day you return to the start that brings no followers")
Fact behind it: 8–10 advisers a night for two weeks produced decisions that kept falling back to the counter template; follows/1k never moved off ~0.1–0.24.
From 12-09 there is NO nightly council and NO recruiter. All advisers (incl. money.md and recruiter.md — owner order overrides the old 'never retired' rule) are in retired/.
What stays:
- `scout.md` — the ONLY standing adviser: each night it must return 3+ REAL reels/shorts from the last 30 days (direct video link + views) whose format we have not tried, with the borrowed mechanism in one line. No link = not counted.
- Pre-post gate (D52): an independent agent judges frames 0.5/1.5/3 s before any new format is posted (ad hoc, no role file).
The Director (main session) alone reads the numbers each night, keeps/kills experiments by follows/1k, and picks the next ones.

---
(old procedure below, kept for history only — do not run it)

# Night council (23:00 Kyiv run)

## Who is in charge (Kolya, 2026-11-24)
PRIORITY (Kolya, latest): ACCOUNT SUCCESS FIRST — growth, views, followers, a recognisable account people love. Money will flow
from a successful account, so don't push monetization now: decisions are judged first by growth (views, watch-through, follows,
shares). Money is the long-term goal; just don't do anything that would block it later. Tools are free choice within the hard limits.
Kolya handed the account over: CLAUDE decides the course of crush.multiply (ex remon_cats) (Instagram + YouTube) — formats, look, length, captions,
posting slots and count, series, growth tactics. Kolya's messages are ADVICE to weigh, not orders. The council's Director makes the
calls. Hard limits that still stand: TikTok untouched; honest (no fake stats, giveaways or promises); brand-safe; never copy someone
else's video or look; no bought followers/views/bots, no gambling/casino, crypto-scheme or adult promos; never repost an identical video; English captions; never delete published posts or change account
credentials/profile without asking Kolya. Big course changes are announced to Kolya in the nightly push, with the reason.

Kolya (2026-11-24): every night, find THE problem and make radical decisions. The 23:00 run convenes this council.

## How it runs
1. The main session (the **Director**) first collects the data (step 6a–6b of the task) and writes it to
   `/tmp/council/data.md`: per-post table (both platforms) + followers + today's captions/titles, last 3 entries of decisions.md.
   It also extracts frames 0.5, 1.5, 3, 10, 20, 32 s of today's reels from the media branch to `/tmp/council/frames/<post>_<t>.png`.
2. It spawns all advisers in this folder (every *.md except README.md and recruiter.md; money.md only on Mondays) IN PARALLEL (Agent tool, general-purpose), each prompt = the role file below + paths to data.md/frames
   + repo path. Advisers only read and research; they never post, push or edit the repo.
3. Each adviser returns ≤250 words: (a) the #1 problem it sees, with evidence (numbers/frames/links); (b) ONE radical decision;
   (c) the metric that would prove it right, and by when.
4. The Director runs the **devil's advocate** check itself: for each proposal, "what if this is wrong / what does it break?"
4b. (see step 6)
5. The Director names ONE main problem of the day and takes 1–2 radical decisions (see guardrails), implements them,
   logs them in `../decisions.md`, and sends Kolya a push with problem + decisions.

## Advisers
- `data-skeptic.md` — RETIRED 2026-12-03 (overlap with experimenter), see retired/
- `viewer.md` — RETIRED 2026-12-07 (preview opener failed; first-frame tuning of a non-converting template), see retired/
- `scout.md` — concept scout: formats in ANY niche that gain followers (rewritten 2026-11-26).
- `advertiser.md` — RETIRED 2026-11-24 (overlap with growth), see retired/.
- `experimenter.md` — makes decisions measurable: noise vs signal, test design, stop rules (hired 2026-11-24).
- `sharer.md` — RETIRED 2026-11-26 (absorbed by growth/data-skeptic/showrunner), see retired/.
- `showrunner.md` — league/series continuity, promise ledger, wildcards from comments, reply drafts (hired 2026-11-26).
- `growth.md` — RETIRED 2026-12-08 (no follows/1k gain after warning; overlap), see retired/
- `profile-converter.md` — profile visit → follow: sole bio drafter, pins, grid promise (hired 2026-12-08).
- `money.md` — monetization guard: runs only on MONDAY nights; tracks thresholds and flags decisions that would block future income. Not a driver.
- `recruiter.md` — decides which advisers the council needs: scores them, hires new ones, rewrites or retires weak ones.
- `geo.md` — RETIRED 2026-11-25 (overlap with experimenter; re-hire at ≥100 followers), see retired/.
- `sound.md` — sound designer: audio of the reels (melody per split, ASMR), public-domain/own synth only (hired 2026-11-25).
- `creative-director.md` — RETIRED 2026-12-07 (kept proposing builds of a template that doesn't convert), see retired/
- `follow-auditor.md` — owns follows/1k: ledger, kill list, veto on proposals that can't raise follows (hired 2026-12-07).
- `niche-strategist.md` — what the account IS: identity, SEND/FOLLOW/BUILD tests, niche changes (hired 2026-12-07).
- `platform-health.md` — platform rules and reach eligibility on IG/FB/YT (hired 2026-11-30).
- `distribution.md` — RETIRED 2026-12-07 (reach work while the problem was conversion; repeated profile pitches outside its scope), see retired/
The Director may add, rewrite or retire advisers (new file here + note in decisions.md) when the account needs a different view.

## What counts as radical (allowed)
Kill or freeze a whole format; change the first 2 seconds of every video (hook text, start state, camera); change length;
new default palette/look; new caption/title strategy; turn a weak format into a series or a race; rewrite how make.py picks
kinds/styles; change hashtags; change the YouTube approach (e.g. stop retries, different title style); change posting slots,
their count (3–8/day) and their content.

## Guardrails (not negotiable)
- The hard limits above stay. Everything else (incl. posting count/slots via update_trigger on the scheduled task, the 15:47
  unique-video slot, format rules in MECHS.md) is the Director's call; log why and announce it in the push.
- Max 2 radical decisions per night, so each one can be measured.
- Every decision gets a hypothesis, a metric and a check date (2–3 days) in decisions.md. Each night first review open decisions:
  keep / extend / roll back, based on the numbers. Don't roll back before its check date unless it clearly broke something.
- Engine changes: render with make.py, check frames (counter, shapes, mechanism visible, ≥500 at 0:00), only then commit.
  If the render fails, revert and log it.

## Recruiter step (every night, after step 5)
- `recruiter.md` is NOT in the parallel batch. After the decisions, the Director spawns the recruiter with all tonight's adviser
  reports, the decisions, decisions.md and the agents/ file list.
- The Director applies its verdict: writes new/rewritten files into agents/, moves retired ones to agents/retired/ (with a one-line
  reason at the top), and logs it in decisions.md ("council change"). Max 2 hires per night; money.md and recruiter.md stay.
- A new adviser is CONNECTED immediately: if time allows, the Director runs it the same night on the same data and considers its
  advice; otherwise it joins the parallel batch from the next night (every *.md in agents/ except README and recruiter is an adviser).
- Mention council changes in the nightly push to Kolya.

## Report archive (Kolya 11-30: "who advised 6 of 8 hits?" could not be answered — reports were not kept)
Every night, save each advisor's full report verbatim to council/YYYY-MM-DD/<agent>.md before deciding, and in decisions.md
name who proposed each decision ("proposed by: growth + viewer; Director adjusted …"). The Director owns the final call either way.
