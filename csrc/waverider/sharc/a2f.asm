// a2f.asm -- ANALOG 2's filters as filter machines (dnfw.engines.analog2.filters). GENERATED from
// dnfw.engines.analog2.filters.program; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_a2f.;
wr_a2f.:
      R0 = 0x0;
      DM(0x2e4460) = R0;
      R0 = 0x14;
      DM(0x2e4470) = R0;
      R0 = 0x0;
      DM(0x2e4400) = R0;
      R0 = 0x10;
      DM(0x2e4404) = R0;
      R0 = 0x0;
      DM(0x2e4400) = R0;
      R0 = 0x10;
      DM(0x2e4404) = R0;
.GLOBAL wr_a2f_ml_1.;
wr_a2f_ml_1.:
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY 6;
      R12 = 0x2e4000;
      R1 = R12 + R1;
      DM(0x2e440c) = R1;
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x257898;
      R2 = R12 + R1;
      I4 = R2;
      R3 = DM(0, I4);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0x170849;                   // -> wr_a2f_else_2.
      R3 = LSHIFT R3 BY -16;
.GLOBAL wr_a2f_else_2.;
wr_a2f_else_2.:
      R12 = 0xffff;
      R3 = R3 AND R12;
      DM(0x2e4408) = R3;
      R5 = 0x0;
      R12 = 0xf;
      COMP(R3, R12);
      IF GT JUMP 0x1708a4;                   // -> wr_a2f_else_3.
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x25c540;
      R2 = R12 + R1;
      I4 = R2;
      R4 = DM(0, I4);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0x170875;                   // -> wr_a2f_else_4.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_a2f_else_4.;
wr_a2f_else_4.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x6;
      R4 = R4 - R12;
      R6 = 0x0;
      COMP(R4, R6);
      IF NE JUMP 0x170884;                   // -> wr_a2f_else_5.
      R5 = 0x1;
.GLOBAL wr_a2f_else_5.;
wr_a2f_else_5.:
      R6 = 0x1;
      COMP(R4, R6);
      IF NE JUMP 0x17088c;                   // -> wr_a2f_else_6.
      R5 = 0x2;
.GLOBAL wr_a2f_else_6.;
wr_a2f_else_6.:
      R6 = 0x2;
      COMP(R4, R6);
      IF NE JUMP 0x170894;                   // -> wr_a2f_else_7.
      R5 = 0x3;
.GLOBAL wr_a2f_else_7.;
wr_a2f_else_7.:
      R6 = 0x3;
      COMP(R4, R6);
      IF NE JUMP 0x17089c;                   // -> wr_a2f_else_8.
      R5 = 0x4;
.GLOBAL wr_a2f_else_8.;
wr_a2f_else_8.:
      R6 = 0x4;
      COMP(R4, R6);
      IF NE JUMP 0x1708a4;                   // -> wr_a2f_else_9.
      R5 = 0x5;
.GLOBAL wr_a2f_else_9.;
wr_a2f_else_9.:
.GLOBAL wr_a2f_else_3.;
wr_a2f_else_3.:
      R0 = DM(0x2e440c);
      I2 = R0;
      R5 = PASS R5;
      IF NE JUMP 0x1708b4;                   // -> wr_a2f_else_10.
      R0 = 0x0;
      DM(12, I2) = R0;
      JUMP 0x171190;                         // -> wr_a2f_fi_11.
.GLOBAL wr_a2f_else_10.;
wr_a2f_else_10.:
      DM(0x2e4450) = R5;
      R6 = DM(12, I2);
      R7 = DM(13, I2);
      R8 = DM(0x2e4408);
      R9 = 0x0;
      COMP(R6, R5);
      IF EQ JUMP 0x1708c6;                   // -> wr_a2f_else_12.
      R9 = 0x1;
.GLOBAL wr_a2f_else_12.;
wr_a2f_else_12.:
      COMP(R7, R8);
      IF EQ JUMP 0x1708cc;                   // -> wr_a2f_else_13.
      R9 = 0x1;
.GLOBAL wr_a2f_else_13.;
wr_a2f_else_13.:
      R9 = PASS R9;
      IF EQ JUMP 0x1708ec;                   // -> wr_a2f_else_14.
      R0 = DM(0x2e440c);
      I3 = R0;
      R8 = 0x0;
      R11 = 0x10;
.GLOBAL wr_a2f_loop_15.;
wr_a2f_loop_15.:
      DM(I3, M6) = F8;
      R11 = R11 - 1;
      IF NE JUMP 0x1708d9;                   // -> wr_a2f_loop_15.
      R8 = -0x40800000;                 // -1.0
      DM(4, I2) = R8;
      DM(9, I2) = R8;
      DM(12, I2) = R5;
      R8 = DM(0x2e4408);
      DM(13, I2) = R8;
.GLOBAL wr_a2f_else_14.;
wr_a2f_else_14.:
      R0 = DM(0x2e440c);
      I2 = R0;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R2 = DM(0x2e4400);
      R1 = 0x1;
      R1 = LSHIFT R1 BY R2;
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF EQ JUMP 0x170907;                   // -> wr_a2f_else_16.
      R0 = 0x1;
      DM(11, I2) = R0;
.GLOBAL wr_a2f_else_16.;
wr_a2f_else_16.:
      R8 = DM(0x2e4450);
      R9 = 0x1;
      COMP(R8, R9);
      IF NE JUMP 0x170915;                   // -> wr_a2f_else_17.
      R10 = 0x2af8;
      DM(0x2e4488) = R10;
.GLOBAL wr_a2f_else_17.;
wr_a2f_else_17.:
      R9 = 0x2;
      COMP(R8, R9);
      IF NE JUMP 0x170920;                   // -> wr_a2f_else_18.
      R10 = 0x251c;
      DM(0x2e4488) = R10;
.GLOBAL wr_a2f_else_18.;
wr_a2f_else_18.:
      R9 = 0x3;
      COMP(R8, R9);
      IF NE JUMP 0x17092b;                   // -> wr_a2f_else_19.
      R10 = 0x2710;
      DM(0x2e4488) = R10;
.GLOBAL wr_a2f_else_19.;
wr_a2f_else_19.:
      R9 = 0x4;
      COMP(R8, R9);
      IF NE JUMP 0x170936;                   // -> wr_a2f_else_20.
      R10 = 0x2ee0;
      DM(0x2e4488) = R10;
.GLOBAL wr_a2f_else_20.;
wr_a2f_else_20.:
      R9 = 0x5;
      COMP(R8, R9);
      IF NE JUMP 0x170941;                   // -> wr_a2f_else_21.
      R10 = 0x2af8;
      DM(0x2e4488) = R10;
.GLOBAL wr_a2f_else_21.;
wr_a2f_else_21.:
      R10 = DM(0x2de010);
      R10 = PASS R10;
      IF EQ JUMP 0x17098e;                   // -> wr_a2f_a2go_22.
      R9 = 0x146026;
      R9 = R9 - R10;
      R10 = MIN(R10, R9);
      R9 = LSHIFT R10 BY -3;
      R10 = DM(0x2de000);
      R10 = R10 + R9;                   // LIMIT + P/8
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;                     // into the frame
      R9 = DM(0x2e4488);
      R8 = R8 + R9;                     // and this model's bound
      COMP(R8, R10);
      IF LE JUMP 0x17098e;                   // -> wr_a2f_a2go_22.
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x254a60;
      R1 = R12 + R1;
      I1 = R1;
      R0 = DM(0, I1);
      I1 = R0;
      R8 = 0x0;
      R11 = 0x20;
