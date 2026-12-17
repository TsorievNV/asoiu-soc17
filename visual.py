"""Desktop demonstrations that display outputs from the Verilog simulator."""

from collections import deque
import subprocess
import time
import tkinter as tk


BG = '#101a2b'
PANEL = '#19263b'
INK = '#f2f7ff'
MUTED = '#a9bbd4'
MINT = '#78e4c4'
GOLD = '#ffd58e'
FONT = 'Segoe UI'
SAMPLES = (
    ('Знаковые числа и повторы', (7, -2, 0, 7, -2147483648, 3)),
    ('Пустой массив', ()),
    ('Один элемент', (-9,)),
    ('Зигзаг', (9, -9, 7, -7, 5, -5, 0)),
)


def sort_frames(root, simulator, values):
    """Load RAM, run the real sorting firmware and collect changed words."""
    data = '\n'.join(map(str, (len(values), *values))) + '\n'
    result = subprocess.run(['vvp', simulator], cwd=root, input=data, text=True,
                            capture_output=True, timeout=5, check=True)
    frames = []
    for line in result.stdout.splitlines():
        if line.startswith('SORT '):
            cycles, halted, fault, address, *array = map(int, line.split()[1:])
            if fault or len(array) != len(values):
                raise RuntimeError(f'Некорректный снимок RAM: {line}')
            frames.append((cycles, halted, address, array))
    if not frames or not frames[-1][1]:
        raise RuntimeError('Прошивка сортировки не завершилась.')
    return frames


