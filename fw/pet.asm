# r6 packs satiety, rest and joy, each from 0 to 8.
    LI r15, 0xff00
    LI r0, 0
    LI r1, 4
    LI r2, 5
    LI r3, 6
    LI r4, 2000
    LI r5, 8
    SHL r6, r5, 16
    SHL r7, r5, 8
    OR r6, r6, r7
    OR r6, r6, r5
    LOAD r8, r15, 1
    LI r9, 60
    STORE r9, r15, 16
    LI r9, 66
    STORE r9, r15, 17
    STORE r9, r15, 20
    LI r9, 90
    STORE r9, r15, 19
    LI r9, 60
    STORE r9, r15, 21
    LI r11, 0
    STORE r6, r15, 2
loop:
    LOAD r9, r15, 1
    SUB r10, r9, r8
    BLT r10, r4, input
    ADD r8, r8, r4
    STAT_DECAY r6, r6, 1
    BEQ r11, r0, blink
    LI r11, 0
    LI r10, 90
    JMP eyes
blink:
    LI r11, 1
    LI r10, 66
eyes:
    STORE r10, r15, 19
input:
    LOAD r9, r15, 0
    BEQ r9, r1, feed
    BEQ r9, r2, rest
    BEQ r9, r3, play
publish:
    STORE r6, r15, 2
    JMP loop
feed:
    LI r10, 0xff
    NOT r10, r10
    AND r6, r6, r10
    OR r6, r6, r5
    JMP publish
rest:
    LI r10, 0xff
    SHL r10, r10, 8
    NOT r10, r10
    AND r6, r6, r10
    SHL r10, r5, 8
    OR r6, r6, r10
    JMP publish
play:
    LI r10, 0xff
    SHL r10, r10, 16
    NOT r10, r10
    AND r6, r6, r10
    SHL r10, r5, 16
    OR r6, r6, r10
    JMP publish