.GLOBAL wr_a2f_loop_24.;
wr_a2f_loop_24.:
      DM(I1, M6) = F8;
      R11 = R11 - 1;
      IF NE JUMP 0x170978;                   // -> wr_a2f_loop_24.
      R0 = DM(0x2e4400);
      R1 = 0x1;
      R1 = LSHIFT R1 BY R0;
      R8 = DM(0x2de018);
      R8 = R8 OR R1;
      DM(0x2de018) = R8;
      JUMP 0x171190;                         // -> wr_a2f_a2done_23.
.GLOBAL wr_a2f_a2go_22.;
wr_a2f_a2go_22.:
      R8 = DM(0x2e4450);
      R12 = -0x1;
      R8 = R8 + R12;
      DM(0x2e44a8) = R8;
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY 9;
      R2 = LSHIFT R0 BY 5;
      R8 = 0x0;
      R8 = R8 + R1;
      R8 = R8 + R2;
      R2 = LSHIFT R0 BY 4;
      R8 = R8 + R2;
      R2 = LSHIFT R0 BY 2;
      R8 = R8 + R2;
      R12 = 0x2554b8;
      R8 = R12 + R8;
      I4 = R8;
      R5 = DM(115, I4);
      R12 = 0x43000000;                 // 128.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4454) = R5;
      R5 = DM(116, I4);
      R12 = 0x43000000;                 // 128.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4458) = R5;
      R5 = DM(114, I4);
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x3f800000;                 // 1.0
      F5 = MIN(F5, F12);
      R12 = 0x40a00000;                 // 5.0
      F5 = F5 * F12;
      R5 = TRUNC F5;
      R12 = 0x4;
      R5 = MIN(R5, R12);
      DM(0x2e445c) = R5;
      R5 = DM(126, I4);
      R12 = 0x42fe0000;                 // 127.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4464) = R5;
      R5 = DM(127, I4);
      R12 = 0x42fe0000;                 // 127.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4468) = R5;
      R5 = DM(123, I4);
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x3f800000;                 // 1.0
      F5 = MIN(F5, F12);
      R12 = 0x40a00000;                 // 5.0
      F5 = F5 * F12;
      R5 = TRUNC F5;
      R12 = 0x4;
      R5 = MIN(R5, R12);
      DM(0x2e446c) = R5;
      R5 = DM(129, I4);
      R12 = 0x3f000000;                 // 0.5
      F5 = F5 - F12;
      R12 = 0x43283aef;                 // 168.23020935058594
      F5 = F5 * F12;
      DM(0x2e4420) = R5;
      R5 = DM(130, I4);
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x40000000;                 // 2.0
      F5 = MIN(F5, F12);
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x254b14;
      R1 = R12 + R1;
      I1 = R1;
      R6 = DM(0, I1);
      R7 = LSHIFT R6 BY -23;
      R12 = 0xff;
      R7 = R7 AND R12;
      COMP(R7, R12);
      IF NE JUMP 0x170a69;                   // -> wr_a2f_else_25.
      R6 = 0x0;
      JUMP 0x170a6f;                         // -> wr_a2f_fi_26.
.GLOBAL wr_a2f_else_25.;
wr_a2f_else_25.:
      R6 = PASS R6;
      IF GE JUMP 0x170a6f;                   // -> wr_a2f_else_27.
      R6 = 0x0;
.GLOBAL wr_a2f_else_27.;
wr_a2f_else_27.:
.GLOBAL wr_a2f_fi_26.;
wr_a2f_fi_26.:
      R12 = 0x42700000;                 // 60.0
      F6 = F6 - F12;
      F5 = F5 * F6;
      R12 = 0x3f9589b8;                 // 1.1682653427124023
      F5 = F5 * F12;
      DM(0x2e441c) = R5;
      R0 = DM(124, I4);
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      R1 = -0x3ec08c26;                 // -11.965784072875977
      F0 = F0 * F1;
      R1 = 0x3fde54e3;                  // 1.736965537071228
      F0 = F1 + F0;
      R12 = 0x170a97;                        // return address - 1: wr_a2f_ret_28. - 1
      I12 = R12;
      JUMP 0x1711a8;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_28.;
wr_a2f_ret_28.:
      DM(0x2e4448) = R0;
      R0 = DM(125, I4);
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      R1 = -0x3ebb6588;                 // -12.287712097167969
      F0 = F0 * F1;
      R12 = 0x170ab2;                        // return address - 1: wr_a2f_ret_29. - 1
      I12 = R12;
      JUMP 0x1711a8;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_29.;
wr_a2f_ret_29.:
      R1 = -0x40726c6c;                 // -1.1060662269592285
      F0 = F0 * F1;
      R12 = 0x170abe;                        // return address - 1: wr_a2f_ret_30. - 1
      I12 = R12;
      JUMP 0x1711a8;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_30.;
wr_a2f_ret_30.:
      DM(0x2e444c) = R0;
      R0 = DM(0x2e440c);
      I2 = R0;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R2 = DM(0x2e4400);
      R1 = 0x1;
      R1 = LSHIFT R1 BY R2;
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF EQ JUMP 0x170add;                   // -> wr_a2f_else_31.
      R0 = 0x1;
      DM(11, I2) = R0;
.GLOBAL wr_a2f_else_31.;
wr_a2f_else_31.:
      R1 = DM(10, I2);
      R2 = DM(11, I2);
      R3 = DM(0x2e4448);
      R4 = DM(0x2e444c);
      R2 = PASS R2;
      IF EQ JUMP 0x170afa;                   // -> wr_a2f_else_32.
      F1 = F1 + F3;
      R12 = 0x3f800000;                 // 1.0
      COMP(F1, F12);
      IF LT JUMP 0x170af7;                   // -> wr_a2f_else_33.
      F1 = PASS F12;
      R2 = 0x0;
.GLOBAL wr_a2f_else_33.;
wr_a2f_else_33.:
      JUMP 0x170afb;                         // -> wr_a2f_fi_34.
.GLOBAL wr_a2f_else_32.;
wr_a2f_else_32.:
      F1 = F1 * F4;
.GLOBAL wr_a2f_fi_34.;
wr_a2f_fi_34.:
      DM(0x2e4414) = R1;
      R2 = PASS R2;
      IF EQ JUMP 0x170b11;                   // -> wr_a2f_else_35.
      F1 = F1 + F3;
      R12 = 0x3f800000;                 // 1.0
      COMP(F1, F12);
      IF LT JUMP 0x170b0e;                   // -> wr_a2f_else_36.
      F1 = PASS F12;
      R2 = 0x0;
.GLOBAL wr_a2f_else_36.;
wr_a2f_else_36.:
      JUMP 0x170b12;                         // -> wr_a2f_fi_37.
.GLOBAL wr_a2f_else_35.;
wr_a2f_else_35.:
      F1 = F1 * F4;
