"""Memory benchmark baseline: fill a list with 100,000 integers and sum them."""

items = []
for i in range(100000):
    items.append(i)
total = 0
for item in items:
    total += item
print(len(items), total, items[99999])
