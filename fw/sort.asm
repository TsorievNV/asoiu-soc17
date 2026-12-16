# RAM[0] = N, RAM[1:N+1] = signed elements.
    LI r0, 0
    LOAD r1, r0, 0
    LI r2, 1
outer:
    BLT r1, r2, done
    LOAD r5, r2, 0
    ADDI r3, r2, 0
    ADDI r4, r2, 1
inner:
    BLT r1, r4, swap
    LOAD r6, r4, 0
    BLT r6, r5, minimum
scan:
    ADDI r4, r4, 1
    JMP inner
minimum:
    ADDI r3, r4, 0
    ADDI r5, r6, 0
    JMP scan
swap:
    LOAD r6, r2, 0
    STORE r6, r3, 0
    STORE r5, r2, 0
    ADDI r2, r2, 1
    JMP outer
done:
    HALT