.GLOBAL wr_a2f_fi_37.;
wr_a2f_fi_37.:
      DM(0x2e4418) = R1;
      R0 = DM(0x2e440c);
      I2 = R0;
      DM(10, I2) = R1;
      DM(11, I2) = R2;
      R0 = DM(0x2e4400);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x254a60;
      R1 = R12 + R1;
      I1 = R1;
      R0 = DM(0, I1);
      DM(0x2e4424) = R0;
      R0 = 0x2e4454;
      DM(0x2e4428) = R0;
      R0 = 0x2;
      DM(0x2e442c) = R0;
.GLOBAL wr_a2f_ml_38.;
wr_a2f_ml_38.:
      R8 = DM(0x2e4428);
      I1 = R8;
      R7 = DM(0, I1);
      R6 = DM(0x2e441c);
      F7 = F7 + F6;
      R5 = DM(0x2e4420);
      R6 = DM(0x2e4414);
      F5 = F5 * F6;
      F5 = F7 + F5;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4440) = R5;
      R5 = DM(0x2e4420);
      R6 = DM(0x2e4418);
      F5 = F5 * F6;
      F5 = F7 + F5;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2e4444) = R5;
      R8 = DM(0x2e4428);
      I1 = R8;
      R0 = DM(1, I1);
      DM(0x2e44a0) = R0;
      R0 = DM(2, I1);
      DM(0x2e44a4) = R0;
      R0 = DM(3, I1);
      R8 = DM(0x2e440c);
      R8 = R8 + R0;
      DM(0x2e44b0) = R8;
      I2 = R8;
      R0 = DM(4, I2);
      R5 = DM(0x2e4444);
      R12 = 0x0;                        // 0.0
      COMP(F0, F12);
      IF GE JUMP 0x170b97;                   // -> wr_a2f_else_39.
      F0 = PASS F5;
.GLOBAL wr_a2f_else_39.;
wr_a2f_else_39.:
      DM(0x2e4434) = R0;
      DM(4, I2) = R5;
      R9 = 0x0;
      R8 = DM(0x2e44b0);
      I3 = R8;
      R11 = 0x4;
.GLOBAL wr_a2f_loop_40.;
wr_a2f_loop_40.:
      R0 = DM(I3, M6);
      R12 = 0x7fffffff;
      R0 = R0 AND R12;
      R12 = 0x461c4000;
      COMP(R0, R12);
      IF LT JUMP 0x170bb3;                   // -> wr_a2f_else_41.
      R9 = 0x1;
.GLOBAL wr_a2f_else_41.;
wr_a2f_else_41.:
      R11 = R11 - 1;
      IF NE JUMP 0x170ba5;                   // -> wr_a2f_loop_40.
      R9 = PASS R9;
      IF EQ JUMP 0x170bc5;                   // -> wr_a2f_else_42.
      R0 = 0x0;
      DM(0, I2) = R0;
      DM(1, I2) = R0;
      DM(2, I2) = R0;
      DM(3, I2) = R0;
.GLOBAL wr_a2f_else_42.;
wr_a2f_else_42.:
      R0 = DM(0x2e44a8);
      R1 = 0x0;
      COMP(R0, R1);
      IF NE JUMP 0x170bdc;                   // -> wr_a2f_else_43.
      R15 = DM(0x2e4434);
      R12 = 0x170bd8;                        // return address - 1: wr_a2f_ret_44. - 1
      I12 = R12;
      JUMP 0x1711e2;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_44.;
wr_a2f_ret_44.:
      DM(0x2e4434) = R15;
.GLOBAL wr_a2f_else_43.;
wr_a2f_else_43.:
      R15 = DM(0x2e4440);
      R12 = 0x170be6;                        // return address - 1: wr_a2f_ret_45. - 1
      I12 = R12;
      JUMP 0x1711e2;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_45.;
wr_a2f_ret_45.:
      DM(0x2e4438) = R15;
      R15 = DM(0x2e4444);
      R12 = 0x170bf4;                        // return address - 1: wr_a2f_ret_46. - 1
      I12 = R12;
      JUMP 0x1711e2;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_46.;
wr_a2f_ret_46.:
      DM(0x2e443c) = R15;
      R0 = DM(0x2e4424);
      DM(0x2e44ac) = R0;
      R0 = 0x2;
      DM(0x2e4430) = R0;
      R8 = DM(0x2e44b0);
      I3 = R8;
      R9 = 0x0;
      R11 = 0x4;
.GLOBAL wr_a2f_loop_47.;
wr_a2f_loop_47.:
      R0 = DM(I3, M6);
      R9 = R9 OR R0;
      R11 = R11 - 1;
      IF NE JUMP 0x170c0c;                   // -> wr_a2f_loop_47.
      R8 = DM(0x2e4424);
      I3 = R8;
      R11 = 0x20;
.GLOBAL wr_a2f_loop_48.;
wr_a2f_loop_48.:
      R0 = DM(I3, M6);
      R9 = R9 OR R0;
      R11 = R11 - 1;
      IF NE JUMP 0x170c19;                   // -> wr_a2f_loop_48.
      DM(0x2e4494) = R9;
.GLOBAL wr_a2f_ml_49.;
wr_a2f_ml_49.:
      R0 = DM(0x2e4434);
      DM(0x2e4498) = R0;
      R0 = DM(0x2e4438);
      DM(0x2e449c) = R0;
      R0 = DM(0x2e4494);
      R0 = PASS R0;
      IF EQ JUMP 0x171151;                   // -> wr_a2f_else_50.
      R0 = DM(0x2e44a8);                // model
      R1 = 0x0;
      COMP(R0, R1);
      IF NE JUMP 0x170de9;                   // -> wr_a2f_else_51.
      R0 = DM(0x2e44a0);                // res
      R12 = 0x3c6f5ebd;                 // 0.01460998971015215
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F12 - F1;
      R12 = 0x42c80000;                 // 100.0
      F0 = F0 - F12;
      R12 = 0x0;                        // 0.0
      COMP(F0, F12);
      IF LE JUMP 0x170c5b;                   // -> wr_a2f_else_52.
      F0 = F0 * F0;
      R12 = 0x397a0000;                 // 0.0002384185791015625
      F0 = F0 * F12;
      F1 = F1 - F0;
.GLOBAL wr_a2f_else_52.;
wr_a2f_else_52.:
      DM(0x2e44bc) = R1;                // k
      R0 = DM(0x2e44a4);                // mode
      R8 = 0x2e459c;
      R2 = LSHIFT R0 BY 3;
      R8 = R8 + R2;
      R2 = LSHIFT R0 BY 4;
      R8 = R8 + R2;
      I3 = R8;
      DM(0x2e44b4) = R8;                // row
      R0 = DM(0x2e44b0);                // zp
      DM(0x2e453c) = R0;                // t1
      R0 = DM(0x2e44a4);                // mode
      R1 = 0x1;
      R2 = 0x1;
      COMP(R0, R2);
      IF NE JUMP 0x170c84;                   // -> wr_a2f_else_53.
      R1 = 0x2;
.GLOBAL wr_a2f_else_53.;
wr_a2f_else_53.:
      DM(0x2e44b8) = R1;                // nst
