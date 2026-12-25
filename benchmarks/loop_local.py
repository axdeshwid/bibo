def sum_to(limit):
    total = 0
    i = 1
    while i <= limit:
        total = total + i
        i = i + 1
    return total


print(sum_to(200000))
