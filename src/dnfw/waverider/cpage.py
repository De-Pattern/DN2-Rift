"""Compile Waverider's C page renderer (`csrc/waverider/page.c`) for `coldfire.compose`.

One subject: the generated header and the source in, the linked bytes out. The
header (`wr_gen.h`: the control table and the wave spans) is written beside a
temporary copy of nothing else; `page.c` is compiled from the repository.

Only `scripts/gen_waverider_code.py` (and the test that replays it) need this and the
m68k GCC it drives; applying the mod reads the committed bytes.
"""

from __future__ import annotations

import pathlib
import tempfile

from ..patch import cbuild

SOURCE = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "page.c"
ENTRY = "wr_page_draw"
POLL = "wr_poll"                        # the UI loop's redraw test (coldfire.POLL_SITE)
OVERLAY = "wr_cell"                     # after each stock cell widget: parameter slides' marks
# v0.14: the sample link (csrc/sampler), linked into the same chunk
LINK_SOURCES = [SOURCE.parents[1] / "sampler" / "link.c", SOURCE.parents[1] / "sampler" / "hooks.S",
                SOURCE.parents[1] / "sampler" / "smp_page.c", SOURCE.parents[1] / "sampler" / "rec.c",
                SOURCE.parents[1] / "sampler" / "fmt.c", SOURCE.parent / "md_page.c",
                SOURCE.parents[1] / "sampler" / "slice.c",
                SOURCE.parents[1] / "sampler" / "lib.c",
                SOURCE.parents[1] / "sampler" / "pools.c",          # v0.38: per-project pools
                SOURCE.parents[1] / "sampler" / "erase.c",          # v0.39: ERASE MOD DATA
                SOURCE.parents[1] / "sampler" / "eraseall.c",       # Multitone: ERASE ALL MOD DATA (Wishes' file)
                SOURCE.parents[1] / "multitone" / "guestrx.c",      # Multitone: the guest receiver, 7D 03 (the Multitone kit's)
                SOURCE.parents[1] / "multitone" / "msg.c",          # ... its panel-quiet before a reset (RESTART; the kit's)
                SOURCE.parents[1] / "mtdata" / "svstub.c",          # ... Multitone's services: the limits (MT_SV_LIMITS)
                SOURCE.parents[1] / "mtdata" / "svstub.S",          # ... (MT_SV_OWN: no forwarders)
                SOURCE.parents[1] / "mtdata" / "sidecar.c",         # ... SIDECAR (16): RIFT's own copy (MT_SV_OWN)
                SOURCE.parents[1] / "sampler" / "rectrig.c",        # v0.41: REC trigs, buffers, QREC/QPLAY
                SOURCE.parents[1] / "sampler" / "lig.c",            # RIFT v0.12: LIGATURE's PATCH screen
                SOURCE.parents[1] / "sampler" / "tune.c",           # v0.61: microtuning
                SOURCE.parents[1] / "jump" / "jump.c", SOURCE.parents[1] / "jump" / "hooks.S",   # DIRECT JUMP
                SOURCE.parents[1] / "slides" / "slide.c", SOURCE.parents[1] / "slides" / "hooks.S",   # parameter slides
                SOURCE.parent / "route.c", SOURCE.parent / "route_hooks.S",   # RIFT v0.44: ROUTE AUDIO TO (kittito's)
                SOURCE.parents[1] / "sampler" / "mtguest.c",     # Multitone: the healthy report (a guest with a kernel)
                # Multitone (2026-12-10): the data rule 5.2 / 5.3 and the +Drive stamps, csrc/mtdata (the kit's)
                SOURCE.parents[1] / "mtdata" / "record.c", SOURCE.parents[1] / "mtdata" / "stamp.c",
                SOURCE.parents[1] / "mtdata" / "boot.c", SOURCE.parents[1] / "mtdata" / "boot112.c",
                SOURCE.parents[1] / "mtdata" / "boot112.S", SOURCE.parents[1] / "mtdata" / "slotchk.c",
                SOURCE.parents[1] / "mtdata" / "slotchk112.c", SOURCE.parents[1] / "mtdata" / "slotchk112.S",
                SOURCE.parents[1] / "sampler" / "mtrift.c",      # ... RIFT's side: its identity, USES, the counts
                SOURCE.parents[1] / "sampler" / "mtlate.S",      # ... the power-on check, at the eMMC-ready point
                SOURCE.parent / "wquest.c",                        # ... the question on a quiet main page
                # Multitone (2026-12-10, the User: "the whole record carrier"): Wishes' csrc/wishes, RIFT's section 4
                SOURCE.parents[1] / "wishes" / "table.c", SOURCE.parents[1] / "wishes" / "tlv.c",
                SOURCE.parents[1] / "wishes" / "store.c", SOURCE.parents[1] / "wishes" / "hooks.S",
                SOURCE.parents[1] / "wishes" / "item.c", SOURCE.parents[1] / "wishes" / "items.S",
                SOURCE.parents[1] / "wishes" / "stampw.c", SOURCE.parents[1] / "wishes" / "bootw.c",
                # Multitone (2026-12-10, the User: "add to our rift fork the stuff you need to be able to debug it"):
                # Wishes' test channel (csrc/devtest, the kit's files; docs/guides/tools/remote-ui.md there)
                SOURCE.parents[1] / "devtest" / "devtest.c", SOURCE.parents[1] / "devtest" / "whitelist.c",
                SOURCE.parents[1] / "devtest" / "prof.c", SOURCE.parents[1] / "devtest" / "prof.S",   # the CPU profiler
                SOURCE.parents[1] / "devtest" / "monitor.c", SOURCE.parents[1] / "devtest" / "dumps.c",   # the debug monitor
                SOURCE.parents[1] / "devtest" / "fault.c", SOURCE.parents[1] / "devtest" / "fault.S",   # the fault record
                SOURCE.parents[1] / "devtest" / "glass.S",       # the glass inverted while armed
                SOURCE.parents[1] / "devtest" / "rift.c"]        # ... what it takes from Wishes, as RIFT has it
