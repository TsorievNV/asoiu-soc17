"""Build, test and interact with the SoC using Icarus Verilog."""
import argparse
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent

def run(*args):
    subprocess.run(args,cwd=ROOT,check=True)

def compile_sim(top, source):
    path = f'build/{top}.vvp'
    run('iverilog','-g2012','-Wall','-s',top,'-o',path,'rtl/cpu.v','rtl/soc.v',source)
    return path

def game(mode):
    path = compile_sim('interactive','sim/interactive.v')
    if not sys.stdin.isatty():
        raise SystemExit('Запустите демонстрацию в интерактивном терминале.')
    if os.name == 'nt':
        import msvcrt
        def get_key():
            return msvcrt.getwch() if msvcrt.kbhit() else ''
        restore = lambda: None
    else:
        import select
        import termios
        import tty
        fd = sys.stdin.fileno()
        settings = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        def get_key():
            return os.read(fd,1).decode('ascii','ignore') if select.select([fd],[],[],0)[0] else ''
        def restore():
            termios.tcsetattr(fd,termios.TCSADRAIN,settings)
    previous = None
    try:
        with subprocess.Popen(['vvp',path,f'+fw=fw/{mode}.hex'],cwd=ROOT,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as sim:
            try:
                while True:
                    key = get_key().lower()
                    if key in ('q','\x1b'):
                        break
                    tick_start = time.monotonic()
                    sim.stdin.write(f'{int(key) if key in ("1","2","3") else 0}\n')
                    sim.stdin.flush()
                    frame = sim.stdout.readline().split()
                    if len(frame) != 3 or frame[0] != 'FRAME':
                        raise RuntimeError(f'Ответ симулятора: {frame}')
                    if frame != previous:
                        previous = frame
                        pixels, value = (int(x,16) for x in frame[1:])
                        if mode == 'pet':
                            rows = [''.join('##' if pixels >> (8*y+7-x) & 1 else '  '
                                            for x in range(8)) for y in range(8)]
                            stats = [value >> i & 255 for i in (0,8,16)]
                            body = '\n'.join('|' + row + '|' for row in rows)
                            body += '\nСытость {}   Сон {}   Радость {}'.format(*stats)
                            keys = '1 Кормить   2 Уложить спать   3 Играть'
                        else:
                            body = f'{value/1000:8.2f} с   ({value} тактов)'
                            keys = '1 Старт   2 Стоп   3 Сброс'
                        print(f'\x1b[2J\x1b[H{body}\n\n{keys}   Q Выход',flush=True)
                    time.sleep(max(0,0.05-(time.monotonic()-tick_start)))
            finally:
                sim.stdin.close()
                if sim.poll() is None:
                    sim.terminate()
    finally:
        restore()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('build','test','pet','stopwatch','visual'))
    args = parser.parse_args()
    (ROOT/'build').mkdir(exist_ok=True)
    for name in ('sort','stopwatch','pet'):
        run(sys.executable,'asm.py',f'fw/{name}.asm',f'fw/{name}.hex')
    if args.mode == 'test':
        run(sys.executable,'-m','unittest','discover','-s','tests')
        run('vvp',compile_sim('check','tests/check.v'),'+vcd')
        from tests.test_bridge import check
        check(compile_sim('interactive','sim/interactive.v'))
    elif args.mode == 'visual':
        try:
            from visual import launch
        except ModuleNotFoundError as error:
            if error.name not in ('tkinter', '_tkinter'):
                raise
            raise SystemExit('Для оконного режима нужен Tkinter (python3-tk в Debian/Ubuntu).') from error
        launch(ROOT, compile_sim('interactive','sim/interactive.v'),
               compile_sim('sort_view','sim/sort_view.v'))
    elif args.mode != 'build':
        game(args.mode)

if __name__ == '__main__':
    main()
