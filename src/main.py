from estructs import *
import sys
import pprint

Elf64_Addr = 8 
Elf64_Off = 8 
Elf64_Half = 2 
Elf64_Word = 4 
Elf64_Sword = 4 
Elf64_Xword = 8 
Elf64_Sxword = 8

class pynux:
    def __init__(self) -> None:
        with open(sys.argv[1], "rb") as File:
            self.FileBytes = File.read()

        self.pos: int = 0
        self.elfhdr = Elf64_Ehdr()
        self.section_headers: list[Elf64_Shr] = []
        self.program_headers: list[Elf64_Phdr] = []

        self.memory: bytearray = bytearray(0)
        self.pc: int = 0
        self.registers: list[bytearray] = [bytearray(8) for i in range(8)]

    def getbytes(self, count: int) -> bytes:
        global pos 
        bts = self.FileBytes[self.pos:self.pos+count]
        self.pos+=count
        return bts 

    def gbas(self, count: int) -> int: 
        return int.from_bytes(self.getbytes(count), byteorder='little')
    
    def parse_header(self):
        self.elfhdr.e_ident = bytearray(self.getbytes(16))
        self.elfhdr.e_type = self.gbas(Elf64_Half)
        self.elfhdr.e_machine = self.gbas(Elf64_Half) 
        self.elfhdr.e_version = self.gbas(Elf64_Word)
        self.elfhdr.e_entry = self.gbas(Elf64_Addr) 
        self.elfhdr.e_phoff = self.gbas(Elf64_Off) 
        self.elfhdr.e_shoff = self.gbas(Elf64_Off)
        self.elfhdr.e_flags = self.gbas(Elf64_Word)
        
        self.elfhdr.e_ehsize = self.gbas(Elf64_Half)
        self.elfhdr.e_phentsize = self.gbas(Elf64_Half)
        self.elfhdr.e_phnum = self.gbas(Elf64_Half)
        self.elfhdr.e_shentsize = self.gbas(Elf64_Half)
        self.elfhdr.e_shnum = self.gbas(Elf64_Half)
        self.elfhdr.e_shstrndx = self.gbas(Elf64_Half)


    def parse_section_header(self):
        oldpos = self.pos
        for indx in range(self.elfhdr.e_shnum):
            offset = self.elfhdr.e_shoff + indx * self.elfhdr.e_shentsize
            self.pos = offset
            header = Elf64_Shr()
            header.sh_name = self.gbas(Elf64_Word) 
            header.sh_type = self.gbas(Elf64_Word) 
            header.sh_flags = self.gbas(Elf64_Xword)
            header.sh_addr = self.gbas(Elf64_Addr)
            header.sh_offset = self.gbas(Elf64_Off)
            header.sh_size = self.gbas(Elf64_Xword)
            header.sh_link = self.gbas(Elf64_Word)
            header.sh_info = self.gbas(Elf64_Word)
            header.sh_addralign = self.gbas(Elf64_Xword)
            header.sh_entsize = self.gbas(Elf64_Xword)
            self.section_headers.append(header)

        self.pos = oldpos

    def parse_program_header(self):
        oldpos = self.pos
        for indx in range(self.elfhdr.e_phnum):
            offset = self.elfhdr.e_phoff + indx * self.elfhdr.e_phentsize
            self.pos = offset
            header = Elf64_Phdr()
        
            header.p_type = self.gbas(Elf64_Word)
            header.p_flags = self.gbas(Elf64_Word)
            header.p_offset = self.gbas(Elf64_Off)
            header.p_vaddr = self.gbas(Elf64_Addr)
            header.p_paddr = self.gbas(Elf64_Addr)
            header.p_filesz = self.gbas(Elf64_Xword)
            header.p_memsz = self.gbas(Elf64_Xword)
            header.p_align = self.gbas(Elf64_Xword)

            self.program_headers.append(header)

        self.pos = oldpos

    def emulate_setup(self):
        #get memory size
        base_vaddr = 0
        end_vaddr = 0
        for ph in self.program_headers:
            base_vaddr = min(base_vaddr, ph.p_vaddr)
            end_vaddr = max(ph.p_vaddr + ph.p_memsz, end_vaddr)
        self.memory = bytearray(end_vaddr - base_vaddr)

        for ph in self.program_headers:
            offset = ph.p_vaddr - base_vaddr
            self.memory[offset : offset + ph.p_filesz] = self.FileBytes[ph.p_offset : ph.p_offset + ph.p_filesz]
       
        self.pc = self.elfhdr.e_entry - base_vaddr

    def syscall(self):
        match int.from_bytes(self.registers[0], byteorder='little'):
            case 1:
                fd = int.from_bytes(self.registers[7], byteorder='little')
                buf = int.from_bytes(self.registers[6], byteorder='little')
                count = int.from_bytes(self.registers[2], byteorder='little')               
                Fds = {
                    1 : sys.stdout,
                    2 : sys.stderr
                }
                if Fds.get(fd) == None:
                    print("Unsopported fd", file=sys.stderr)
                    exit(1)
                print(self.memory[buf:buf+count].decode("utf-8"), file=Fds[fd], end="")
            case 60:
                exitcode = int.from_bytes(self.registers[7], byteorder='little')
                exit(exitcode)
            case _:
                print("Unsopported syscall", file=sys.stderr)
                exit(1)
    def emulate(self):
        while True:
            instr = self.memory[self.pc] 
            if instr >= 0xb8 and instr <= 0xbf:
                reg_indx = instr - 0xb8
                for indx in range(8):
                    self.registers[reg_indx][indx] = 0
                Num = self.memory[self.pc+1:self.pc+5]
                for indx in range(4):
                    self.registers[reg_indx][indx] = Num[indx]
                self.pc+=5
            elif instr == 0x48:
                self.pc+=1
                if self.memory[self.pc] == 0x8d:
                    self.pc+=1 
                    reg = (self.memory[self.pc] & 0b00111000) >> 3
                    disp = int.from_bytes(self.memory[self.pc+1:self.pc+5], byteorder="little")
                    self.pc+=5
                    self.registers[reg] = bytearray((self.pc + disp).to_bytes(8, byteorder='little'))
                else:
                    print(f"Illegal instruction: {hex(instr)}", file=sys.stderr)
                    exit(1)
            elif instr == 0x0f:
                self.pc+=1
                if self.memory[self.pc] == 0x05:
                    self.pc+=1
                    self.syscall()
                else:
                    print(f"Illegal instruction: {hex(instr)}", file=sys.stderr)
                    exit(1)
            else:
                print(f"Illegal instruction: {hex(instr)}", file=sys.stderr)
                exit(1)
    def run(self):
        self.parse_header()
        self.parse_section_header()
        self.parse_program_header()
        self.emulate_setup()
        self.emulate()
pynux().run()
