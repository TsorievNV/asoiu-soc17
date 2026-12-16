# MMIO base = ff00. Keys 0 start, 1 stop, 2 reset.
    LI r15, 0xff00
    LI r0, 0
    LI r1, 1
    LI r2, 4
    LI r3, 5
    LI r4, 6
    LI r5, 0       # running
    LI r6, 0       # accumulated ticks
    LOAD r7, r15, 1
loop:
    LOAD r8, r15, 1
    SUB r9, r8, r7
    ADDI r7, r8, 0
    BEQ r5, r0, event
    ADD r6, r6, r9
event:
    LOAD r10, r15, 0
    BEQ r10, r2, start
    BEQ r10, r3, stop
    BEQ r10, r4, clear
publish:
    STORE r6, r15, 2
    JMP loop
start:
    LI r5, 1
    JMP publish
stop:
    LI r5, 0
    JMP publish
clear:
    LI r6, 0
    JMP publish
