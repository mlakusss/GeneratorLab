# Лабораторная работа №4
Функции-генераторы и работа со встроенными функциями Python

Выполнил: Артём Миронов, Б.ПИН.ИИ.24.16. Вариант 6, Well-done. 2026 г.

## Цель и условия
Освоить генераторные выражения, yield, встроенные функции и параллельные вычисления. Задачи: вывести первые пять площадей кругов радиусов 10–100 с двумя знаками после запятой; семь адресов вида xxxxxxxx@mail.ru из бесконечного генератора; отобрать двузначные целые числа через filter. Дополнительно реализовать GUI, pytest, обработку исключений и параллельную генерацию. Верхняя граница радиуса трактуется как 100 из-за опечатки; отрицательные двузначные числа включены.

## Репозиторий
Добавить фактическую ссылку после публикации проекта на GitHub.

## Реализация
Площадь вычисляется по формуле S = πr². Генераторное выражение создаёт значения по мере запроса. Для адресов используется yield, Random.choice и восемь символов из латиницы, цифр и подчёркивания. Фильтрация реализована через map(int, ...) и filter по условию 10 ≤ abs(n) ≤ 99. InputError наследуется от ValueError. Параллельная реализация распределяет блоки адресов между процессами ProcessPoolExecutor, сохраняя порядок и одинаковые seed. QThread запускает сравнение вне главного потока интерфейса. Время измеряется perf_counter, итог — медиана трёх запусков; запуск пула исключён, передача блоков включена.

## UML (Mermaid)
```mermaid
classDiagram
QMainWindow <|-- MainWindow
QThread <|-- BenchmarkWorker
ValueError <|-- InputError
MainWindow --> BenchmarkWorker
BenchmarkWorker ..> Benchmark
Benchmark ..> Generators
class MainWindow {
  tabs: QTabWidget
  worker: BenchmarkWorker
  start_benchmark()
  show_result(out, operation)
  closeEvent(event)
}
class BenchmarkWorker {
  count: int
  workers: int
  result: Signal
  error: Signal
  run()
}
class Benchmark {
  <<module>>
  sequential_emails(count, workers)
  parallel_emails(count, workers, pool)
  measure(count, workers, repeats)
}
class Generators {
  <<module>>
  circle_areas(start, stop)
  emails(seed)
  two_digit_numbers(text)
}
```

## Тестирование
Автоматически проверены формула и диапазон площадей, недопустимые радиусы, формат и продолжение генерации email, границы двузначных чисел, повторяющиеся числа, пустой результат, ошибочный ввод, совпадение последовательной и параллельной версий и параметры блоков.
..............                                                           [100%]
14 passed in 0.98s
Адресов: 300,000; процессов: 2; повторов: 3
Последовательно: 0.4977 с
Параллельно: 0.3557 с
Ускорение: 1.40x
Ускорение достигнуто.

Ручная проверка GUI на Windows необходима: открыть четыре вкладки, проверить результаты, ошибку ввода, отзывчивость во время сравнения. Добавить подписанные скриншоты. PySide6 в среде выполнения отсутствует, поэтому запуск GUI не подтверждён.

## Вывод
Реализованы генераторы, фильтрация, обработка ошибок, интерфейс и многопроцессная обработка. Эффект параллелизма зависит от среды и размера выборки.

## Источники
- Методические указания к лабораторной работе №4.
- https://docs.python.org/3/howto/functional.html
- https://docs.python.org/3/library/concurrent.futures.html
- https://doc.qt.io/qtforpython-6/
- https://docs.pytest.org/

## Листинг

### generators.py
```python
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

```

### benchmark.py
```python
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

```

