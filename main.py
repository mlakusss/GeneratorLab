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
