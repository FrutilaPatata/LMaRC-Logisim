        ldi r15 7
.outer  ldi r14 6
.inner  lod r14 r1 0
        lod r14 r2 1
        cmp r1 r2
        brh notcarry .skip
        add r1 r0 r3
        add r2 r0 r1
        add r3 r0 r2
.skip   str r14 r1 0
        str r14 r2 1
        dec r14
        brh carry .inner
        dec r15 
        brh carry .outer
        hlt