"""Compile a small, explicit Python text subset to LMaRC instruction ROM.

print() appends UTF-8 bytes to data RAM, starting at address zero. This is
an output buffer, not a display peripheral. No Python source is executed.
"""

import argparse
import ast
from pathlib import Path
import tempfile

from assembler import assemble
from logisim_converter import logisim


ROOT = Path(__file__).resolve().parent
RAM_LIMIT = 240  # Reserve addresses 240..255 for the assembler's I/O map.


class CompileError(ValueError):
    pass


class TextCompiler:
    def __init__(self):
        self.variables = {}
        self.output = ""

    def fail(self, node, message):
        raise CompileError(f"Línea {getattr(node, 'lineno', '?')}: {message}")

    def checked(self, node, value):
        # Bound intermediate strings too; never expand an unbounded repetition.
        if len(value) > RAM_LIMIT or len(value.encode('utf-8')) >= RAM_LIMIT:
            self.fail(node, 'el texto excede los 239 bytes disponibles (+ terminador cero)')
        return value

    def text(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return self.checked(node, node.value)
        if isinstance(node, ast.Name):
            if node.id not in self.variables:
                self.fail(node, f'variable sin definir: {node.id}')
            return self.variables[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return self.checked(node, self.text(node.left) + self.text(node.right))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            text_node, count_node = node.left, node.right
            if isinstance(text_node, ast.Constant) and type(text_node.value) is int:
                text_node, count_node = count_node, text_node
            if not isinstance(count_node, ast.Constant) or type(count_node.value) is not int:
                self.fail(node, 'la repetición requiere un entero literal no negativo')
            count = count_node.value
            if count < 0:
                self.fail(node, 'la repetición requiere un entero no negativo')
            value = self.text(text_node)
            if len(value.encode('utf-8')) * count >= RAM_LIMIT:
                self.fail(node, 'la repetición excede la memoria disponible')
            return self.checked(node, value * count)
        self.fail(node, 'se esperaba texto, una variable, concatenación (+) o repetición (*)')

    def statement(self, node):
        if isinstance(node, ast.Assign):
            value = self.text(node.value)
            for target in node.targets:
                if not isinstance(target, ast.Name) or target.id == 'print':
                    self.fail(target, 'asigna el texto a un nombre simple distinto de print')
                self.variables[target.id] = value
            return
        if isinstance(node, ast.Pass):
            return
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return  # Module docstrings have no output.
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if not isinstance(call.func, ast.Name) or call.func.id != 'print':
                self.fail(node, 'solo se admite la llamada print(...)')
            options = {'sep': ' ', 'end': '\n'}
            seen = set()
            for keyword in call.keywords:
                if keyword.arg not in options or keyword.arg in seen:
                    self.fail(node, 'print solo admite sep y end, sin duplicados')
                seen.add(keyword.arg)
                options[keyword.arg] = self.text(keyword.value)
            values = [self.text(arg) for arg in call.args]
            addition = options['sep'].join(values) + options['end']
            self.output = self.checked(node, self.output + addition)
            return
        self.fail(node, f'construcción todavía no soportada: {type(node).__name__}')

    def compile(self, source):
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            raise CompileError(f'Línea {error.lineno}: {error.msg}') from error
        for node in tree.body:
            self.statement(node)
        if '\0' in self.output:
            raise CompileError('El texto no puede contener NUL: se reserva como terminador.')
        data = self.output.encode('utf-8') + b'\0'
        lines = [
            '; Generado desde Python. Salida UTF-8 en RAM desde dirección 0.',
            '; r1 = dirección, r2 = byte. Incluye terminador cero.',
            'ldi r1 0',
        ]
        for index, byte in enumerate(data):
            lines.extend([f'ldi r2 {byte}', 'str r1 r2 0'])
            if index < len(data) - 1:
                lines.append('inc r1')
        lines.append('hlt')
        return '\n'.join(lines) + '\n', self.output


def compile_source(source):
    """Return (assembly, output_text), rejecting unsupported Python syntax."""
    return TextCompiler().compile(source)


def build(source_path, rom_path):
    source_path, rom_path = Path(source_path), Path(rom_path)
    assembly, output_text = compile_source(source_path.read_text(encoding='utf-8'))
    # Generate and validate before replacing any existing build output.
    with tempfile.TemporaryDirectory(prefix='lmarc-') as directory:
        directory = Path(directory)
        asm = directory / 'program.as'
        binary = directory / 'program.bin'
        rom = directory / 'Inst_memory'
        asm.write_text(assembly, encoding='utf-8')
        assemble(asm, binary)
        if binary.stat().st_size > 1024 * 2:
            raise CompileError('El programa excede las 1024 instrucciones de la ROM.')
        logisim(binary, ROOT / 'structures/Inst_memory.structure', rom)
        artifacts = {
            rom_path: rom.read_bytes(),
            rom_path.with_name(rom_path.name + '.as'): asm.read_bytes(),
            rom_path.with_name(rom_path.name + '.bin'): binary.read_bytes(),
            rom_path.with_name(rom_path.name + '.txt'): output_text.encode('utf-8'),
        }
        if source_path.resolve() in {path.resolve() for path in artifacts}:
            raise CompileError('La salida sobrescribiría el archivo fuente; elige otra ruta.')
        for path, content in artifacts.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    return output_text


def main():
    parser = argparse.ArgumentParser(description='Python de texto → ensamblador LMaRC → ROM de instrucciones')
    parser.add_argument('source', type=Path, help='archivo Python de entrada')
    parser.add_argument('-o', '--output', type=Path, help='ROM de salida (por defecto: build/<nombre>/Inst_memory)')
    args = parser.parse_args()
    output = args.output or ROOT / 'build' / args.source.stem / 'Inst_memory'
    try:
        text = build(args.source, output)
    except (CompileError, OSError, UnicodeError) as error:
        parser.exit(1, f'Error: {error}\n')
    print(f'ROM: {output.resolve()}')
    print('También se generaron .as, .bin y .txt.')
    print(f'Salida prevista en RAM (UTF-8): {text!r}')
    print('El circuito actual no tiene pantalla de texto; inspecciona la RAM desde la dirección 0.')


if __name__ == '__main__':
    main()
