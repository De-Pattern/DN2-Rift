# v0.47: the release review's items (qa/v0.47, REVIEW-v0.47.md at 7862cc8e)

| item | decision | what, or why not |
|---|---|---|
| F-B1 closing the RECORDER at ASSIGN dropped the take; SAVED n for an empty slot | taken | the fate is ASSIGN's own answer (`smp_rec_fate`): only NO, or YES with no track, drops; any other way out keeps it (moved out of the area); the box says ON +DRIVE for a dropped take |
| F-B2 "played" read from the kit in view, once; no kit read as "none" | taken | the kit is no longer read: the answer is set at ASSIGN, so a pattern change or no kit cannot drop a take |
| F-B3 saved cymbals over RING 96 change, and cost more | taken (notes) | the announcement and the manual say it (RING 96 for the old sound); the cost is LAYER_EXPECT's, measured |
| F-B4 the plunk does not follow the note | taken | pitch 330 Hz x 2^((TUNE-64)/24 + note semitones/12), PITCH FIXED none; model and program bit for bit (notes 48/60/72: 165/330/660 Hz) |
| F-B5 CHORUS's rule silences chains, not only loops | taken (notes), the mask deferred (v0.48) | the announcement and manual say a CHORUS-into-CHORUS chain is silent now (route them instead); the ColdFire's cycle mask (chains kept) is v0.48's, with its runner case |
| F-C1 a move shows as LOADING TO PROJECT | taken | `smp_lib_pending` leaves a move out |
| F-C2 the move queue survives a project switch | taken | `smp_pl_quiesce` stops a move and empties the queue |
| F-C3 kept in the area with no word | taken (notes) | the manual and the Known list say which takes stay (left at TRIM/NAME, +Drive refused, no room) |
| F-C4 TAKEN-v0.46 lacked Part 2's rows; the ledger's JUNCTION rows | taken | rows added to TAKEN-v0.46.md; the ledger rows come with qa/v0.47's commit (not merged: copied by hand at publish) |
| O1 the plunk's later blocks (+6,225 steps after the plunk has died) | deferred (v0.48) | with the JUNCTION kernel and v0.46's O1; to be measured, bit for bit |
| what the gate does not exercise (ASSIGN by keys, a pattern change, a power cut mid-move, no room, a voice on the moving take) | partly | ASSIGN's answer now decides (the pattern change is gone as a case); a power cut mid-move and no-room are v0.48's link16 cases; a voice sounding the take while it moves keeps its old address until the DSP's entry changes (the frames there are only overwritten by a later take: noted for v0.48) |
