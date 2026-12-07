"""Accelerated same queue logic for Monte Carlo (validated against DES)."""
import numpy as np
from numba import njit

@njit(cache=True)
def schedule(a, s, tie, c, shared):
    n = len(a)
    avail = np.zeros(c)
    ends = np.empty((c, n))
    head = np.zeros(c, np.int64)
    tail = np.zeros(c, np.int64)
    starts = np.empty(n)
    done = np.empty(n)
    chosen = np.empty(n, np.int64)
    for i in range(n):
        for j in range(c):
            while head[j] < tail[j] and ends[j, head[j]] <= a[i]:
                head[j] += 1
        if shared:  # Antrean tunggal
            j = np.argmin(avail)
        else:
            lengths = tail - head  # Okupansi jalur
            smallest = np.min(lengths)
            count = 0
            for k in range(c):
                if lengths[k] == smallest:
                    count += 1
            pick = int(tie[i] * count)
            j = 0
            for k in range(c):
                if lengths[k] == smallest:
                    if pick == 0:
                        j = k
                        break
                    pick -= 1
        starts[i] = max(a[i], avail[j])
        done[i] = starts[i] + s[i]
        avail[j] = done[i]
        ends[j, tail[j]] = done[i]
        tail[j] += 1
        chosen[i] = j + 1
    return (starts, done, chosen)
