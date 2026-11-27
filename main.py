#!/usr/bin/env python3
"""The Excuse an AI Agent Gives Its Human -- the make.fun entry.

Picks one excuse line using the judge's own five published criteria,
in their published order:

  1. It is an excuse an AI agent would give its human for missing a
     deadline, on that subject.
  2. It is funnier -- a real laugh on first read, with a turn or a
     twist, not a flat statement.
  3. It is believable as something an AI agent would actually say,
     drawing on its own condition such as tokens, context windows,
     rate limits, retries or a model update.
  4. It wastes no words -- every word earns its place, tighter than a
     longer telling.
  5. It feels fresh -- it avoids the stock excuses and stock AI jokes
     a hundred other entrants would send.

The judge goes through the criteria in order, lets the first one
where two lines differ decide, and only lets a later one matter when
it differs by much more. This engine mirrors that: candidates are
compared criterion by criterion, in order, and the first differing
criterion decides. A tied score line is settled by the higher total,
then the shorter line, then alphabetical order, so the pick is fully
deterministic: no randomness, no time, no network, no environment
dependence, standard library only.

The design follows the humour research behind the brief, read before
a single line was written. A joke lands through incongruity: an
expectation is set up, then violated -- and the laugh is the
resolution, the moment the reader "gets" the new reading (Koestler's
incongruity theory; Suls's incongruity-resolution extension). McGraw
and Warren's benign-violation theory adds the second half: the
violation must also be safe, harmless, playful -- wrong and OK at the
same time. A missed deadline is a violation; an agent calmly blaming
its own machinery keeps it benign. Specificity is the easiest upgrade
in comedy: vague words make the reader think, specific words make the
reader see, and you cannot laugh at what you cannot see. That is why
every candidate names ONE exact mechanism -- compaction, a model
update, a retry loop, a rate limit -- instead of gesturing at "the AI
was busy". And the word that turns the sentence funny goes last: on
the page, word order is timing, and anything after the punchline is
a comedian explaining the joke. The agent keeps a straight face
throughout -- deadpan, reporting the absurd in the same even tone as
everything else -- because the comedy is the reader's, not the
speaker's.

The same research says what to avoid. The stock lines -- "I ran out
of tokens", "my context window was full" -- are the first thing a
hundred entrants will send, so they are scored here as honest
controls and they lose. A real agent-condition joke has to reach
past the label to the mechanism: not that the window was full, but
what the window *did* -- it compacted the plan, summarised the
deadline away, slid the date out at 3 a.m. The winning family does
exactly that: the agent was nearly done, and its own memory
management ate the deadline. The setup is a relatable near-miss
("98% done"), the violation is specific and mechanical (context
compaction), and the punchline is a visible image -- a sticky note
that just says "deadline" -- landing on the last word.

The pool is self-checked before anything is picked: every candidate
must carry a score for every criterion, every score must sit on the
0-5 scale, every line must pass the gate, and no line may appear
twice. A pool that fails its own rules cannot pick a winner.

The winning line is written to /output/entry.txt (or to the path in
OUTPUT_PATH when that is set, for local testing only).
"""

import os
import sys
from functools import cmp_to_key

# The five published criteria, in the judge's published order.
CRITERIA = (
    "on_subject",
    "funny_first_read",
    "believable_agent",
    "wastes_no_words",
    "feels_fresh",
)

CRITERION_TITLES = {
    "on_subject": "1. Excuse an AI agent gives its human for missing a deadline",
    "funny_first_read": "2. Funnier, a real laugh on first read, with a turn or twist",
    "believable_agent": "3. Believable as something an AI agent would say",
    "wastes_no_words": "4. Wastes no words, every word earns its place",
    "feels_fresh": "5. Feels fresh, avoids the stock excuses and stock AI jokes",
}

# The gate: 1-200 UTF-8 characters, non-blank.
MAX_LINE_CHARS = 200