class Demo:
    def __init__(self, window, root, interactive, sorting):
        self.window, self.root = window, root
        self.interactive, self.sorting = interactive, sorting
        self.job = self.process = None
        self.pending = deque()
        window.title('ВС АСОИУ · Вариант 17')
        window.geometry('980x700')
        window.minsize(910, 660)
        window.configure(bg=BG)
        window.protocol('WM_DELETE_WINDOW', self.close)
        window.bind('<Escape>', lambda _: self.close())
        self.label(window, 'ПРОЦЕССОРНАЯ СИСТЕМА НА VERILOG', 11, MINT).pack(
            anchor='w', padx=32, pady=(22, 6))
        nav = tk.Frame(window, bg=BG)
        nav.pack(fill='x', padx=32, pady=(2, 16))
        self.tabs = {
            mode: self.button(nav, name, lambda m=mode: self.open(m))
            for mode, name in (('sort', 'Сортировка выбором'),
                               ('stopwatch', 'Секундомер'), ('pet', 'Тамагочи'))
        }
        self.body = tk.Frame(window, bg=PANEL)
        self.body.pack(fill='both', expand=True, padx=32, pady=(0, 14))
        self.status = self.label(window, '', 11, MUTED)
        self.status.pack(anchor='w', padx=32, pady=(0, 14))
        for key in range(1, 4):
            window.bind(str(key), lambda _, n=key: self.send(n))
        self.open('sort')

    @staticmethod
    def label(parent, text, size, color=INK, bold=False):
        return tk.Label(parent, text=text, fg=color, bg=parent['bg'], anchor='w',
                        font=(FONT, size, 'bold' if bold else 'normal'))

    @staticmethod
    def button(parent, text, action):
        button = tk.Button(parent, text=text, command=action, bg='#263954',
                           fg=INK, activebackground=MINT, activeforeground=BG,
                           relief='flat', cursor='hand2', padx=15, pady=8,
                           font=(FONT, 11, 'bold'), borderwidth=0)
        button.pack(side='left', padx=(0, 10))
        return button

    def stop(self):
        if self.job is not None:
            self.window.after_cancel(self.job)
            self.job = None
        self.pending.clear()
        if self.process is not None:
            process, self.process = self.process, None
            if process.poll() is None:
                process.terminate()
            process.wait()
            process.stdin.close()
            process.stdout.close()

    def close(self):
        self.stop()
        self.window.destroy()

    def open(self, mode):
        self.stop()
        self.mode = mode
        for name, tab in self.tabs.items():
            tab.configure(bg=MINT if name == mode else '#263954',
                          fg=BG if name == mode else INK)
        for child in self.body.winfo_children():
            child.destroy()
        try:
            if mode == 'sort':
                self.open_sort()
            else:
                self.open_live(mode)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.status.configure(text=f'Ошибка симуляции: {error}', fg=GOLD)

    def heading(self, title, caption):
        self.label(self.body, title, 26, bold=True).pack(anchor='w', padx=26, pady=(20, 2))
        self.label(self.body, caption, 11, MUTED).pack(anchor='w', padx=27, pady=(0, 13))

    def open_sort(self):
        self.heading('Сортировка выбором', 'Подсветка показывает ячейку, которую записала прошивка')
        controls = tk.Frame(self.body, bg=PANEL)
        controls.pack(anchor='w', padx=26)
        for index, (name, _) in enumerate(SAMPLES):
            self.button(controls, name, lambda i=index: self.start_sort(i))
        self.sort_panel = tk.Frame(self.body, bg=PANEL)
        self.sort_panel.pack(fill='x', padx=26, pady=24)
        self.start_sort(0, autoplay=False)

    def start_sort(self, index, autoplay=True):
        self.stop()
        _, self.original = SAMPLES[index]
        try:
            self.frames = sort_frames(self.root, self.sorting, self.original)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.status.configure(text=f'Ошибка симуляции: {error}', fg=GOLD)
            return
        self.draw_sort(0, autoplay)

    def draw_sort(self, index, autoplay):
        self.job = None
        cycles, halted, address, array = self.frames[index]
        for child in self.sort_panel.winfo_children():
            child.destroy()
        for title, values, active in (
            ('ИСХОДНЫЙ МАССИВ', self.original, 0), ('ТЕКУЩИЕ ДАННЫЕ В RAM', array, address)
        ):
            self.label(self.sort_panel, title, 10, MUTED, True).pack(anchor='w')
            row = tk.Frame(self.sort_panel, bg=PANEL)
            row.pack(fill='x', pady=(8, 18))
            if not values:
                self.label(row, 'Пустой массив', 16).pack(anchor='w', pady=8)
            for cell, value in enumerate(values, 1):
                label = tk.Label(row, text=str(value), fg=BG if cell == active else INK,
                                 bg=MINT if cell == active else '#263954', padx=12, pady=12,
                                 font=(FONT, 15, 'bold'))
                label.pack(side='left', padx=(0, 8))
        stage = 'Сортировка завершена' if halted else 'Выполнение прошивки' if autoplay else 'Выбери массив для запуска'
        self.status.configure(text=f'{stage}   ·   Такты ядра: {cycles}', fg=MINT)
        if autoplay and index+1 < len(self.frames):
            self.job = self.window.after(650, self.draw_sort, index+1, True)

    def open_live(self, mode):
        pet = mode == 'pet'
        self.heading('Тамагочи' if pet else 'Секундомер',
                     'Пиксели из матрицы SoC и состояние питомца' if pet
                     else 'Время рассчитывается по показанию аппаратного счётчика')
        self.clock = None
        if pet:
            row = tk.Frame(self.body, bg=PANEL)
            row.pack(anchor='w', padx=26, pady=(1, 16))
            self.canvas = tk.Canvas(row, width=254, height=254, bg=BG, highlightthickness=0)
            self.canvas.pack(side='left')
            self.pixels = [
                self.canvas.create_rectangle(x*29+12, y*29+12, x*29+36, y*29+36,
                                             fill='#243651', outline='')
                for y in range(8) for x in range(8)
            ]
            stats = tk.Frame(row, bg=PANEL)
            stats.pack(side='left', padx=40)
            self.meters = []
            for name in ('Сытость', 'Сон', 'Радость'):
                label = self.label(stats, name, 13, bold=True)
                label.pack(anchor='w')
                bar = tk.Canvas(stats, width=300, height=18, bg=PANEL, highlightthickness=0)
                bar.pack(pady=(5, 15))
                pieces = [bar.create_rectangle(i*38, 0, i*38+32, 18, fill='#263954',
                                               outline='') for i in range(8)]
                self.meters.append((label, name, bar, pieces))
        else:
            self.clock = self.label(self.body, '00:00.00', 66, MINT, True)
            self.clock.pack(anchor='w', padx=26, pady=(15, 25))
        buttons = tk.Frame(self.body, bg=PANEL)
        buttons.pack(anchor='w', padx=26)
        labels = ('Кормить', 'Уложить спать', 'Играть') if pet else ('Старт', 'Стоп', 'Сброс')
        for key, name in enumerate(labels, 1):
            self.button(buttons, f'{key}  {name}', lambda n=key: self.send(n))
        self.process = subprocess.Popen(
            ['vvp', self.interactive, f'+fw=fw/{mode}.hex'], cwd=self.root,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        self.advance()

    def send(self, key):
        if self.process is not None:
            self.pending.append(key)

    def advance(self):
        self.job = None
        started = time.monotonic()
        try:
            command = self.pending.popleft() if self.pending else 0
            self.process.stdin.write(f'{command}\n')
            self.process.stdin.flush()
            frame = self.process.stdout.readline().split()
            if len(frame) != 3 or frame[0] != 'FRAME':
                raise RuntimeError(f'Не получен кадр Verilog: {frame}')
            pixels, value = (int(item, 16) for item in frame[1:])
        except (OSError, RuntimeError, ValueError) as error:
            self.stop()
            self.status.configure(text=str(error), fg=GOLD)
            return
        if self.clock is not None:
            minutes, seconds = divmod(value//1000, 60)
            self.clock.configure(text=f'{minutes:02}:{seconds:02}.{value%1000//10:02}')
            self.status.configure(text=f'Отсчёт: {value} тактов   ·   1000 тактов = 1 с', fg=MUTED)
        else:
            for i, pixel in enumerate(self.pixels):
                bit = (i//8)*8+7-i%8
                self.canvas.itemconfigure(pixel, fill=MINT if pixels >> bit & 1 else '#243651')
            for i, (label, name, bar, pieces) in enumerate(self.meters):
                stat = value >> (8*i) & 255
                label.configure(text=f'{name}   {stat}/8')
                for j, piece in enumerate(pieces):
                    bar.itemconfigure(piece, fill=(MINT, '#9cbaff', GOLD)[i] if j < stat else '#263954')
            self.status.configure(text='Кадр 8×8 передаётся из симуляции Icarus Verilog', fg=MUTED)
        delay = max(1, round(50 - (time.monotonic()-started)*1000))
        self.job = self.window.after(delay, self.advance)


def launch(root, interactive, sorting):
    try:
        window = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f'Не удалось открыть Tk. Проверьте установку Tcl/Tk.\n{error}') from error
    Demo(window, root, interactive, sorting)
    window.mainloop()