.GLOBAL wr_a2f_ml_54.;
wr_a2f_ml_54.:
      R9 = DM(0x2e44bc);                // k
      R13 = DM(0x2e4498);               // gs
      F15 = F13 + F9;
      F15 = F13 * F15;
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x170c9d;                        // return address - 1: wr_a2f_ret_55. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_55.;
wr_a2f_ret_55.:
      R13 = DM(0x2e4498);               // gs
      F14 = F13 * F15;
      F13 = F13 * F14;
      DM(0x2e44c0) = R15;               // a1
      DM(0x2e44c4) = R14;               // a2
      DM(0x2e44c8) = R13;               // a3
      R13 = DM(0x2e449c);               // ge
      F15 = F13 + F9;
      F15 = F13 * F15;
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x170cc0;                        // return address - 1: wr_a2f_ret_56. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_56.;
wr_a2f_ret_56.:
      R13 = DM(0x2e449c);               // ge
      F14 = F13 * F15;
      F13 = F13 * F14;
      R12 = 0x3d800000;                 // 0.0625
      R10 = DM(0x2e44c0);               // a1
      F15 = F15 - F10;
      F15 = F15 * F12;
      F10 = F10 + F15;
      DM(0x2e44c0) = R10;               // a1
      DM(0x2e44cc) = R15;               // d1
      R10 = DM(0x2e44c4);               // a2
      F14 = F14 - F10;
      F14 = F14 * F12;
      F10 = F10 + F14;
      DM(0x2e44c4) = R10;               // a2
      DM(0x2e44d0) = R14;               // d2
      R10 = DM(0x2e44c8);               // a3
      F13 = F13 - F10;
      F13 = F13 * F12;
      F10 = F10 + F13;
      DM(0x2e44c8) = R10;               // a3
      DM(0x2e44d4) = R13;               // d3
      R0 = DM(0x2e44b4);                // row
      I3 = R0;
      R10 = DM(1, I3);
      F9 = F10 * F9, R10 = DM(2, I3);
      F9 = F9 + F10;
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      R1 = DM(0, I2);
      R2 = DM(1, I2);
      R3 = DM(0x2e44c0);                // a1
      R4 = DM(0x2e44c4);                // a2
      R5 = DM(0x2e44c8);                // a3
      R6 = DM(0x2e44cc);                // d1
      R7 = DM(0x2e44d0);                // d2
      R8 = DM(0x2e44d4);                // d3
      R0 = DM(0x2e44ac);                // buf
      I0 = R0;
      R12 = 0x2e44e8;
      I2 = R12;
      R10 = 0x2e4548;
      I1 = R10;
      R11 = 0x10;
.GLOBAL wr_a2f_loop_57.;
wr_a2f_loop_57.:
      F13 = F3 * F1, F0 = DM(0, I0);
      F10 = F0 - F2, F12 = DM(7, I1);
      F14 = F4 * F10;
      F13 = F13 + F14;
      F14 = F4 * F1;
      F15 = F5 * F10, F10 = DM(0, I3);
      F14 = F14 + F15;
      F14 = F2 + F14;
      F15 = F13 + F13;
      F1 = F15 - F1;
      F15 = F14 + F14;
      F2 = F15 - F2;
      F10 = F10 * F0;
      F15 = F9 * F13;
      F10 = F10 + F15, F15 = DM(3, I3);
      F15 = F15 * F14;
      F10 = F10 + F15, F15 = DM(4, I3);
      F10 = MIN(F10, F15), F15 = DM(5, I3);
      F10 = MAX(F10, F15);
      F3 = F3 + F6;
      F4 = F4 + F7;
      F5 = F5 + F8;
      F15 = ABS F1;
      DM(I0, M6) = F10;
      COMP(F15, F12);
      IF LE JUMP 0x170d7e;                   // -> wr_a2f_else_58.
      F10 = PASS F15;
      F15 = F15 - F12;
      R12 = 0x40000000;                 // 2.0
      F15 = MIN(F15, F12);
      R12 = 0x170d66;                        // return address - 1: wr_a2f_ret_59. - 1
      I12 = R12;
      JUMP 0x17127b;                         // -> wr_a2f_sub_a2th.
.GLOBAL wr_a2f_ret_59.;
wr_a2f_ret_59.:
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x3f8f9db2;                 // 1.121999979019165
      F12 = F15 * F12;
      R12 = 0x0;                        // 0.0
      COMP(F1, F12);
      IF GE JUMP 0x170d7c;                   // -> wr_a2f_else_60.
      F1 = F12 - F15;
      JUMP 0x170d7e;                         // -> wr_a2f_fi_61.
.GLOBAL wr_a2f_else_60.;
wr_a2f_else_60.:
      F1 = PASS F15;
.GLOBAL wr_a2f_fi_61.;
wr_a2f_fi_61.:
.GLOBAL wr_a2f_else_58.;
wr_a2f_else_58.:
      F15 = ABS F2;
      R12 = DM(8, I1);
      COMP(F15, F12);
      IF LE JUMP 0x170db2;                   // -> wr_a2f_else_62.
      F10 = PASS F15;
      F15 = F15 - F12;
      R12 = 0x3f000000;                 // 0.5
      F15 = F15 * F12;
      R12 = 0x40000000;                 // 2.0
      F15 = MIN(F15, F12);
      R12 = 0x170d99;                        // return address - 1: wr_a2f_ret_63. - 1
      I12 = R12;
      JUMP 0x17127b;                         // -> wr_a2f_sub_a2th.
.GLOBAL wr_a2f_ret_63.;
wr_a2f_ret_63.:
      F15 = F15 + F15;
      R12 = 0x40000000;                 // 2.0
      F15 = F12 + F15;
      R12 = 0x3f8f9db2;                 // 1.121999979019165
      F12 = F15 * F12;
      R12 = 0x0;                        // 0.0
      COMP(F2, F12);
      IF GE JUMP 0x170db0;                   // -> wr_a2f_else_64.
      F2 = F12 - F15;
      JUMP 0x170db2;                         // -> wr_a2f_fi_65.
.GLOBAL wr_a2f_else_64.;
wr_a2f_else_64.:
      F2 = PASS F15;
.GLOBAL wr_a2f_fi_65.;
wr_a2f_fi_65.:
.GLOBAL wr_a2f_else_62.;
wr_a2f_else_62.:
      R11 = R11 - 1;
      IF NE JUMP 0x170d25;                   // -> wr_a2f_loop_57.
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      DM(0, I2) = R1;
      DM(1, I2) = R2;
      R1 = 0x3fb50800;                  // 1.414306640625
      DM(0x2e44bc) = R1;                // k
      R1 = 0x2e4614;
      DM(0x2e44b4) = R1;                // row
      R8 = DM(0x2e44b0);                // zp
      R9 = 0x8;
      R8 = R8 + R9;
      DM(0x2e44b0) = R8;                // zp
      R0 = DM(0x2e44b8);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2e44b8) = R0;
      IF NE JUMP 0x170c87;                   // -> wr_a2f_ml_54.
      R0 = DM(0x2e453c);                // t1
      DM(0x2e44b0) = R0;                // zp
      JUMP 0x171151;                         // -> wr_a2f_fi_66.
