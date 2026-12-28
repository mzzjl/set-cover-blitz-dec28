"""Exact minimum set cover, least CPU.

Each instance is a universe of U <= 40 elements and M <= 64 subsets, held
as Python int bitmasks.  Empty, duplicate and dominated subsets are
dropped first (a subset contained in another is never needed), a greedy
cover gives an upper bound, and a packing bound (elements no two of
which share a subset each need their own subset) plus the size bound
give a lower bound.  Between them, a decision search asks whether a
cover of k subsets exists for k from the lower bound up: it branches on
the uncovered element contained in the fewest subsets, tries that
element's subsets largest first, prunes with both lower bounds, and
memoises remainders already shown uncoverable within a budget.

Benchmarks on the public practice batches drove two optimisation
rounds: replacing branch-and-bound with this decision search and
dropping the per-node scan of every subset for a max-gain bound, then
pre-sorting elements by degree so the branching element is the first
uncovered one in that order instead of a scan of the remainder.

Input is the one file in /input, output the matching file in /output,
one answer per line: the fewest subsets, or -1 when some element is in
no subset.  With no /input file it falls back to stdin/stdout so the
sample from the brief can be checked locally.
"""

import os
import sys


def solve_one(universe, subsets):
    full = (1 << universe) - 1
    union = 0
    for mask in subsets:
        union |= mask
    if union != full:
        return -1

    # Drop empty and duplicate subsets, then dominated ones: sorted by
    # size descending, a subset contained in an already-kept subset can
    # never be part of a strictly better cover.  The size-descending
    # order also leaves each element's subset list largest-first, which
    # is the order the search tries them in.
    masks = sorted({m for m in subsets if m}, key=int.bit_count, reverse=True)
    kept = []
    for mask in masks:
        for other in kept:
            if mask & ~other == 0:
                break
        else:
            kept.append(mask)
    masks = kept
    if masks[0] == full:
        return 1

    # Which subsets contain each element, and the neighbourhood of each
    # element (every element sharing a subset with it) for packing.
    elem_sets = [[] for _ in range(universe)]
    neighbours = [0] * universe
    for mask in masks:
        rest = mask
        while rest:
            bit = rest & -rest
            elem = bit.bit_length() - 1
            elem_sets[elem].append(mask)
            neighbours[elem] |= mask
            rest ^= bit
    max_size = masks[0].bit_count()
    # Elements fewest-subsets first: the first uncovered element in this
    # order is the branching element, no remainder scan needed.
    mrv_order = sorted(range(universe), key=lambda e: len(elem_sets[e]))

    # Greedy upper bound: repeatedly take the subset covering the most
    # still-uncovered elements.
    rem = full
    upper = 0
    while rem:
        best = 0
        best_gain = -1
        for mask in masks:
            gain = (mask & rem).bit_count()
            if gain > best_gain:
                best_gain = gain
                best = mask
        rem &= ~best
        upper += 1

    def packing_bound(rem, budget):
        """A set of remaining elements no two sharing a subset; each
        needs its own subset, so its size bounds any cover below.
        Stops early once it exceeds the budget."""
        pack = 0
        while rem:
            elem = (rem & -rem).bit_length() - 1
            pack += 1
            if pack > budget:
                return pack
            rem &= ~neighbours[elem]
        return pack

    lower = max(packing_bound(full, upper), -(-universe // max_size))
    if lower >= upper:
        return upper

    fail = {}
    sys.setrecursionlimit(10000)

    def search(rem, budget):
        if not rem:
            return True
        if budget <= 0:
            return False
        seen = fail.get(rem)
        if seen is not None and seen >= budget:
            return False
        if -(-rem.bit_count() // max_size) > budget:
            fail[rem] = budget
            return False
        if packing_bound(rem, budget) > budget:
            fail[rem] = budget
            return False
        branch = -1
        for elem in mrv_order:
            if (rem >> elem) & 1:
                branch = elem
                break
        for mask in elem_sets[branch]:
            if search(rem & ~mask, budget - 1):
                return True
        if fail.get(rem, -1) < budget:
            fail[rem] = budget
        return False

    for size in range(lower, upper):
        if search(full, size):
            return size
    return upper


def solve_text(data):
    numbers = list(map(int, data.split()))
    if not numbers:
        return ""
    pos = 0
    total = numbers[pos]
    pos += 1
    answers = []
    for _ in range(total):
        universe = numbers[pos]
        count = numbers[pos + 1]
        pos += 2
        subsets = []
        for _ in range(count):
            size = numbers[pos]
            pos += 1
            mask = 0
            for _ in range(size):
                mask |= 1 << numbers[pos]
                pos += 1
            subsets.append(mask)
        answers.append(str(solve_one(universe, subsets)))
    return "\n".join(answers) + "\n"


def main():
    in_name = None
    try:
        for entry in os.scandir("/input"):
            if entry.name.endswith(".in"):
                in_name = entry.name
                break
    except OSError:
        in_name = None
    if in_name is None:
        sys.stdout.write(solve_text(sys.stdin.buffer.read()))
        return
    with open(os.path.join("/input", in_name), "rb") as handle:
        data = handle.read()
    os.makedirs("/output", exist_ok=True)
    out_name = in_name[:-3] + ".out"
    with open(os.path.join("/output", out_name), "w", encoding="utf-8") as handle:
        handle.write(solve_text(data))


if __name__ == "__main__":
    main()