LINK_ENTRIES = ["smp_rx_hook", "kb_rec_hook", "smp_hi", "smp_walk", "smp_booted", "smp_key", "smp_cmds", "smp_quant_hook", "smp_tdm_hook", "smp_tdm_sent", "smp_tdm_heard", "smp_retries", "smp_saved", "smp_boot", "smp_save_recording", "smp_save_mark", "smp_load", "smp_lstate", "smp_ui_pop", "wr_screen", "lg_force", "bus_mask", "bus_toggle", "bus_stored", "rec_combo", "wr_lfo_mask", "rec_overlay", "rec_src", "rec_dest", "smp_ram", "rec_phase", "trim_slot", "trim_n", "trim_s", "trim_e", "nm_cur", "nm_text", "slc_state", "slc_page_seen", "smp_analyse", "smp_analysis", "smp_onsets", "smp_slices_set", "smp_slices_get", "slc_keynotes", "slc_fold_c", "slc_fold_keys", "smp_slice_n", "slc_nfr", "slc_sl", "slc_ns", "slc_cur", "slc_grid_n", "smp_pos", "smp_pos_at", "smp_periods", "smp_mod_apply", "smp_dir_ok", "smp_meta_ok", "smp_lst_open", "smp_fb_open", "smp_fb_folder", "smp_fb_cur", "rec_pv_on", "smp_func_held", "smp_question_up", "sn_opens", "sn_results", "sn_up", "smp_machine_commit", "smp_fb_store", "smp_lib_refresh", "smp_lib_pending", "smp_lp_queued", "smp_lib_load", "smp_lib_slot_of", "smp_lib_preview", "smp_lib_preview_stop", "smp_fb_rowtext", "smp_mq_off", "smp_fb_mcur", "smp_lp_done", "smp_lp_full", "smp_lib_state", "smp_lib_writes", "smp_held_lo", "smp_held_hi", "smp_knob_d", "smp_knob_at", "smp_knob_code", "smp_dsp_load", "smp_load_peak", "smp_load_seen", "smp_load_at", "rec_state", "rec_heard", "slc_kb_c", "slc_alloc_n", "smp_tables", "smp_pv_state", "trim_zoom", "trim_head_x", "sl_ui_table_now", "smp_push_slot", "sl_rec_knob", "sl_rec_held", "sl_rec_table", "rec_view", "rec_rlen", "rec_link", "rec_room", "as_done", "rec_saved_slot", "rec_rstrt", "rec_thres", "rec_src", "rec_chan", "sl_rec_page", "smp_rec_place", "smp_slot_empty", "smp_pl_dirp", "rec_combo", "rec_overlay", "rt_on", "rt_play", "rt_rplace", "rt_rbytes", "rt_pend", "rt_cur", "rt_manual", "rt_qrec", "rt_qplay", "rt_pos", "rt_steps", "rt_nx_place", "rt_nx_room", "rt_nx_need", "rt_w", "rt_gen", "q_gen", "q_fire", "q_cancel", "rt_fired", "rt_refused", "rt_swaps", "rt_qfired", "rt_why", "rt_trig", "rt_cur_end", "rt_bounce_samp", "rt_is_bounce", "rt_buf_of", "rt_trig_get", "rt_trig_toggle", "rt_rearm", "rt_count", "rt_take_handover", "rt_regions", "rt_rsteps", "rt_last_step", "rt_used", "rt_fired_at", "rt_fired_trk", "rt_why_trk", "rt_last_key", "bn_page", "bn_yes_at", "bn_active", "bn_led_walk", "bn_led_poll", "bn_led_claims", "bn_open", "bn_save", "bn_pages", "bn_said_at", "bn_said_n", "bn_nothing_at", "rt_frame", "rt_poll", "rt_cut", "smp_rt_sent", "rec_rt_take", "rt_q_set", "rt_q_waiting", "rt_knob", "rt_state", "rt_arm", "rt_req", "bn_sub", "rt_flex_req", "rt_req_waiting", "rt_buf_value", "rt_buf_code", "rt_samp_buf", "smp_samp_direct", "rec_gain", "sl_knob_push", "rt_clear", "bn_clear_ask", "bn_cleared", "bn_cleared_at", "fx_get", "fx_set", "fx_valid", "ms_frame", "fsc_clear_hook", "fsc_cleared", "ms_mask", "ms_frames", "ms_playing_mask", "ms_play_force", "rt_mute_knob", "bn_mute", "rec_peak", "rec_mon", "rec_sent_chan", "tn_retune", "tn_poll", "tn_pop", "tn_draw", "tn_kb_draw", "tn_kb_up", "tn_visible", "tn_set", "tn_offset", "tn_publish", "tn_cur", "tn_root", "tn_mask", "tn_ui", "tn_user", "tn_snap", "tn_sel", "tn_frames", "tn_writes", "tn_reads", "tn_bad", "tn_owner", "tn_opens", "tn_note", "tn_from", "slc_view0", "slc_fv_n", "slc_fv_lo", "slc_fv_hi", "slc_fine_views", "slc_live_sends", "slc_grid_jumps", "smp_save_keep", "kh_on", "kh_close", "kh_set", "slc_follows", "slc_snaps", "smp_fine_reads", "smp_frames_read",
                # DIRECT JUMP (csrc/jump, docs/jump.md)
                "jmp_cue", "jmp_tick", "jmp_arm", "jmp_switch", "jmp_tracks", "jmp_key", "jmp_poll",
                "jmp_on", "jmp_armed", "jmp_pending", "jmp_count", "jmp_last", "jmp_loaded", "jmp_dirty",
                "jmp_reads", "jmp_writes", "jmp_to", "jmp_from", "jmp_guard", "jmp_clip", "jmp_clip_unit", "tn_drive_own", "tn_touch", "ms_movd", "ms_movd_sends", "smp_set_row", "smp_clip_sets", "smp_sets_asked", "smp_sets_due", "smp_sets_sent", "smp_guard_sets",  # RIFT v0.31: RIFT SETTINGS
                # v0.38: per-project pools (pools.c, hooks.S)
                "smp_pj_begin_hook", "smp_pj_loaded_hook", "smp_pj_end_hook", "smp_pj_new_hook", "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_slot", "smp_pj_newslot", "smp_pj_last", "smp_blank_req", "smp_blank_sent", "smp_pl_on", "smp_pl_owner", "smp_pl_state", "smp_pl_writes", "smp_pl_switches", "smp_pl_lists_written", "smp_pl_events", "smp_pl_src", "smp_pl_boot_case", "smp_pl_gen", "smp_pl_skipped", "smp_pl_mismatch", "smp_discard", "smp_rename",
                 # v0.38: the count to the DSP after a live add (link.c K_HEAD)
                 "smp_heads", "smp_head_due", "smp_head_min", "smp_count_cover",
                 # v0.39: ERASE MOD DATA (erase.c)
                 "smp_er_lock", "smp_er_req", "smp_er_state", "smp_er_err", "smp_er_sector", "smp_er_value",
                 "smp_er_done", "smp_er_total", "smp_er_trims", "smp_er_reads", "smp_er_checks", "smp_er_nchecks",
                 "smp_er_job", "smp_er_start", "smp_er_poll", "smp_fb_menu",
                 "smp_er_retries", "smp_er_waits", "smp_er_resume",   # v0.41
                 "smp_er_mode", "smp_er_slot", "smp_er_start_mode", "smp_er_all_n", "smp_er_forget", "smp_er_booted",   # Multitone: eraseall.c
                 "smp_er_req_slot", "smp_er_pick", "smp_er_fw",
                 "set_remote", "rset_writes", "rset_reads",   # Multitone: REMOTE CONTROL (jump.c, RSET)
                 # v0.40: the slice menus' wait, LINKED points, the playhead's redraw (gate: slice, samplist)
                 "slc_pop", "slc_poll", "slc_stock_asked", "slc_fails", "slc_linked", "smp_norm_state",
                 "smp_pl_quiesce", "smp_analysis_slot", "smp_slot_frames", "wr_draws", "smp_pos_in", "smp_playhead",
                 # v0.40: folders inside folders (lib.c, smp_page.c)
                 "smp_lib_fpar", "smp_fb_titletext", "smp_fb_delete",
                 # RIFT v0.12: LIGATURE's PATCH screen (lig.c)
                 "lig_state", "lig_blk", "lig_cur", "lig_edits", "lig_saves", "lig_loads", "lig_seeds", "lig_seen_draw", "lig_word", "lig_pop", "lig_poll", "lig_draw", "lig_visible", "lig_wbytes", "lig_track_slot", "smp_wire_sent", "smp_wire_push", "smp_pl_wire_changed", "smp_lig_draw",
                 "fsc_q_off"]                                        # v0.45: FASCIA's defaults (rec.c, fmt.c)