.GLOBAL wr_a2f_else_51.;
wr_a2f_else_51.:
      R0 = DM(0x2e44a8);                // model
      R2 = 0x0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x170df6;                   // -> wr_a2f_else_67.
      R2 = 0x1;
.GLOBAL wr_a2f_else_67.;
wr_a2f_else_67.:
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x170dfe;                   // -> wr_a2f_else_68.
      R2 = 0x1;
.GLOBAL wr_a2f_else_68.;
wr_a2f_else_68.:
      R2 = PASS R2;
      IF EQ JUMP 0x170e8c;                   // -> wr_a2f_else_69.
      R0 = DM(0x2e4544);                // cv
      R0 = PASS R0;
      IF NE JUMP 0x170e81;                   // -> wr_a2f_else_70.
      R0 = DM(0x2e44a8);                // model
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x170e31;                   // -> wr_a2f_else_71.
      R0 = DM(0x2e44a0);                // res
      R12 = 0x3d077551;                 // 0.03307086601853371
      F0 = F0 * F12;
      DM(0x2e44bc) = R0;                // k
      R12 = 0x3f000000;                 // 0.5
      F1 = F12 * F0;
      R12 = 0x3f800000;                 // 1.0
      F1 = F12 + F1;
      DM(0x2e44e0) = R1;                // cin
      R1 = 0x1;
      DM(0x2e44f4) = R1;                // ota
      JUMP 0x170e46;                         // -> wr_a2f_fi_72.
.GLOBAL wr_a2f_else_71.;
wr_a2f_else_71.:
      R0 = DM(0x2e44a0);                // res
      R12 = 0x3d145beb;                 // 0.03622047230601311
      F0 = F0 * F12;
      DM(0x2e44bc) = R0;                // k
      R1 = 0x3f800000;                  // 1.0
      DM(0x2e44e0) = R1;                // cin
      R1 = 0x0;
      DM(0x2e44f4) = R1;                // ota
.GLOBAL wr_a2f_fi_72.;
wr_a2f_fi_72.:
      R15 = DM(0x2e449c);               // ge
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x170e55;                        // return address - 1: wr_a2f_ret_73. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_73.;
wr_a2f_ret_73.:
      DM(0x2e4538) = R15;               // t0
      R14 = DM(0x2e449c);               // ge
      F14 = F14 * F15;
      DM(0x2e44e8) = R14;               // G
      R12 = 0x3f800000;                 // 1.0
      F13 = F12 - F14;
      DM(0x2e44ec) = R13;               // H
      F15 = F14 * F14;
      F15 = F15 * F14;
      F15 = F15 * F14;
      DM(0x2e44f0) = R15;               // G4
      R13 = DM(0x2e44bc);               // k
      F15 = F13 * F15;
      F15 = F12 + F15;
      R12 = 0x170e7d;                        // return address - 1: wr_a2f_ret_74. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_74.;
wr_a2f_ret_74.:
      DM(0x2e44e4) = R15;               // inv
.GLOBAL wr_a2f_else_70.;
wr_a2f_else_70.:
      R12 = 0x170e88;                        // return address - 1: wr_a2f_ret_75. - 1
      I12 = R12;
      JUMP 0x1712b0;                         // -> wr_a2f_sub_a2lad.
.GLOBAL wr_a2f_ret_75.;
wr_a2f_ret_75.:
      JUMP 0x171151;                         // -> wr_a2f_fi_76.
.GLOBAL wr_a2f_else_69.;
wr_a2f_else_69.:
      R0 = DM(0x2e44a8);                // model
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x171045;                   // -> wr_a2f_else_77.
      R0 = DM(0x2e4544);                // cv
      R0 = PASS R0;
      IF NE JUMP 0x170f71;                   // -> wr_a2f_else_78.
      R0 = DM(0x2e44a0);                // res
      R12 = 0x3e3162c6;                 // 0.17322835326194763
      F0 = F0 * F12;
      DM(0x2e44bc) = R0;                // k
      R12 = 0x3f000000;                 // 0.5
      F1 = F12 * F0;
      R12 = 0x3f800000;                 // 1.0
      F1 = F12 + F1;
      DM(0x2e44e0) = R1;                // cin
      R12 = 0x3dba2e8c;                 // 0.09090909361839294
      F1 = F0 * F12;
      R12 = 0x3f800000;                 // 1.0
      F1 = F12 + F1;
      DM(0x2e44f8) = R1;                // gout
      R0 = DM(0x2e449c);                // ge
      R12 = 0x3f560bfd;                 // 0.8361204266548157
      F0 = F0 * F12;
      DM(0x2e44fc) = R0;                // gd
      F1 = F0 + F0;
      R12 = 0x3f800000;                 // 1.0
      F1 = F12 + F1;
      DM(0x2e453c) = R1;                // t1
      F2 = F0 * F0;
      DM(0x2e4540) = R2;                // t2
      F15 = PASS F1;
      R12 = 0x170ee2;                        // return address - 1: wr_a2f_ret_79. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_79.;
wr_a2f_ret_79.:
      DM(0x2e4500) = R15;               // ip1
      R0 = DM(0x2e44fc);                // gd
      F1 = F0 * F15;
      DM(0x2e4510) = R1;                // h1
      R2 = DM(0x2e4540);                // t2
      F2 = F2 * F15;
      R15 = DM(0x2e453c);               // t1
      F15 = F15 - F2;
      R12 = 0x170efd;                        // return address - 1: wr_a2f_ret_80. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_80.;
wr_a2f_ret_80.:
      DM(0x2e4504) = R15;               // ip2
      R0 = DM(0x2e44fc);                // gd
      F1 = F0 * F15;
      DM(0x2e4520) = R1;                // gp2
      R2 = DM(0x2e4540);                // t2
      F2 = F2 * F15;
      R15 = DM(0x2e453c);               // t1
      F15 = F15 - F2;
      R12 = 0x170f18;                        // return address - 1: wr_a2f_ret_81. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_81.;
wr_a2f_ret_81.:
      DM(0x2e4508) = R15;               // ip3
      R0 = DM(0x2e44fc);                // gd
      F1 = F0 * F15;
      DM(0x2e4524) = R1;                // gp3
      R2 = DM(0x2e4540);                // t2
      F2 = F2 * F15;
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F0;
      F15 = F15 - F2;
      R12 = 0x170f35;                        // return address - 1: wr_a2f_ret_82. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_82.;
wr_a2f_ret_82.:
      DM(0x2e450c) = R15;               // ip4
      R0 = DM(0x2e44fc);                // gd
      F1 = F0 * F15;
      DM(0x2e4538) = R1;                // t0
      R0 = DM(0x2e4510);                // h1
      R1 = DM(0x2e4520);                // gp2
      F0 = F1 * F0;
      DM(0x2e4514) = R0;                // h2
      R1 = DM(0x2e4524);                // gp3
      F0 = F1 * F0;
      DM(0x2e4518) = R0;                // h3
      R1 = DM(0x2e4538);                // t0
      F0 = F1 * F0;
      DM(0x2e451c) = R0;                // h4
      R1 = DM(0x2e44bc);                // k
      F15 = F1 * F0;
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x170f6d;                        // return address - 1: wr_a2f_ret_83. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_83.;
wr_a2f_ret_83.:
      DM(0x2e44e4) = R15;               // inv
