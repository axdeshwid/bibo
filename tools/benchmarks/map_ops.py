m = {}
for i in range(50000):
    m["k" + str(i)] = i
total = 0
for i in range(50000):
    total = total + m["k" + str(i)]
print(total)
