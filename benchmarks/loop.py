"""Benchmark: a simple counting loop (the CPython baseline for loop.bibo)."""

total = 0
i = 1
while i <= 200000:
    total = total + i
    i = i + 1

print(total)