.GLOBAL wr_a2f_else_78.;
wr_a2f_else_78.:
      R0 = DM(0x2e44a4);                // mode
      R8 = 0x2e4690;
      R2 = LSHIFT R0 BY 2;
      R8 = R8 + R2;
      R2 = LSHIFT R0 BY 4;
      R8 = R8 + R2;
      I3 = R8;
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      R1 = DM(0, I2);
      R2 = DM(1, I2);
      R3 = DM(2, I2);
      R4 = DM(3, I2);
      R5 = DM(0x2e44fc);                // gd
      R0 = DM(0x2e44ac);                // buf
      I0 = R0;
      R12 = 0x2e44e8;
      I2 = R12;
      R10 = 0x2e4548;
      I1 = R10;
      R11 = 0x10;
.GLOBAL wr_a2f_loop_84.;
wr_a2f_loop_84.:
      F10 = DM(6, I2);
      F6 = F1 * F10, F14 = DM(7, I2);
      F7 = F5 * F6, F12 = DM(8, I2);
      F7 = F2 + F7, F10 = DM(9, I2);
      F7 = F7 * F14, F0 = DM(0, I0);
      F8 = F5 * F7, F14 = DM(-1, I2);
      F8 = F3 + F8;
      F8 = F8 * F12, F12 = DM(-11, I2);
      F9 = F5 * F8;
      F9 = F4 + F9;
      F9 = F9 * F10, F10 = DM(-2, I2);
      F15 = F0 * F10, F10 = DM(10, I2);
      F13 = F12 * F9, F12 = DM(0, I1);
      F15 = F15 - F13;
      F15 = F15 * F14;
      F15 = MIN(F15, F12), F12 = DM(1, I1);
      F15 = MAX(F15, F12), F12 = DM(2, I1);
      F13 = F15 * F15;
      F14 = F12 * F13, F12 = DM(3, I1);
      F14 = F12 + F14;
      F13 = F12 + F13, F12 = DM(4, I1);
      F13 = F15 * F13;
      R15 = R12 - R14;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15, F14 = DM(13, I2);
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12, F12 = DM(11, I2);
      F15 = F13 * F15, F13 = DM(12, I2);
      F10 = F10 * F15;
      F14 = F14 * F15;
      F6 = F6 + F10, F10 = DM(15, I2);
      F13 = F13 * F15;
      F9 = F9 + F14;
      F12 = F12 * F15;
      F8 = F8 + F13, F13 = DM(10, I2);
      F10 = F10 * F9;
      F7 = F7 + F12, F12 = DM(14, I2);
      F8 = F8 + F10;
      F12 = F12 * F8;
      F7 = F7 + F12;
      F13 = F13 * F7;
      F10 = F7 + F7;
      F12 = F8 + F8;
      F6 = F6 + F13;
      F2 = F10 - F2, F10 = DM(0, I3);
      F3 = F12 - F3, F12 = DM(1, I3);
      F13 = F9 + F9;
      F14 = F6 + F6;
      F4 = F13 - F4, F13 = DM(2, I3);
      F10 = F10 * F15;
      F12 = F12 * F6;
      F1 = F14 - F1, F14 = DM(3, I3);
      F10 = F10 + F12, F12 = DM(4, I3);
      F13 = F13 * F7;
      F10 = F10 + F13;
      F14 = F14 * F8;
      F10 = F10 + F14;
      F12 = F12 * F9;
      F10 = F10 + F12, F12 = DM(4, I2);
      F10 = F12 * F10, F12 = DM(5, I1);
      F10 = MIN(F10, F12), F12 = DM(6, I1);
      F10 = MAX(F10, F12);
      DM(I0, M6) = F10;
      R11 = R11 - 1;
      IF NE JUMP 0x170fa2;                   // -> wr_a2f_loop_84.
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      DM(0, I2) = R1;
      DM(1, I2) = R2;
      DM(2, I2) = R3;
      DM(3, I2) = R4;
      JUMP 0x171151;                         // -> wr_a2f_fi_85.
.GLOBAL wr_a2f_else_77.;
wr_a2f_else_77.:
      R0 = DM(0x2e44a8);                // model
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x171151;                   // -> wr_a2f_else_86.
      R0 = DM(0x2e4544);                // cv
      R0 = PASS R0;
      IF NE JUMP 0x17109e;                   // -> wr_a2f_else_87.
      R0 = DM(0x2e44a0);                // res
      R12 = 0x3c945beb;                 // 0.018110236153006554
      F0 = F0 * F12;
      DM(0x2e44bc) = R0;                // k
      R15 = DM(0x2e449c);               // ge
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 + F15;
      R12 = 0x17106e;                        // return address - 1: wr_a2f_ret_88. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_88.;
wr_a2f_ret_88.:
      DM(0x2e4538) = R15;               // t0
      R14 = DM(0x2e449c);               // ge
      F14 = F14 * F15;
      DM(0x2e44e8) = R14;               // G
      R12 = 0x3f800000;                 // 1.0
      F13 = F12 - F14;
      DM(0x2e4534) = R13;               // omG
      R0 = DM(0x2e44bc);                // k
      F15 = F0 * F14;
      F15 = F15 * F13;
      F15 = F12 - F15;
      R12 = 0x171090;                        // return address - 1: wr_a2f_ret_89. - 1
      I12 = R12;
      JUMP 0x171260;                         // -> wr_a2f_sub_a2rc.
.GLOBAL wr_a2f_ret_89.;
wr_a2f_ret_89.:
      DM(0x2e4530) = R15;               // dn
      R0 = DM(0x2e44bc);                // k
      R14 = DM(0x2e44e8);               // G
      F14 = F14 * F0;
      DM(0x2e4528) = R14;               // Gk
.GLOBAL wr_a2f_else_87.;
wr_a2f_else_87.:
      R0 = DM(0x2e44a4);                // mode
      R8 = 0x2e46f4;
      R2 = LSHIFT R0 BY 4;
      R8 = R8 + R2;
      I3 = R8;
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      R1 = DM(0, I2);
      R2 = DM(1, I2);
      R3 = DM(3, I2);
      R4 = DM(0x2e44e8);                // G
      R5 = DM(0x2e4538);                // t0
      R6 = DM(0x2e44bc);                // k
      R0 = DM(0x2e44ac);                // buf
      I0 = R0;
      R12 = 0x2e44e8;
      I2 = R12;
      R8 = 0x2e4548;
      I1 = R8;
      R11 = 0x10;