### main.py
```python
import sys
from itertools import islice
from multiprocessing import freeze_support
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QTabWidget,
    QVBoxLayout, QLabel, QPushButton, QLineEdit, QPlainTextEdit, QSpinBox, QMessageBox)
from generators import circle_areas, emails, two_digit_numbers
from benchmark import measure

class BenchmarkWorker(QThread):
    result = Signal(str)
    error = Signal(str)
    def __init__(self, count, workers):
        super().__init__()
        self.count, self.workers = count, workers
    def run(self):
        try:
            self.result.emit(measure(self.count, self.workers))
        except Exception as exc:
            self.error.emit(str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Генераторы Python — вариант 6')
        self.resize(720, 440)
        self.worker = None
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.menuBar().addMenu('Файл').addAction('Выход', self.close)
        layout, out = self.tab('Площади кругов', 'Радиусы 10–100. Первые пять площадей:')
        self.button(layout, 'Рассчитать', lambda: self.show_result(out, lambda: '\n'.join(f'{v:.2f}' for v in islice(circle_areas(), 5))))
        layout, out2 = self.tab('Email', 'Семь случайных адресов формата xxxxxxxx@mail.ru')
        self.button(layout, 'Сгенерировать', lambda: self.show_result(out2, lambda: '\n'.join(islice(emails(), 7))))
        layout, out3 = self.tab('Фильтр', 'Введите целые числа через пробел:')
        self.numbers = QLineEdit('1 10 -99 100 25 0 -9')
        layout.insertWidget(1, self.numbers)
        self.button(layout, 'Отфильтровать', lambda: self.show_result(out3, lambda: ' '.join(map(str, two_digit_numbers(self.numbers.text()))) or 'Двузначных чисел нет.'))
        layout, self.bench_out = self.tab('Производительность', 'Сравнение последовательного и параллельного генераторов (медиана 3 замеров)')
        self.count = QSpinBox(); self.count.setRange(10000, 2000000); self.count.setValue(300000)
        self.workers = QSpinBox(); self.workers.setRange(1, 16); self.workers.setValue(2)
        layout.insertWidget(1, QLabel('Количество адресов')); layout.insertWidget(2, self.count)
        layout.insertWidget(3, QLabel('Количество процессов')); layout.insertWidget(4, self.workers)
        self.run_button = self.button(layout, 'Запустить сравнение', self.start_benchmark)
    def tab(self, name, description):
        widget = QWidget(); layout = QVBoxLayout(widget)
        layout.addWidget(QLabel(description))
        out = QPlainTextEdit(); out.setReadOnly(True); layout.addWidget(out)
        self.tabs.addTab(widget, name)
        return layout, out
    def button(self, layout, title, action):
        btn = QPushButton(title); btn.clicked.connect(action); layout.addWidget(btn); return btn
    def show_result(self, out, operation):
        try: out.setPlainText(operation())
        except Exception as exc: QMessageBox.warning(self, 'Ошибка', str(exc))
    def start_benchmark(self):
        self.run_button.setEnabled(False); self.bench_out.setPlainText('Выполняется сравнение…')
        self.worker = BenchmarkWorker(self.count.value(), self.workers.value())
        self.worker.result.connect(self.bench_out.setPlainText)
        self.worker.error.connect(self.bench_out.setPlainText)
        self.worker.finished.connect(lambda: self.run_button.setEnabled(True))
        self.worker.start()
    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, 'Выполняется тест', 'Дождитесь завершения сравнения.'); event.ignore()
        else: event.accept()

if __name__ == '__main__':
    freeze_support()
    app = QApplication(sys.argv)
    window = MainWindow(); window.show()
    sys.exit(app.exec())

```

### tests/test_generators.py
```python
import re
import pytest
from itertools import islice
from math import pi
from generators import circle_areas, emails, two_digit_numbers, InputError
from benchmark import sequential_emails, parallel_emails, jobs

def test_areas():
    assert list(islice(circle_areas(), 5)) == [pi*r**2 for r in range(10,15)]
    assert len(list(circle_areas())) == 91

@pytest.mark.parametrize('a,b', [(-1,5),(100,10),(1.2,5)])
def test_invalid_radius(a,b):
    with pytest.raises(InputError): circle_areas(a,b)

def test_emails():
    g = emails(42)
    assert all(re.fullmatch(r'[a-zA-Z0-9_]{8}@mail\.ru', next(g)) for _ in range(1000))

@pytest.mark.parametrize('text,result', [('1 -99 99 100 -100 10 -10 9 -9 0',[-99,99,10,-10]),('1 2 3',[]),('25 25',[25,25])])
def test_filter(text,result):
    assert two_digit_numbers(text)==result

@pytest.mark.parametrize('text',['','  ','1 a','2.5'])
def test_invalid_input(text):
    with pytest.raises(InputError): two_digit_numbers(text)

def test_parallel():
    assert list(sequential_emails(20001)) == list(parallel_emails(20001))

def test_invalid_jobs():
    with pytest.raises(InputError): jobs(0,2)

```
