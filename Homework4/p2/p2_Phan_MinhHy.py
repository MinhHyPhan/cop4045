from itertools import islice, filterfalse
from functools import reduce

M = 2 ** 32
A = 22695477
C = 1

def rnd_gen(x0, n):
    x = x0
    count = 0

    while n < 0 or count < n:
        x = (A * x + C) % M
        count += 1
        yield x

def gen_rndtup(m):
    gen = rnd_gen(1, -1)

    while True:
        a = next(gen) % m
        b = next(gen) % m
        yield (min(a, b), max(a, b))

def main():
    print("Part A:")
    print(list(islice(gen_rndtup(10), 8)))

    print("\nPart B:")
    result = filterfalse(lambda t: t[0] + t[1] < 6,gen_rndtup(10))
    print(list(islice(result, 8)))

    print("\nPart C:")
    a = (x % 101 for x in rnd_gen(1, -1))
    b = (x % 101 for x in rnd_gen(2, -1))
    pairs = ((x, y) for x, y in zip(a, b) if x <= y)
    for pair in islice(pairs, 8):
        print(pair)

    print("\nPart D:")
    numbers = map(lambda x: x % 101, rnd_gen(1, -1))
    result = filter(lambda x: x % 13 == 0, numbers)
    print(list(islice(result, 10)))

    print("\nPart E:")
    pairs = filter(lambda t: t[0] + t[1] >= 5, gen_rndtup(10))
    pairs = list(islice(pairs, 10))
    a = map(lambda t: t[0], pairs)
    b = map(lambda t: t[1], pairs)
    sum_a = reduce(lambda x, y: x + y, a)
    sum_b = reduce(lambda x, y: x + y, b)
    print((sum_a, sum_b))

    print("\nName: Minh Hy Phan")
    print("Znumber: Z23766758")
if __name__ == "__main__":
    main()