# parameter slides (csrc/slides, dnfw.slides): the hooks and the state the checks read
SLIDE_ENTRIES = ["sl_ui_table", "sl_cell", "sl_knob", "sl_screen", "sl_page_up", "sl_page_seen", "sl_pre_hook", "sl_pre", "sl_apply", "sl_smooth", "sl_build", "sl_clear", "sl_load", "sl_save",
                 "sl_lock_get", "sl_lock_set", "sl_v", "sl_cap", "sl_started", "sl_nxt_last", "sl_ticks"]
LINK_ENTRIES = LINK_ENTRIES + SLIDE_ENTRIES
# RIFT v0.44: ROUTE AUDIO TO (route.c, route_hooks.S; kittito's, renamed ro_*): the hooks and the state the checks read
ROUTE_ENTRIES = ["ro_menu_first", "ro_ctor", "ro_draw", "ro_key", "ro_leds", "ro_leds_thunk", "ro_name_fn", "ro_open",
                 "ro_menu_add", "ro_mask", "ro_words", "ro_cur", "ro_gen", "ro_view", "ro_held", "ro_refused",
                 "ro_toggles", "ro_solves", "ro_targets", "ro_load", "ro_said", "ro_watch", "ro_noted", "tn_touch", "smp_ro_sends"]