.GLOBAL wr_a2f_loop_90.;
wr_a2f_loop_90.:
      F9 = F2 * F5, F8 = DM(16, I2);
      F8 = F8 * F2, F0 = DM(0, I0);
      F8 = F1 - F8, F12 = DM(0, I1);
      F7 = F4 * F0;
      F8 = F8 * F5;
      F7 = F7 + F8, F8 = DM(18, I2);
      F7 = F7 * F8, F8 = DM(19, I2);
      F15 = F8 * F7;
      F15 = F15 - F9;
      F15 = MIN(F15, F12), F12 = DM(1, I1);
      F15 = MAX(F15, F12), F12 = DM(2, I1);
      F13 = F15 * F15;
      F14 = F12 * F13, F12 = DM(3, I1);
      F14 = F12 + F14;
      F13 = F12 + F13, F12 = DM(4, I1);
      F13 = F15 * F13;
      R15 = R12 - R14;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12, F12 = DM(5, I1);
      F15 = F13 * F15;
      F15 = F6 * F15;
      F7 = F0 + F15;
      F8 = F4 * F7;
      F10 = F1 * F5;
      F8 = F8 + F10;
      F10 = F4 * F8;
      F10 = F10 + F9, F9 = DM(0, I3);
      F13 = F8 + F8;
      F1 = F13 - F1;
      F13 = F10 + F10;
      F2 = F13 - F2;
      F13 = F10 - F3;
      F13 = F13 * F4;
      F8 = F8 - F10;
      F14 = F13 + F3;
      F8 = F8 + F8;
      F3 = F14 + F13, F13 = DM(1, I3);
      F9 = F9 * F7;
      F13 = F13 * F8;
      F9 = F9 - F13, F13 = DM(2, I3);
      F13 = F13 * F10;
      F9 = F9 - F13, F13 = DM(3, I3);
      F13 = F13 * F14;
      F9 = F9 + F13;
      F9 = MIN(F9, F12), F12 = DM(6, I1);
      F9 = MAX(F9, F12);
      DM(I0, M6) = F9;
      R11 = R11 - 1;
      IF NE JUMP 0x1710cf;                   // -> wr_a2f_loop_90.
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      DM(0, I2) = R1;
      DM(1, I2) = R2;
      DM(3, I2) = R3;
      JUMP 0x171151;                         // -> wr_a2f_fi_91.
.GLOBAL wr_a2f_else_86.;
wr_a2f_else_86.:
.GLOBAL wr_a2f_fi_91.;
wr_a2f_fi_91.:
.GLOBAL wr_a2f_fi_85.;
wr_a2f_fi_85.:
.GLOBAL wr_a2f_fi_76.;
wr_a2f_fi_76.:
.GLOBAL wr_a2f_fi_66.;
wr_a2f_fi_66.:
.GLOBAL wr_a2f_else_50.;
wr_a2f_else_50.:
      R0 = DM(0x2e4438);
      DM(0x2e4434) = R0;
      R0 = DM(0x2e443c);
      DM(0x2e4438) = R0;
      R8 = DM(0x2e44ac);
      R9 = 0x40;
      R8 = R8 + R9;
      DM(0x2e44ac) = R8;
      R0 = DM(0x2e4430);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2e4430) = R0;
      IF NE JUMP 0x170c22;                   // -> wr_a2f_ml_49.
      R8 = DM(0x2e4428);
      R9 = 0x10;
      R8 = R8 + R9;
      DM(0x2e4428) = R8;
      R0 = DM(0x2e442c);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2e442c) = R0;
      IF NE JUMP 0x170b3b;                   // -> wr_a2f_ml_38.
      R8 = DM(0x2e448c);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2e448c) = R8;
.GLOBAL wr_a2f_a2done_23.;
wr_a2f_a2done_23.:
.GLOBAL wr_a2f_fi_11.;
wr_a2f_fi_11.:
      R8 = DM(0x2e4400);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2e4400) = R8;
      R0 = DM(0x2e4404);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2e4404) = R0;
      IF NE JUMP 0x17081e;                   // -> wr_a2f_ml_1.
      RTS;                              // back to FASCIA's walk's tail (its sanitizer, then the shared tail)
.GLOBAL wr_a2f_sub_exp2.;
wr_a2f_sub_exp2.:
      R1 = -0x3d380000;                 // -100.0
      F0 = MAX(F0, F1);
      R1 = TRUNC F0;
      F2 = FLOAT R1;
      COMP(F2, F0);
      IF LE JUMP 0x1711ba;                   // -> wr_a2f_else_92.
      R1 = R1 - 1;
      R3 = 0x3f800000;                  // 1.0
      F2 = F2 - F3;
.GLOBAL wr_a2f_else_92.;
wr_a2f_else_92.:
      F2 = F0 - F2;
      R0 = 0x3af86540;                  // 0.0018951073288917542
      F0 = F0 * F2;
      R3 = 0x3c129325;                  // 0.00894621480256319
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3d64d0e6;                  // 0.055863283574581146
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3e75e776;                  // 0.24014076590538025
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3f317295;                  // 0.6931546330451965
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3f7ffffe;                  // 0.9999998807907104
      F0 = F0 + F3;
      R12 = 0x7f;
      R1 = R12 + R1;
      R1 = LSHIFT R1 BY 23;
      F0 = F0 * F1;
      JUMP (M14, I12);
.GLOBAL wr_a2f_sub_a2g.;
wr_a2f_sub_a2g.:
      R12 = 0x0;                        // 0.0
      F15 = MAX(F15, F12);
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R12 = 0x3d9215e5;                 // 0.07133082300424576
      F15 = F15 * F12;
      R14 = TRUNC F15;
      F13 = FLOAT R14;
      F15 = F15 - F13;
      R13 = 0x3af86540;                 // 0.0018951073288917542
      F13 = F13 * F15;
      R12 = 0x3c129325;                 // 0.00894621480256319
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3d64d0e6;                 // 0.055863283574581146
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3e75e776;                 // 0.24014076590538025
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3f317295;                 // 0.6931546330451965
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3f7ffffe;                 // 0.9999998807907104
      F13 = F13 + F12;
      R12 = 0x7f;
      R14 = R12 + R14;
      R14 = LSHIFT R14 BY 23;
      F13 = F13 * F14;
      R12 = 0x3a80adfd;                 // 0.0009817477548494935
      F13 = F13 * F12;
      R12 = 0x3f34f4ab;                 // 0.7068583369255066
      F13 = MIN(F13, F12);
      F14 = F13 * F13;
      R15 = 0x3c8a86cf;                 // 0.01690998487174511
      F15 = F15 * F14;
      R12 = 0x3c8a76de;                 // 0.016902383416891098
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3d6268bc;                 // 0.05527566373348236
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3e0861d0;                 // 0.13318562507629395
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3eaaab68;                 // 0.33333897590637207
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3f800000;                 // 1.0
      F15 = F15 + F12;
      F15 = F13 * F15;
      F14 = F15 * F15;
      F14 = F12 - F14;
      F15 = F15 + F15;
      R12 = 0x7ef311c7;
      R13 = R12 - R14;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F15 = F15 * F13;
      JUMP (M14, I12);
.GLOBAL wr_a2f_sub_a2rc.;
wr_a2f_sub_a2rc.:
      R12 = 0x7ef311c7;
      R14 = R12 - R15;
      F12 = F15 * F14;
      F12 = F14 * F12;
      F14 = F14 + F14;
      F14 = F14 - F12;
      F12 = F15 * F14;
      F12 = F14 * F12;
      F14 = F14 + F14;
      F14 = F14 - F12;
      F12 = F15 * F14;
      F12 = F14 * F12;
      F14 = F14 + F14;
      F14 = F14 - F12;
      F15 = PASS F14;
      JUMP (M14, I12);
