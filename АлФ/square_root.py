def square_root(target):
    x = 1.0

    while True:
        oldx = x
        x = (x + target / x) / 2

        if oldx == x:
            return x


target = 2021.0
result = square_root(target)

print("Квадратный корень:", result)
print("Проверка:", result * result)