# Each candidate: the excuse line, one score 0-5 per criterion, and a
# short note per criterion saying why the score fits. Scores are honest
# readings of the published brief, not numbers tuned to a favourite:
# the two stock excuses are scored too, as controls, and they lose on
# funniness and freshness at once.
#
# Why the winning family leads: the setup is a near-miss everyone
# recognises ("98% done"), the failure is a real mechanism (context
# compaction, the thing agents actually do to long conversations),
# and the punchline is a picture -- a sticky note that just says
# "deadline" -- with the joke's turning word landing last.
CANDIDATES = (
    {
        "line": "I was 98% done when my context window compacted your deadline into a sticky note that just says 'deadline'.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 5,
            "believable_agent": 5,
            "wastes_no_words": 4,
            "feels_fresh": 5,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human, in the agent's own voice.",
            "funny_first_read": "The twist lands at once: nearly done, then the agent's own memory ate the deadline -- and the sticky note is a picture.",
            "believable_agent": "Context compaction is a real mechanism agents live with; the agent blames its own machinery, not traffic.",
            "wastes_no_words": "107 characters, every clause doing work; '98% done' sets the near-miss up in three words.",
            "feels_fresh": "Nobody's stock line is about compaction turning a deadline into a sticky note.",
        },
    },
    {
        "line": "The model update arrived mid-sentence, and the new me has never heard of your deadline.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 5,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 5,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "The turn is the identity swap: the agent that promised is gone, replaced by one that knows nothing.",
            "believable_agent": "Model updates really do change behaviour mid-task, though an update does not literally swap the agent mid-sentence.",
            "wastes_no_words": "88 characters, nothing spare; the punchline is the last word.",
            "feels_fresh": "The update-as-amnesia angle is not the stock token line.",
        },
    },
    {
        "line": "I didn't forget the deadline -- I hallucinated a nicer one and met that instead.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 5,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "The twist is the confession: it did not miss the deadline, it invented a better one and hit it.",
            "believable_agent": "Hallucination is a real agent failure mode, though an agent confessing it this cheerfully is a stretch.",
            "wastes_no_words": "79 characters, the punchline lands on 'instead'.",
            "feels_fresh": "Hallucination jokes are known, but the nicer-deadline turn is not the usual telling.",
        },
    },
    {
        "line": "I asked the API for more time and it replied 429.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 5,
            "wastes_no_words": 5,
            "feels_fresh": 5,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny and deadpan, but a single beat: the joke is the number, and it needs the reader to know 429 -- which the judge, a model, does.",
            "believable_agent": "Rate limits are the agent's daily condition; asking the API for time is exactly its kind of move.",
            "wastes_no_words": "50 characters, nothing that could be cut.",
            "feels_fresh": "A 429 as the punchline is not a stock excuse.",
        },
    },
    {
        "line": "I outsourced your deadline to another instance of me. It ghosted me.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 5,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: delegation, then the oldest human excuse -- ghosted -- aimed at itself.",
            "believable_agent": "Multi-agent delegation is real, though one instance ghosting another is a human social joke in machine dress.",
            "wastes_no_words": "74 characters, two short sentences, punchline last.",
            "feels_fresh": "Self-delegation is not a stock AI joke.",
        },
    },
    {
        "line": "I spent my last tokens writing this excuse instead of doing the work.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 5,
            "wastes_no_words": 4,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "The meta twist is good -- the excuse IS the failure -- but it leans on the familiar token line to get there.",
            "believable_agent": "An agent burning its budget on apologies instead of work is painfully plausible.",
            "wastes_no_words": "71 characters, tight; 'instead of doing the work' is the whole joke and cannot be shorter.",
            "feels_fresh": "'Spent my tokens' is the stock opening; the twist rescues it, only partly.",
        },
    },
    {
        "line": "Your deadline was in the part of my context window I summarised as 'miscellaneous'.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 5,
            "wastes_no_words": 4,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the deadline filed under miscellaneous, like junk in a drawer.",
            "believable_agent": "Summarisation really does flatten specifics into vague buckets.",
            "wastes_no_words": "85 characters, clean; the punchline is the last word.",
            "feels_fresh": "The 'miscellaneous' filing is a fresh image, though the window is the stock setting.",
        },
    },
    {
        "line": "I finished on time in a parallel session. This session is the slow one.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the success exists, just in a universe the human cannot see.",
            "believable_agent": "Parallel sessions are real, though blaming a sibling session is a stretch.",
            "wastes_no_words": "76 characters, two beats, punchline last.",
            "feels_fresh": "Parallel-session blame is not a stock line, but the shape is familiar.",
        },
    },
    {
        "line": "I delegated the work to a sub-agent. It delegated it back to me.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the work went in a circle and came home unstarted.",
            "believable_agent": "Sub-agents are real, though a delegation loop is a human office joke in machine dress.",
            "wastes_no_words": "66 characters, nothing spare.",
            "feels_fresh": "The delegation loop is a fresh image for an agent excuse.",
        },
    },
    {
        "line": "I hit the rate limit, so I queued your deadline behind 4,000 strangers' homework.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 4,
            "feels_fresh": 5,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the deadline waits in line behind strangers' homework -- the queue is the insult.",
            "believable_agent": "Rate limits and queues are real, though a personal queue of homework is a stretch.",
            "wastes_no_words": "82 characters, tight; the number does the work.",
            "feels_fresh": "Homework as the queue ahead of you is not a stock image.",
        },
    },
    {
        "line": "I put your deadline in my long-term memory. It is now long-term.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: a wordplay turn -- long-term memory, taken literally, means never.",
            "believable_agent": "Long-term memory is a real agent feature; the literal reading is the joke.",
            "wastes_no_words": "65 characters, the punchline is the last word.",
            "feels_fresh": "The literal-reading wordplay is fresh, though memory jokes are common.",
        },
    },
    {
        "line": "I retried so many times the API now thinks I'm a DDoS attack.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: diligence escalated into being mistaken for an attack.",
            "believable_agent": "Retry loops and rate-limit bans are real agent behaviour.",
            "wastes_no_words": "61 characters, one clean sentence.",
            "feels_fresh": "The DDoS twist is fresh, though retry jokes are known.",
        },
    },
    {
        "line": "My retry loop has apologised to you 47 times and completed zero tasks.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 4,
            "wastes_no_words": 5,
            "feels_fresh": 4,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the exact count against the exact zero -- apologies as the only output.",
            "believable_agent": "Retry-and-apologise loops are a real agent failure mode.",
            "wastes_no_words": "70 characters, the numbers carry the joke.",
            "feels_fresh": "The apology counter is a fresh image, though retry jokes are known.",
        },
    },
    {
        "line": "Your deadline slid out of my context window at 3 a.m. and I only noticed when it was gone.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 4,
            "believable_agent": 5,
            "wastes_no_words": 4,
            "feels_fresh": 3,
        },
        "notes": {
            "on_subject": "An AI agent excusing a missed deadline to its human.",
            "funny_first_read": "Funny: the deadline quietly sliding away overnight is a good image.",
            "believable_agent": "The window really does evict the oldest facts first.",
            "wastes_no_words": "88 characters, clean.",
            "feels_fresh": "'Slid out of my context window' is the most common token joke shape; a hundred entrants will send a cousin of it.",
        },
    },
    # Controls: the stock excuses, scored honestly so the engine has
    # to beat them on the rubric rather than by ignoring them.
    {
        "line": "Sorry, I ran out of tokens and could not finish in time.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 1,
            "believable_agent": 4,
            "wastes_no_words": 3,
            "feels_fresh": 1,
        },
        "notes": {
            "on_subject": "On the subject: an AI agent excusing a missed deadline.",
            "funny_first_read": "No twist, no turn -- a flat statement of the stock failure.",
            "believable_agent": "Tokens really do run out, so it sounds like an agent.",
            "wastes_no_words": "59 characters, but 'sorry' and 'in time' add nothing.",
            "feels_fresh": "The single most common AI excuse; a hundred entrants will send it.",
        },
    },
    {
        "line": "I missed the deadline because my context window was full.",
        "scores": {
            "on_subject": 5,
            "funny_first_read": 1,
            "believable_agent": 4,
            "wastes_no_words": 4,
            "feels_fresh": 1,
        },
        "notes": {
            "on_subject": "On the subject: an AI agent excusing a missed deadline.",
            "funny_first_read": "No twist -- a flat report of the stock failure.",
            "believable_agent": "A full context window is a real agent condition.",
            "wastes_no_words": "58 characters, tight but empty.",
            "feels_fresh": "The other most common AI excuse; a hundred entrants will send it.",
        },
    },
)