.GLOBAL wr_a2f_sub_a2th.;
wr_a2f_sub_a2th.:
      R12 = 0x40400000;                 // 3.0
      F15 = MIN(F15, F12);
      R12 = -0x3fc00000;                // -3.0
      F15 = MAX(F15, F12);
      F13 = F15 * F15;
      R12 = 0x41100000;                 // 9.0
      F14 = F12 * F13;
      R12 = 0x41d80000;                 // 27.0
      F14 = F12 + F14;
      F13 = F12 + F13;
      F13 = F15 * F13;
      R12 = 0x7ef311c7;
      R15 = R12 - R14;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F15 = F13 * F15;
      JUMP (M14, I12);
.GLOBAL wr_a2f_sub_a2lad.;
wr_a2f_sub_a2lad.:
      R0 = DM(0x2e44a4);                // mode
      R8 = 0x2e462c;
      R2 = LSHIFT R0 BY 2;
      R8 = R8 + R2;
      R2 = LSHIFT R0 BY 4;
      R8 = R8 + R2;
      I3 = R8;
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      R1 = DM(0, I2);
      R2 = DM(1, I2);
      R3 = DM(2, I2);
      R4 = DM(3, I2);
      R5 = DM(0x2e44e8);                // G
      R6 = DM(0x2e44ec);                // H
      R7 = DM(0x2e44bc);                // k
      R0 = DM(0x2e44ac);                // buf
      I0 = R0;
      R12 = 0x2e44e8;
      I2 = R12;
      R8 = 0x2e4548;
      I1 = R8;
      R10 = DM(0x2e44f4);               // ota
      R10 = PASS R10;
      IF EQ JUMP 0x171374;                   // -> wr_a2f_else_93.
      R11 = 0x10;
.GLOBAL wr_a2f_loop_94.;
wr_a2f_loop_94.:
      F0 = DM(0, I0);
      F8 = DM(-2, I2);
      F0 = F0 * F8, F10 = DM(-1, I2);
      F8 = F5 * F1, F12 = DM(0, I1);
      F8 = F8 + F2;
      F8 = F5 * F8;
      F8 = F8 + F3;
      F8 = F5 * F8;
      F8 = F8 + F4;
      F8 = F6 * F8;
      F9 = F7 * F8;
      F9 = F0 - F9;
      F9 = F9 * F10, F10 = DM(2, I2);
      F15 = F10 * F9;
      F15 = F15 + F8;
      F15 = MIN(F15, F12), F12 = DM(1, I1);
      F15 = MAX(F15, F12), F12 = DM(2, I1);
      F13 = F15 * F15;
      F14 = F12 * F13, F12 = DM(3, I1);
      F14 = F12 + F14;
      F13 = F12 + F13, F12 = DM(4, I1);
      F13 = F15 * F13;
      R15 = R12 - R14;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12, F12 = DM(1, I3);
      F15 = F13 * F15;
      F15 = F7 * F15;
      F15 = F0 - F15;
      F9 = F15 - F1;
      F9 = F9 * F5;
      F8 = F9 + F1;
      F1 = F8 + F9;
      F9 = F8 - F2;
      F9 = F9 * F5;
      F13 = F9 + F2;
      F2 = F13 + F9;
      F9 = F13 - F3;
      F9 = F9 * F5;
      F14 = F9 + F3;
      F3 = F14 + F9;
      F9 = F14 - F4;
      F9 = F9 * F5;
      F10 = F9 + F4;
      F4 = F10 + F9, F9 = DM(0, I3);
      F9 = F9 * F15;
      F12 = F12 * F8;
      F9 = F9 + F12, F12 = DM(2, I3);
      F12 = F12 * F13;
      F9 = F9 + F12, F12 = DM(3, I3);
      F12 = F12 * F14;
      F9 = F9 + F12, F12 = DM(4, I3);
      F12 = F12 * F10;
      F9 = F9 + F12, F12 = DM(5, I1);
      F9 = MIN(F9, F12), F12 = DM(6, I1);
      F9 = MAX(F9, F12);
      DM(I0, M6) = F9;
      R11 = R11 - 1;
      IF NE JUMP 0x1712ee;                   // -> wr_a2f_loop_94.
      JUMP 0x1713f2;                         // -> wr_a2f_fi_95.
.GLOBAL wr_a2f_else_93.;
wr_a2f_else_93.:
      R11 = 0x10;
.GLOBAL wr_a2f_loop_96.;
wr_a2f_loop_96.:
      F0 = DM(0, I0);
      F8 = DM(-2, I2);
      F0 = F0 * F8, F10 = DM(-1, I2);
      F8 = F5 * F1, F12 = DM(0, I1);
      F8 = F8 + F2;
      F8 = F5 * F8;
      F8 = F8 + F3;
      F8 = F5 * F8;
      F8 = F8 + F4;
      F8 = F6 * F8;
      F9 = F7 * F8;
      F9 = F0 - F9;
      F9 = F9 * F10;
      F15 = PASS F9;
      F15 = MIN(F15, F12), F12 = DM(1, I1);
      F15 = MAX(F15, F12), F12 = DM(2, I1);
      F13 = F15 * F15;
      F14 = F12 * F13, F12 = DM(3, I1);
      F14 = F12 + F14;
      F13 = F12 + F13, F12 = DM(4, I1);
      F13 = F15 * F13;
      R15 = R12 - R14;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12;
      F12 = F14 * F15;
      F12 = F15 * F12;
      F15 = F15 + F15;
      F15 = F15 - F12, F12 = DM(1, I3);
      F15 = F13 * F15;
      F9 = F15 - F1;
      F9 = F9 * F5;
      F8 = F9 + F1;
      F1 = F8 + F9;
      F9 = F8 - F2;
      F9 = F9 * F5;
      F13 = F9 + F2;
      F2 = F13 + F9;
      F9 = F13 - F3;
      F9 = F9 * F5;
      F14 = F9 + F3;
      F3 = F14 + F9;
      F9 = F14 - F4;
      F9 = F9 * F5;
      F10 = F9 + F4;
      F4 = F10 + F9, F9 = DM(0, I3);
      F9 = F9 * F15;
      F12 = F12 * F8;
      F9 = F9 + F12, F12 = DM(2, I3);
      F12 = F12 * F13;
      F9 = F9 + F12, F12 = DM(3, I3);
      F12 = F12 * F14;
      F9 = F9 + F12, F12 = DM(4, I3);
      F12 = F12 * F10;
      F9 = F9 + F12, F12 = DM(5, I1);
      F9 = MIN(F9, F12), F12 = DM(6, I1);
      F9 = MAX(F9, F12);
      DM(I0, M6) = F9;
      R11 = R11 - 1;
      IF NE JUMP 0x171376;                   // -> wr_a2f_loop_96.
.GLOBAL wr_a2f_fi_95.;
wr_a2f_fi_95.:
      R0 = DM(0x2e44b0);                // zp
      I2 = R0;
      DM(0, I2) = R1;
      DM(1, I2) = R2;
      DM(2, I2) = R3;
      DM(3, I2) = R4;
      JUMP (M14, I12);
.wr_a2f..end:
      .type wr_a2f.,STT_FUNC;
