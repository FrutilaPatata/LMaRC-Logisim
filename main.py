from assembler import assemble
from logisim_converter import logisim

def main():
    program = 'test'
    structure = 'structures/Inst_memory.structure'
    output = 'Inst_memory'
    
    as_filename = f'programs/{program}.as'
    bin_filename = f'programs/{program}.bin'

    assemble(as_filename, bin_filename)
    logisim(bin_filename, structure, output)

if __name__ == '__main__':
    main()