"""Ticket-level evidence; no database access or domain-specific rules."""
from collections import Counter, defaultdict
from itertools import combinations


def analyze(events, support=3, anchor=None):
    cases = defaultdict(list)
    for event in events:
        cases[event.ticket].append(event)

    freq, pairs, errors, paths, variants = (Counter() for _ in range(5))
    eligible = repeated = unknown = 0
    for rows in cases.values():
        hits = sorted({e.activity for e in rows if e.success is True})
        eligible += bool(hits)
        freq.update(hits)
        pairs.update(combinations(hits, 2))
        errors.update(e.activity for e in rows if e.success is False)
        unknown += sum(e.success is None for e in rows)

        # Same-second ties are unordered. Keep the raw failure count above.
        timeline = defaultdict(set)
        for e in rows:
            timeline[e.at].add((e.activity, e.success, e.channel))
        repeated += len(rows) - sum(map(len, timeline.values()))
        steps = tuple(tuple(sorted(timeline[t], key=str)) for t in sorted(timeline))
        paths[steps] += 1
        if anchor and anchor in hits:
            others = tuple(x for x in hits if x != anchor)
            variants[rows[0].resource, rows[0].parameter_set, others] += 1

    links = [
        dict(a=a, b=b, tickets=n,
             confidence_ab=round(n / freq[a], 4),
             confidence_ba=round(n / freq[b], 4),
             lift=round(n * eligible / (freq[a] * freq[b]), 4))
        for (a, b), n in pairs.most_common() if n >= support
    ]
    return dict(
        tickets=len(cases), eligible=eligible, rows=len(events),
        possible_repeats=repeated, unknown_results=unknown,
        activities=dict(freq.most_common()), associations=links,
        failures=dict(errors.most_common()),
        sequences=[dict(steps=[[dict(activity=a, success=s, channel=c)
                                for a,s,c in group] for group in path], tickets=n)
                   for path,n in paths.most_common(30)],
        anchor=anchor,
        variants=[dict(resource=r, parameter_set=j, other_successes=acts, tickets=n)
                  for (r,j,acts),n in variants.most_common(30)],
    )
