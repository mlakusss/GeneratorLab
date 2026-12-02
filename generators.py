from math import pi
from random import Random
from string import ascii_lowercase, ascii_uppercase
from itertools import islice

TO_EMAILS = ascii_lowercase + ascii_uppercase + '0123456789_'

class InputError(ValueError):
    pass

def circle_areas(start=10, stop=100):
    if not isinstance(start, int) or not isinstance(stop, int) or not 0 <= start <= stop:
        raise InputError('Введите корректный диапазон целых радиусов.')
    return (pi * r ** 2 for r in range(start, stop + 1))

def emails(seed=None):
    rng = Random(seed)
    while True:
        yield ''.join(rng.choice(TO_EMAILS) for _ in range(8)) + '@mail.ru'

def two_digit_numbers(text):
    if not text.strip():
        raise InputError('Введите целые числа через пробел.')
    try:
        numbers = list(map(int, text.split()))
    except ValueError as exc:
        raise InputError('Допустимы только целые числа.') from exc
    return list(filter(lambda n: 10 <= abs(n) <= 99, numbers))

def email_batch(job):
    count, seed = job
    return list(islice(emails(seed), count))
