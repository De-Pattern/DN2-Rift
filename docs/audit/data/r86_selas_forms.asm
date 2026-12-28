.SECTION/PM seg_pmco;
.GLOBAL f.;
f.:
      DM(0x200b73f0) = ASTAT;
      ASTAT = DM(0x200b73f0);
      DM(0x200b73f0) = MODE1;
      DM(0x200b73f0) = MMASK;
      DM(2, I1) = ASTAT;
      R0 = ASTAT;
      ASTAT = R0;
      R0 = MODE1;
      MODE1 = 0x1000;
      ASTAT = 0;
      R9 = LSHIFT R8 BY -8, DM(I1, M6) = R3;
      R9 = ASHIFT R8 BY -8;
      IF EQ R9 = LSHIFT R8 BY -8;
      R9 = R9 OR LSHIFT R8 BY -8;
      NOP;