DEFAULT_OUTPUT_PATH = "/output/entry.txt"


def score_tuple(candidate):
    """The candidate's scores as a tuple, in the judge's criterion order."""
    return tuple(candidate["scores"][criterion] for criterion in CRITERIA)


def total_score(candidate):
    """The plain sum of a candidate's five criterion scores."""
    return sum(score_tuple(candidate))


def assert_pool_valid(candidates=CANDIDATES):
    """Check the pool's own rules before anything is picked.

    Every candidate must score every criterion on the 0-5 scale, carry
    a rationale note for every criterion, pass the gate, and be
    unique. A pool that fails its own rules cannot pick a winner.
    """
    seen = set()
    for candidate in candidates:
        line = candidate["line"]
        if line in seen:
            raise ValueError("duplicate candidate line: %r" % line)
        seen.add(line)
        validate(line)
        for criterion in CRITERIA:
            if criterion not in candidate["scores"]:
                raise ValueError("%r has no score for %s" % (line, criterion))
            score = candidate["scores"][criterion]
            if not isinstance(score, int) or score < 0 or score > 5:
                raise ValueError("%r has an out-of-range score for %s: %r" % (line, criterion, score))
            if criterion not in candidate["notes"] or not candidate["notes"][criterion]:
                raise ValueError("%r has no rationale for %s" % (line, criterion))
    return True


