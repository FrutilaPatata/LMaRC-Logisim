"""Run with python3 -I test_python_to_rom.py (avoid local opcode.py shadowing)."""

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from python_to_rom import CompileError, build, compile_source


def execute(binary):
    """Independent model for the four actual instructions emitted here."""
    registers = [0] * 16
    ram = bytearray(256)
    writes = []
    for index in range(0, len(binary), 2):
        word = int.from_bytes(binary[index:index + 2], 'big')
        opcode = word >> 12
        a, b = (word >> 8) & 15, (word >> 4) & 15
        if opcode == 8:  # LDI
            registers[a] = word & 255
        elif opcode == 9:  # ADI
            registers[a] = (registers[a] + (word & 255)) & 255
        elif opcode == 15:  # STR, signed four-bit offset
            offset = word & 15
            offset = offset - 16 if offset >= 8 else offset
            address = (registers[a] + offset) & 255
            ram[address] = registers[b]
            writes.append(address)
        elif opcode == 1:
            return ram, writes
        else:
            raise AssertionError(f'Unexpected instruction {word:04x}')
        registers[0] = 0
    raise AssertionError('Program did not halt')


class CompilerTests(unittest.TestCase):
    def compile_and_execute(self, source, expected):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source_path = directory / 'input.py'
            source_path.write_text(source, encoding='utf-8')
            rom_path = directory / 'output' / 'Inst_memory'
            self.assertEqual(build(source_path, rom_path), expected)
            binary = rom_path.with_name('Inst_memory.bin').read_bytes()
            ram, writes = execute(binary)
            data = expected.encode('utf-8') + b'\0'
            self.assertEqual(ram[:len(data)], data)
            self.assertEqual(writes, list(range(len(data))))
            self.assertTrue(all(address < 240 for address in writes))
            self.assertEqual(rom_path.with_name('Inst_memory.txt').read_bytes(), expected.encode('utf-8'))
            lines = rom_path.read_text().splitlines()
            self.assertEqual(lines[0], 'v3.0 hex words addressed')
            words = []
            for row, line in enumerate(lines[1:]):
                address, values = line.split(':')
                self.assertEqual(int(address, 16), row * 16)
                words.extend(int(value, 16) for value in values.split())
            self.assertEqual(len(words), 1024)
            self.assertEqual(b''.join(word.to_bytes(2, 'big') for word in words[:len(binary)//2]), binary)
            self.assertTrue(all(word == 0 for word in words[len(binary)//2:]))

    def test_hello_binary_and_rom(self):
        self.compile_and_execute('print("Hello, world!")', 'Hello, world!\n')

    def test_variables_concat_repetition_and_print_options(self):
        self.compile_and_execute(
            'name = "world"\nsaludo = "Hello, " + name + "!"\n'
            'print(saludo, end="")\nprint("ha" * 3, 2 * "!", sep="/")',
            'Hello, world!hahaha/!!\n',
        )

    def test_utf8_and_multiple_prints(self):
        self.compile_and_execute('print("¡Hola!")\nprint()\nprint("🙂", end="")', '¡Hola!\n\n🙂')

    def test_empty_output(self):
        self.compile_and_execute('pass', '')

    def test_capacity_boundary(self):
        self.compile_and_execute('print("x" * 239, end="")', 'x' * 239)
        for source in ['print("x" * 240)', 'print("é" * 120)', 'print("x" * 239)']:
            with self.subTest(source=source), self.assertRaises(CompileError):
                compile_source(source)

    def test_rejects_unsupported_source_without_execution(self):
        for source in [
            'import os', 'open("should_not_exist", "w")', 'print(missing)',
            'while True: pass', 'print(42)', 'print("a", flush=True)',
            'print("a", **{})', 'print("a" * 1000000000000)',
            'print("\\0")', 'print = "oops"', 'x =', 'print("x", end="", end="")',
        ]:
            with self.subTest(source=source), self.assertRaises(CompileError):
                compile_source(source)

    def test_failure_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source = directory / 'bad.py'
            source.write_text('import os')
            output = directory / 'Inst_memory'
            output.write_text('keep me')
            with self.assertRaises(CompileError):
                build(source, output)
            self.assertEqual(output.read_text(), 'keep me')

    def test_source_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.py'
            source.write_text('print("hello")')
            with self.assertRaises(CompileError):
                build(source, source)
            self.assertEqual(source.read_text(), 'print("hello")')


if __name__ == '__main__':
    unittest.main()
