"""Memory benchmark baseline: fill a map with 30,000 keys and read every key again."""

m = {}
for i in range(30000):
    m["k" + str(i)] = i
total = 0
for i in range(30000):
    total += m["k" + str(i)]
print(len(m), total, m["k29999"])