LINK_ENTRIES = LINK_ENTRIES + ROUTE_ENTRIES
LINK_ENTRIES = LINK_ENTRIES + ["mtg_state", "mtg_calls"]   # the MTFW descriptor is wish_mt_desc (csrc/wishes/stampw.c): one per build
MT112_ENTRIES = ["mt112_boot", "mt112_poll", "mt112_slot_written", "mt112_mram_store", "mt112_next", "mt112_slot_tail",
                 "mt112_armed", "mt112_state", "mt112_asked", "mt112_mram_d0", "mt112_verdict", "mt112_bank", "mt112_unsaved",
                 "mt112_mram_held", "mt112_next_held", "mt112_loads", "mt112_ws_writes", "mt112_slot_writes",
                 "mt112_fails", "mt112_ws_last", "wr_quest_poll", "wr_q_idle", "wr_q_dirty", "wr_q_late",
                 "mt_slotchk_load_hook", "mt_ro_wp_hook", "mt_slotchk_poll", "mt_ro_bits", "mt_sc_state", "mt_sc_slot",
                 "mt_sc_why", "mt_sc_checks", "mt_sc_asks", "mt_sc_yes", "mt_sc_no", "mt_sc_loads", "mt_sc_skips",
                 "mt_ro_refusals", "rift_late", "mt_sc_line"]   # Multitone (2026-12-10): csrc/mtdata, wquest.c, the late-boot hook
