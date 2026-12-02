from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from statistics import median
from time import perf_counter
from os import cpu_count
from multiprocessing import freeze_support, get_context
from generators import email_batch, InputError

def jobs(count, workers, chunk=10000):
    if count < 1 or workers < 1 or chunk < 1:
        raise InputError('Количество и размер блока должны быть положительными.')
    return [(min(chunk, count-i), 42+j) for j, i in enumerate(range(0, count, chunk))]

def sequential_emails(count, workers=2):
    for job in jobs(count, workers):
        yield from email_batch(job)

def parallel_emails(count, workers=2, pool=None):
    tasks = jobs(count, workers)
    if pool is None:
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as executor:
            yield from parallel_emails(count, workers, executor)
        return
    # Ограничиваем число одновременно отправленных блоков.
    for i in range(0, len(tasks), workers * 2):
        for batch in pool.map(email_batch, tasks[i:i+workers*2]):
            yield from batch

def measure(count=300000, workers=2, repeats=3):
    if not 1 <= workers <= 16 or count < 1 or repeats < 1:
        raise InputError('Некорректные параметры эксперимента.')
    def consume(generator):
        # Одинаковая обработка результатов и проверка количества.
        return sum(1 for _ in generator)
    seq, par = [], []
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as pool:
        list(parallel_emails(10000 * workers, workers, pool))  # прогрев пула
        for _ in range(repeats):
            t = perf_counter(); a = consume(sequential_emails(count, workers)); seq.append(perf_counter()-t)
            t = perf_counter(); b = consume(parallel_emails(count, workers, pool)); par.append(perf_counter()-t)
            if a != count or b != count:
                raise RuntimeError('Неверное количество результатов.')
    s, p = median(seq), median(par)
    return f'Адресов: {count:,}; процессов: {workers}; повторов: {repeats}\nПоследовательно: {s:.4f} с\nПараллельно: {p:.4f} с\nУскорение: {s/p:.2f}x\n' + ('Ускорение достигнуто.' if s > p else 'Ускорение не достигнуто на данной системе.')

if __name__ == '__main__':
    freeze_support()
    print(measure())
