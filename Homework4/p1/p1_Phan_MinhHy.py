#part A
class RndSeq:
    def __init__(self, x0, n):
        self.x = x0
        self.n = n
        self.count = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.n >= 0 and self.count >= self.n:
            raise StopIteration

        self.x = (22695477 * self.x + 1) % (2 ** 32)
        self.count += 1
        return self.x
#part B
def rnd_gen(x0, n):
    x = x0
    count = 0

    while n < 0 or count < n:
        x = (22695477 * x + 1) % (2 ** 32)
        count += 1
        yield x

def main():
    print("Part A test to see if it work for basic")
    print(list(RndSeq(2, 10)))

    print("Part B test to see if it work for basic")
    print(list(rnd_gen(2, 10)))

    print("\nTest 1: Trying the assignment example to see if it works")
    print(list(RndSeq(1, 3)))
    print(list(rnd_gen(1, 3)))

    print("\nTest 2: when n = 0")
    if list(RndSeq(1, 0)) == [] and list(rnd_gen(1, 0)) == []:
        print("Nothing was generated. And I want nothing more.")
    else:
        print("Test failed, dear manager. Please try again.")

    print("\nTest 3: in terms of infinite sequence")
    rnd = RndSeq(1, -1)
    gen = rnd_gen(1, -1)

    for i in range(5):
        print(next(rnd), next(gen))

    print("\nTest 4: StopIteration")
    rnd = RndSeq(1, 2)
    it = iter(rnd)

    print(next(it))
    print(next(it))

    try:
        print(next(it))
    except StopIteration:
        print("StopIteration works")

    print("\nTest 5: When it comes to For Loop")
    for i in RndSeq(1, 3):
        print(i)

    print("\nName: Minh Hy Phan")
    print("ZNumber: Z23766758")


if __name__ == "__main__":
    main()