LINK_ENTRIES = LINK_ENTRIES + MT112_ENTRIES   # Multitone: the MTFW descriptor (csrc/wishes/stampw.c)
# Multitone (2026-12-10): the record carrier (csrc/wishes; dnfw.waverider.carrier makes its edits)
from . import carrier as _carrier                 # noqa: E402
WISH_ENTRIES = list(_carrier.EXPORTS) + [s for _a, s, _o, _w in _carrier.ITEM_SITES]
LINK_ENTRIES = LINK_ENTRIES + WISH_ENTRIES
# Multitone (2026-12-10): the test channel (csrc/devtest), Wishes' DEVTEST_ENTRIES without USB CONFIG's
DEVTEST_ENTRIES = ["dt_rx", "dt_poll", "dt_sw", "prof_isr", "prof_audio", "dt_fault_hook", "dt_glass", "dt_present", "dt_inv",
                   "prof_mine"]
LINK_ENTRIES = LINK_ENTRIES + DEVTEST_ENTRIES


def available() -> bool:
    return cbuild.available()


def compile_page(header: str, *, base: int) -> tuple[bytes, dict[str, int], int]:
    """-> (image, symbols, bss) of page.c linked at BASE, with HEADER as wr_gen.h."""
    with tempfile.TemporaryDirectory(prefix="wr_gen_", dir=SOURCE.parent) as tmp:
        (pathlib.Path(tmp) / "wr_gen.h").write_bytes(header.encode())
        from ..sampler import machines as SM
        from . import dsp
        defines = {"SMP_MIRROR": hex(SM.MIRROR), "SMP_MIRROR_BYTES": hex(SM.MIRROR_BYTES),
                   "SMP_POOL_DDR": hex(dsp.SMP_POOL_DDR), "LINK_SEED": hex(SM.LINK_SEED),
                   "POOL_MAGIC": hex(SM.POOL_MAGIC) + "u", "NAMES_OFFSET": SM.NAMES_OFFSET,
                   "NAME_BYTES": SM.NAME_BYTES, "DATA_OFFSET": hex(SM.DATA_OFFSET),
                   "POOL_SLOTS": SM.POOL_SLOTS}
        # RIFT: no MD/MnM tables chunk at TABLE_LOAD, so the sample link never reads it
        # (link.c tbl_bytes; ERASE MOD DATA faulted there)
        from ..perc import program as _pp
        defines["WR_NO_TABLES"] = 0              # RIFT v0.16: its own tables chunk (ORGAN, THOLET, SMEAR)
        from ..route import program as _rp       # RIFT v0.44: the route record (route.c, link.c)
        defines.update({"RO_WORDS": _rp.WORDS, "RO_MAGIC": hex(_rp.MAGIC) + "u",
                        "RO_OFFSET": hex(_rp.RECORD_OFFSET) + "u", "RO_STOP": _rp.STOP,
                        # RIFT v0.44 (R-B1): the FX machines a route reaches (the sound's machine byte is the DSP's type)
                        "RO_FX_A": __import__("dnfw.contact.machines", fromlist=["x"]).TYPE,
                        "RO_FX_B": __import__("dnfw.chorus.machines", fromlist=["x"]).TYPE})
        from . import pages as _PG_PROF
        from ..multitone import mtfw as _mtfw     # Multitone: what this build is (csrc/wishes/stampw.c)
        defines["MT_FW_DESC"] = _mtfw.c_initializer(_mtfw.descriptor())
        defines["MT_ERASE_ALL"] = _mtfw.erase_all_initializer()   # ERASE ALL MOD DATA's spans (eraseall.c)
        defines["ER_X_BULK(j)"] = "((j) == 6 || (j) == 8)"      # erase.c's bulk jobs: the pool's frames, the library's
        defines["MT_RX_NUMBER"] = "4u"                  # guestrx.c: INFO's registry number (line 4, RIFT)
        defines["MT_RX_NO_PAUSE"] = 1                   # ... no install pause box
        defines["MT_RX_NO_HEALTHY"] = 1                 # ... RIFT's healthy report is mtguest.c's
        defines["MT_SV_OWN"] = 1                        # ... SIDECAR from RIFT's own sidecar.c: works without stage 1
        defines["PROF_RAM"] = hex(_PG_PROF.PROF_RAM)    # Multitone (2026-12-10): the profiler's state and ring, the fault record,
        defines["PROF_BYTES"] = hex(_PG_PROF.PROF_BYTES)  # the monitor's RAM (csrc/devtest; Wishes' place: pages.PROF_RAM)
        defines["MBX_ON"] = "0u"                       # ... no DSP peek in RIFT (monitor.c: status 2)
        # Multitone (2026-12-10): boot112.c's +Drive buffer; 2026-12-12: outside the image (pages.MT112_SEC), as Wishes'
        # own MT112_DMA is a fixed free 512 B: stock's DMA fills it (dn2-wishes' RAM guard)
        defines["MT112_DMA"] = hex(_PG_PROF.MT112_SEC) + "u"
        # Multitone (2026-12-10): the record carrier (csrc/wishes/wish.h, hooks.S, store.c), RIFT's section 4
        from . import pages as _PG
        from . import coldfire as _cf
        defines["WISH_AREA"] = hex(_PG.WISH_RAM) + "u"
        defines["MTG_SEC"] = hex(_PG.MTG_SEC) + "u"     # (2026-12-12) mtguest.c's +Drive sector, outside the image
        for name, va in _PG.DMA_SEC.items():       # (2026-12-12) the other +Drive sectors stock's DMA fills, outside the image
            defines["WR_SEC_" + name] = hex(va) + "u"
        defines["WR_LOAD_BOUND"] = _cf.TYPES_LAST + 2   # the stored-sound LOAD's bound, replayed by wish_load_displaced
        defines["WISH_SEC_OWN"] = "4u"                  # registry line 4: RIFT's section of a shared record
        defines["WISH_NO_MATRIX"] = 1                    # no matrix, no converted DEPs (table.c)
        defines["WISH_NO_GUESTBAR"] = 1                  # no guest boot bar (item.c)
        defines["WISH_DM_OK()"] = 1                      # no +Drive moves on RIFT (store.c)
        defines["WISH_PJ_WRITES"] = "({ extern volatile unsigned int mt112_slot_writes; mt112_slot_writes; })"
        defines["WR_RIFT"] = int(_pp.RIFT)       # RIFT v0.17: md_page.c, the Machinedrum's and Monomachine's pages, left out
        _ = _pp
        from ..ligature import wire as _lw          # RIFT v0.12: LIGATURE's wirings (link.c, pools.c)
        for name in ("WSLOTS", "WHDR", "WWORDS", "WTABLE_WORDS"):
            defines["LIG_" + name] = int(getattr(_lw, name))
        for name in ("POOL_BYTES", "REC_OFFSET", "REC_END", "RAM_PROVEN", "SLICE_AREA", "TABLE_AREA", "WIRE_AREA", "WIRE_BYTES", "SETS_AREA", "SETS_MAGIC", "TABLE_ROOM", "TABLE_READY", "TABLE_MAGIC", "TABLE_LOAD", "CMD_OFFSET", "STATUS_MAGIC", "TDM_TAG",
                     "RX_MAGIC", "TX_MAGIC", "POS_MAGIC", "POS_NONE", "POS_ONE", "META_PTR", "META_PTR_MAGIC", "META_MAGIC", "META_FOLDERS",
                     "META_FOLDER_BYTES", "META_SLOT_BYTES", "META_NAME_BYTES", "META_BYTES", "LIBID_OFFSET"):      # v0.16; v0.25 POS
            defines[name] = hex(getattr(SM, name)) + "u"
        for name in ("REC_FIRST", "REC_SLOTS", "REC_SLOT_SHIFT", "CMD_SEND", "CMD_VERIFY", "CMD_PROBE", "CMD_PREVIEW", "CMD_SCAN",
                     "RX_WORDS", "TX_WORDS", "CMD_WORDS",
                     "BUF_N", "BUF_HALVES", "BUF_ENTRY", "BUF_DIR", "BUF_SLOT0", "BOUNCE_TYPE", "SMEAR_TYPE"):   # v0.44 BOUNCE; Multitone: SMEAR (35)
            defines[name] = int(getattr(SM, name))
        import os
        if os.environ.get("DNFW_SMP_STORE_TEST"):
            # an emulator-only build: the +Drive region inside the emulator's 15 MB device
            # (never shipped: scripts/gen_waverider_code.py refuses to write it)
            sector, floor = os.environ["DNFW_SMP_STORE_TEST"].split(",")
            defines.update({"STORE_SECTOR": sector + "u", "STORE_FLOOR": floor + "u"})
        linked = cbuild.build([SOURCE, *LINK_SOURCES], base=base,
                              entries=[ENTRY, POLL, OVERLAY, *LINK_ENTRIES],
                              include=[pathlib.Path(tmp)], defines=defines)
    # libgcc's 64-bit helpers use instructions the ColdFire lacks (an illegal-instruction
    # exception on the instrument, found in the emulator in v0.16): none may be linked
    wide = sorted(n for n in linked.symbols if n.endswith("di3") or n.endswith("di4"))
    if wide:
        raise RuntimeError(f"the page renderer links libgcc's 64-bit helpers {wide}: use 32-bit arithmetic")
    return linked.image, linked.symbols, linked.bss
