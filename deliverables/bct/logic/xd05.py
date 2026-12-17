"""XD05 DAD Volume Calculation: backend rules taken from UISS XD05 (4.1 - 4.6), used to compute BCT expected values.

Source: prepare_code/uiss/XD05_Batch_DADVolumeCalculation.md (no DR XD05 yet).
Self-test against the Sample Input of the UISS: python3 deliverables/bct/logic/xd05.py
"""
from collections import defaultdict
from decimal import ROUND_DOWN, Decimal


def months_before(run_month, n):
    """The n months before the run month, oldest first (4.1). run_month 'YYYYMM'."""
    y, m = int(run_month[:4]), int(run_month[4:])
    out = []
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(f'{y}{m:02d}')
    return out[::-1]


def avg_mad(demand, part, months):
    """4.1: monthly MAD = sum of every row of the part in the month (all buyer / PD / order types).
    AVG_MAD = total / N (N fixed, a month without data counts 0), kept with 2 decimals, not rounded."""
    total = sum(Decimal(str(r['MAD'])) for r in demand if r['PART_NO'] == part and r['DEMAND_MONTH_YEAR'] in months)
    avg = (total / len(months)).quantize(Decimal('0.01'), rounding=ROUND_DOWN)
    return total, avg


def status(avg, min_mad):
    """4.2: Active (2) when AVG_MAD >= MIN_MAD, else Inactive (1)."""
    return '2' if Decimal(str(avg)) >= Decimal(str(min_mad)) else '1'


def result_mad(demand, part, months):
    """4.5: result MAD per destination = GROUPING_BUYER_CD + GROUPING_PD_CD, order types N + S summed; 0 not used."""
    acc = defaultdict(Decimal)
    for r in demand:
        if r['PART_NO'] == part and r['DEMAND_MONTH_YEAR'] in months:
            acc[r['GROUPING_BUYER_CD'] + r['GROUPING_PD_CD']] += Decimal(str(r['MAD']))
    return {d: v for d, v in acc.items() if v > 0}


def allocate(results, max_case_day):
    """4.6: Case/Day per destination. results {dest: result MAD}. Returns list of dicts in rank order."""
    ranked = sorted(results.items(), key=lambda kv: -kv[1])[:max_case_day]
    total = sum(v for _, v in ranked)
    rows = []
    for rank, (d, v) in enumerate(ranked, 1):
        target = v / total * max_case_day
        base = max(1, int(target))
        rows.append({'rank': rank, 'dest': d, 'mad': v, 'ratio': v / total, 'target': target,
                     'frac': target - int(target), 'base': base, 'case_day': base})
    s = sum(r['case_day'] for r in rows)
    while s < max_case_day:   # +1 to the largest fraction; equal fraction: higher result MAD (rank) first
        r = sorted(rows, key=lambda r: (-r['frac'], r['rank']))[0]
        r['case_day'] += 1
        r['frac'] = Decimal(-1)  # one +1 per destination per pass
        s += 1
    while s > max_case_day:   # -1 from the smallest fraction that still has more than 1
        cand = [r for r in rows if r['case_day'] > 1]
        r = sorted(cand, key=lambda r: (r['target'] - int(r['target']), -r['rank']))[0]
        r['case_day'] -= 1
        s -= 1
    return rows


def _selftest():
    months = months_before('202610', 6)
    assert months == ['202604', '202605', '202606', '202607', '202608', '202609'], months
    # Process 1 - A: 52119BZV60 monthly MAD -> total 3090.49, average 515.08
    mad = [498.67, 473.83, 498.32, 521.17, 572.16, 526.34]
    dem = [{'PART_NO': 'P', 'DEMAND_MONTH_YEAR': m, 'MAD': v, 'GROUPING_BUYER_CD': '9722D', 'GROUPING_PD_CD': '10'}
           for m, v in zip(months, mad)]
    tot, avg = avg_mad(dem, 'P', months)
    assert (tot, avg) == (Decimal('3090.49'), Decimal('515.08')), (tot, avg)
    assert [status(avg, x) for x in (500, 600, 515)] == ['2', '1', '2']
    # PART-B: 600 in 4 of 6 months -> 400 (missing months count 0)
    dem_b = [{'PART_NO': 'B', 'DEMAND_MONTH_YEAR': m, 'MAD': 600, 'GROUPING_BUYER_CD': 'x', 'GROUPING_PD_CD': 'y'}
             for m in ('202604', '202605', '202607', '202609')]
    assert avg_mad(dem_b, 'B', months)[1] == Decimal('400.00')
    # Process 2 - A: Max 16 -> 8 / 5 / 2 / 1
    a = allocate({'9722D10': Decimal('1536.16'), '9811110': Decimal('999.83'), '9618201': Decimal('448.66'),
                  '9715310': Decimal('105.84')}, 16)
    assert [r['case_day'] for r in a] == [8, 5, 2, 1], [r['case_day'] for r in a]
    # R1 Max 10, equal MAD -> 3 / 3 / 2 / 2
    assert [r['case_day'] for r in allocate({'a': Decimal(1), 'b': Decimal(1), 'c': Decimal(1), 'd': Decimal(1)}, 10)] == [3, 3, 2, 2]
    # R2 Max 3, 5 destinations -> top 3, 1 / 1 / 1
    assert [r['case_day'] for r in allocate({'a': Decimal(500), 'b': Decimal(300), 'c': Decimal(100), 'd': Decimal(60), 'e': Decimal(40)}, 3)] == [1, 1, 1]
    # R3 Max 5, MAD 900 / 50 / 30 / 20 -> 2 / 1 / 1 / 1
    assert [r['case_day'] for r in allocate({'a': Decimal(900), 'b': Decimal(50), 'c': Decimal(30), 'd': Decimal(20)}, 5)] == [2, 1, 1, 1]
    print('XD05 logic matches the UISS sample (process 1 A/B, process 2 A, R1-R3)')


if __name__ == '__main__':
    _selftest()
