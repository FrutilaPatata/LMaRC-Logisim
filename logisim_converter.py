import sys

def logisim(bin_filename, structure, output_filename):
    with open(structure, 'r') as f:
        template_lines = f.readlines()

    word_hex_digits = None
    for line in template_lines:
        if ':' in line:
            rest = line.split(':', 1)[1].strip()
            if rest:
                word_hex_digits = len(rest.split()[0])
                break

    if word_hex_digits is None:
        word_hex_digits = 4

    word_bytes = (word_hex_digits + 1) // 2

    with open(bin_filename, 'rb') as f:
        data = f.read()

    memory = []
    for i in range(0, len(data), word_bytes):
        chunk = data[i:i+word_bytes]
        if len(chunk) < word_bytes:
            chunk = chunk.ljust(word_bytes, b'\x00')
        memory.append(int.from_bytes(chunk, 'big'))
    max_addr = len(memory)

    with open(output_filename, 'w') as f:
        for i, line in enumerate(template_lines):
            if ':' in line:
                addr_part, _ = line.split(':', 1)
                addr = int(addr_part.strip(), 16)
                words = []
                for j in range(16):
                    idx = addr + j
                    if idx < max_addr:
                        words.append(f'{memory[idx]:0{word_hex_digits}x}')
                    else:
                        words.append('0' * word_hex_digits)
                line_out = f'{addr_part.strip()}: {" ".join(words)}'
                if i < len(template_lines) - 1:
                    line_out += '\n'
                f.write(line_out)
            else:
                sep = '\n' if i < len(template_lines) - 1 else ''
                f.write(line.rstrip('\n') + sep)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: python logisim_converter.py <input.bin> <structure> [output]')
        sys.exit(1)

    input_file = sys.argv[1]
    structure_file = sys.argv[2]
    output_file = sys.argv[3] if len(sys.argv) >= 4 else 'Inst_memory'
    logisim(input_file, structure_file, output_file)
