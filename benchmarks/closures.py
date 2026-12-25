def make_counter():
    state = [0]

    def next_value():
        state[0] = state[0] + 1
        return state[0]

    return next_value


next_value = make_counter()
total = 0
for i in range(100000):
    total = total + next_value()
print(total)
