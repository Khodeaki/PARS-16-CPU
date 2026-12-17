"""Replay the supplied Digital vectors against a software ISA model, not the circuit."""
import re
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def signed(x, width):
    sign = 1 << (width - 1)
    return (x & (sign - 1)) - (x & sign)


class CPU:
    def __init__(self, program, memory):
        self.code = program + [0] * (256 - len(program))
        self.mem = memory
        self.reset()

    def reset(self):
        self.r = [0] * 8
        self.pc = self.flags = 0

    def step(self):
        w = self.code[self.pc]
        self.pc = (self.pc + 1) & 255
        if not (True, self.flags & 1, self.flags & 2, self.flags & 8)[w >> 14]:
            return
        op, d = (w >> 10) & 15, (w >> 7) & 7
        a, b = self.r[(w >> 4) & 7], self.r[(w >> 1) & 7]
        if op < 7:
            v = (a+b, a-b, a&b, a|b, a^b, a << (b&15), a >> (b&15))[op]
            if w & 1:
                z, n = (v & 65535) == 0, (v >> 15) & 1
                carry = op < 2 and not 0 <= v <= 65535
                s = signed(a, 16) + (-1 if op else 1) * signed(b, 16)
                overflow = op < 2 and not -32768 <= s <= 32767
                self.flags = z | n << 1 | carry << 2 | overflow << 3
        elif op <= 9:
            v = (a + signed(w, 4)) & 65535
            if op == 8:
                v = self.mem.get(v, 0)
            elif op == 9:
                self.mem[v] = self.r[d]
                return
        elif op == 10:
            v = signed(w, 7)
        elif op == 11:
            v = (w & 127) << 9
        elif op in (12, 13):
            if op == 13:
                self.r[7] = self.pc
            self.pc = (self.pc + signed(w, 10)) & 255
            return
        else:
            if op == 14:
                self.pc = self.r[d] & 255
            return
        if d:
            self.r[d] = v & 65535


def cases(path):
    return [t.text.strip() for t in ET.parse(path).findall('.//testData/dataString')]


def replay(data):
    code = [int(x, 0) for x in re.search(r'program\((.*?)\)', data).group(1).split(',')]
    mem = {int(i): int(x, 0) for i, x in re.findall(r'memory DMEM\((\d+)\) = (\w+);', data)}
    cpu = CPU(code, mem)
    count = 0
    data = re.sub(r'loop\(i,(\d+)\)\s*\n([^\n]+)\n\s*end loop',
                  lambda m: (m[2]+'\n') * int(m[1]), data)
    for line in data.splitlines()[1:]:
        line = line.partition('#')[0].strip()
        if not line or line.startswith(('memory ', 'program(')):
            continue
        clk, rst, dbg, reg, addr, *expected = line.split()
        if clk == 'C':
            cpu.reset() if int(rst, 0) else cpu.step()
        elif clk != '0':
            raise ValueError(line)
        actual = [cpu.pc, cpu.code[cpu.pc], cpu.flags, cpu.r[int(reg, 0)], cpu.mem.get(int(addr, 0), 0)]
        if len(expected) != 5:
            raise ValueError(line)
        for x, y in zip(expected, actual):
            if x != 'X':
                count += 1
                if int(x, 0) != y:
                    raise ValueError(f'{line} expected {x}, got {hex(y)}')
    return count


if __name__ == '__main__':
    embedded = cases(ROOT/"circuit/PARS16.dig")
    def normalize(data):
        return "".join(re.sub("#.*", "", data).split())
    external = [t for p in (ROOT/"tests").glob("*.dig") for t in cases(p)]
    if sorted(map(normalize, embedded)) != sorted(map(normalize, external)):
        raise ValueError("Embedded tests differ from external tests")
    total = checks = 0
    for path in sorted((ROOT/'tests').glob('*.dig')):
        vectors = cases(path)
        n = sum(map(replay, vectors))
        print(path.stem, len(vectors), 'cases,', n, 'checks')
        total += len(vectors)
        checks += n
    if total != 32:
        raise ValueError('Expected 32 cases')
    print(f'ISA reference only: {total} cases, {checks} checks passed')
