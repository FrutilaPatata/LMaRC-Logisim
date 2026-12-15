from logisim_converter import logisim
opcode = [0x0] * 0x10
# 0bWMTPCBSJREOpco]DH
# H = Halt
# D = Data_Mux
# ] = Dest_Mux
# Opco = Opcode 4 bits
# E = Enable The Registers
# R = Reg2/Immediate Data
# J = Jump
# S = Set Flags
# B = Branch
# C = Enable The Call Stack
# P = !Push/Pop From/To The Call Stack
# T = Jump to the Output address of The Call Stack
# M = Enable The Data Memory
# W = !Read/Write from/to The Data Memory
# V = Save Data To Register From The Data Memory
opcode[0b0000] = 0b00000000000000000 # NOP
opcode[0b0001] = 0b00000000000000001 # HLT
opcode[0b0010] = 0b00000000010000000 # ADD rX rY rZ
opcode[0b0011] = 0b00000010010001000 # SUB rX rY rZ
opcode[0b0100] = 0b00000010010110000 # NOR rX rY rZ
opcode[0b0101] = 0b00000010010010000 # AND rX rY rZ
opcode[0b0110] = 0b00000010010100000 # XOR rX rY rZ
opcode[0b0111] = 0b00000000011001000 # RSH rX 00 rZ
opcode[0b1000] = 0b00000000010000110 # LDI rX Immediate
opcode[0b1001] = 0b00000010110000010 # ADI rX Immediate
opcode[0b1010] = 0b00000001000000000 # JMP Address
opcode[0b1011] = 0b00000100000000000 # BRH Cond Address
opcode[0b1100] = 0b00001001000000000 # CAL Address
opcode[0b1101] = 0b00111001000000000 # RET
opcode[0b1110] = 0b01000000010000000 # LOD rX rY Offset
opcode[0b1111] = 0b11000000000000000 # STR rX rY Offset 

with open("opcode/OPCODE.bin", "wb") as file:
    for value in opcode:
        file.write(value.to_bytes(3, 'big'))

logisim('opcode/OPCODE.bin', 'structures/OPCODE.structure', 'OPCODE')