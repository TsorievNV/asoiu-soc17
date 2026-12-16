"""Two-pass assembler for the 32-bit SoC-17 ISA."""
import argparse
from pathlib import Path
import re

ISA = {
    'NOP': (0x00, ''), 'LI': (0x01, 'ai'),
    'ADD': (0x02, 'abc'), 'SUB': (0x03, 'abc'),
    'AND': (0x04, 'abc'), 'OR': (0x05, 'abc'), 'XOR': (0x06, 'abc'),
    'ADDI': (0x07, 'abi'), 'LOAD': (0x08, 'abi'), 'STORE': (0x09, 'abi'),
    'BEQ': (0x0A, 'abj'), 'BLT': (0x0B, 'abj'), 'JMP': (0x0C, 'j'),
    'SHL': (0x0D, 'abs'), 'STAT_DECAY': (0x0E, 'abd'),
    'NOT': (0x0F, 'ab'), 'HALT': (0xFF, ''),
}

def assemble(source):
    labels, instructions = {}, []
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.split('#', 1)[0].strip()
        if ':' in line:
            label, line = (s.strip() for s in line.split(':', 1))
            if not re.fullmatch(r'[A-Za-z_]\w*', label) or label in labels:
                raise ValueError(f'line {line_no}: invalid or duplicate label {label}')
            labels[label] = len(instructions)
        if line:
            instructions.append((line_no, line.replace(',', ' ').split()))
    if len(instructions) > 256:
        raise ValueError('ROM holds at most 256 instructions')

    words = []
    for line_no, (mnemonic, *operands) in instructions:
        try:
            op, layout = ISA[mnemonic.upper()]
            if len(operands) != len(layout):
                raise ValueError('wrong operand count')
            word = op << 24
            for field, token in zip(layout, operands):
                if field in 'abc':
                    if not re.fullmatch(r'[rR](?:[0-9]|1[0-5])', token):
                        raise ValueError(f'invalid register {token}')
                    word |= int(token[1:]) << {'a':20,'b':16,'c':12}[field]
                else:
                    value = labels[token] if token in labels else int(token, 0)
                    low, high = {'i':(-32768,65535),'j':(0,255),'s':(0,31),'d':(0,255)}[field]
                    if not low <= value <= high:
                        raise ValueError(f'operand out of range {token}')
                    word |= value & 0xFFFF
            words.append(word)
        except (ValueError, KeyError) as error:
            raise ValueError(f'line {line_no}: {error}') from error
    return words

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    words = assemble(args.source.read_text(encoding='utf-8'))
    args.output.write_text(''.join(f'{word:08x}\n' for word in words + [0xFF000000]*(256-len(words))), encoding='ascii')

if __name__ == '__main__':
    main()