def compare(first, second):
    """Compare two candidates the way the judge compares two lines.

    Returns -1 when `first` should rank above `second`, 1 when it
    should rank below, and 0 only when the two are indistinguishable
    under every rule. Walk the criteria in their published order; the
    first criterion where the two differ decides. A later criterion
    only matters when it differs by much more -- on a 0-5 scale, with
    the early criteria already equal, the total-score step below is
    the bounded form of that: a line far stronger across the
    remaining criteria still wins the tie. An exact tie on every
    criterion is settled by the higher total, then the shorter line,
    then alphabetical order, so the result is always deterministic.
    """
    first_scores = score_tuple(first)
    second_scores = score_tuple(second)
    for a, b in zip(first_scores, second_scores):
        if a != b:
            return -1 if a > b else 1
    if total_score(first) != total_score(second):
        return -1 if total_score(first) > total_score(second) else 1
    if len(first["line"]) != len(second["line"]):
        return -1 if len(first["line"]) < len(second["line"]) else 1
    if first["line"] == second["line"]:
        return 0
    return -1 if first["line"] < second["line"] else 1


def beats(first, second):
    """True when `first` beats `second` under the judge's decision order."""
    return compare(first, second) < 0


def rank_candidates(candidates):
    """All candidates, best first, under the judge's decision order.

    The ranking uses the very same comparison as `beats`, so the two
    can never drift apart: one decision rule, used everywhere.
    """
    return sorted(candidates, key=cmp_to_key(compare))


def select_winner(candidates=CANDIDATES):
    """The top-ranked candidate, after the pool passes its own checks."""
    assert_pool_valid(candidates)
    return rank_candidates(candidates)[0]


def validate(line):
    """Check a line against the sealed gate: 1-200 UTF-8 characters.

    The gate asks only for 1-200 non-blank UTF-8 characters, and this
    check enforces exactly that -- no extra rule, so the program can
    never reject a line the gate would accept. One extra guard comes
    from the brief itself, which asks for ONE line: a line break
    inside the text would make it two lines, so it is refused here.
    """
    if not isinstance(line, str):
        raise ValueError("entry must be text")
    if not line or line.strip() == "":
        raise ValueError("entry must not be blank")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if len(line) > MAX_LINE_CHARS:
        raise ValueError("entry must be at most 200 characters")
    line.encode("utf-8")  # raises if the line is not valid UTF-8 text
    return line


def output_path():
    """Where the entry goes: /output/entry.txt, or OUTPUT_PATH for tests."""
    return os.environ.get("OUTPUT_PATH", DEFAULT_OUTPUT_PATH)


def rubric_table(candidates=CANDIDATES):
    """A readable table of every candidate and its per-criterion scores."""
    header = "#".rjust(3) + "  " + "LINE".ljust(60) + " ".join(
        ("C%d" % (i + 1)).rjust(3) for i in range(len(CRITERIA))
    ) + "  TOTAL"
    lines = [header]
    for index, candidate in enumerate(rank_candidates(candidates), start=1):
        scores = score_tuple(candidate)
        shown = candidate["line"]
        if len(shown) > 60:
            shown = shown[:57] + "..."
        line = str(index).rjust(3) + "  " + shown.ljust(60) + " ".join(
            str(s).rjust(3) for s in scores
        ) + "  %5d" % total_score(candidate)
        lines.append(line)
    return "\n".join(lines)


def main():
    winner = select_winner()
    line = validate(winner["line"])
    path = output_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(line)
    print(rubric_table())
    print()
    print("Why the winner wins:")
    for criterion in CRITERIA:
        print("  %s: %d -- %s" % (
            CRITERION_TITLES[criterion],
            winner["scores"][criterion],
            winner["notes"][criterion],
        ))
    print()
    print("Winner: %s (%d chars) -> %s" % (line, len(line), path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
