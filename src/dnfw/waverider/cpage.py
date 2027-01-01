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
                SOURCE.parents[1] / "sampler" / "rectrig.c",        # v0.41: REC trigs, buffers, QREC/QPLAY
                SOURCE.parents[1] / "sampler" / "lig.c",            # RIFT v0.12: LIGATURE's PATCH screen
                SOURCE.parents[1] / "sampler" / "heal.c",           # 2026-12-25: stock machines' values back in range after a load
                SOURCE.parents[1] / "sampler" / "tune.c",           # v0.61: microtuning
                SOURCE.parents[1] / "jump" / "jump.c", SOURCE.parents[1] / "jump" / "hooks.S",   # DIRECT JUMP
                SOURCE.parents[1] / "slides" / "slide.c", SOURCE.parents[1] / "slides" / "hooks.S",   # parameter slides
                SOURCE.parent / "route.c", SOURCE.parent / "route_hooks.S",
                SOURCE.parents[1] / "usbmulti" / "um.c", SOURCE.parents[1] / "usbmulti" / "um_stubs.S"]   # RIFT v0.44: ROUTE AUDIO TO (kittito's)
LINK_ENTRIES = ["smp_rx_hook", "kb_rec_hook", "smp_hi", "smp_walk", "smp_booted", "smp_drop_on", "smp_order_live", "smp_dropped", "heal_on", "heal_fixed", "heal_next", "smp_key", "smp_cmds", "smp_quant_hook", "smp_ca_sum", "smp_tdm_hook", "smp_tdm_sent", "smp_tdm_heard", "smp_retries", "smp_saved", "smp_boot", "smp_save_recording", "smp_save_mark", "smp_load", "smp_lstate", "smp_ui_pop", "wr_screen", "lg_force", "bus_mask", "bus_toggle", "bus_stored", "rec_combo", "wr_lfo_mask", "rec_overlay", "rec_src", "rec_dest", "smp_ram", "rec_phase", "trim_slot", "trim_n", "trim_s", "trim_e", "nm_cur", "nm_text", "slc_state", "slc_page_seen", "smp_analyse", "smp_analysis", "smp_onsets", "smp_slices_set", "smp_slices_get", "slc_keynotes", "slc_fold_c", "slc_fold_keys", "smp_slice_n", "slc_nfr", "slc_sl", "slc_ns", "slc_cur", "slc_grid_n", "smp_pos", "smp_pos_at", "smp_periods", "smp_mod_apply", "smp_dir_ok", "smp_meta_ok", "smp_lst_open", "smp_fb_open", "smp_fb_folder", "smp_fb_cur", "rec_pv_on", "smp_func_held", "smp_question_up", "sn_opens", "sn_results", "sn_up", "smp_machine_commit", "smp_fb_store", "smp_lib_refresh", "smp_lib_pending", "smp_lp_queued", "smp_lib_load", "smp_lib_slot_of", "smp_lib_preview", "smp_lib_preview_stop", "smp_fb_rowtext", "smp_mq_off", "smp_fb_mcur", "smp_lp_done", "smp_lp_full", "smp_lib_state", "smp_lib_writes", "smp_held_lo", "smp_held_hi", "smp_knob_d", "smp_knob_at", "smp_knob_code", "smp_dsp_load", "smp_load_peak", "smp_load_seen", "smp_load_at", "smp_gtime", "smp_gtime_seen", "smp_limit_lo", "smp_kills", "smp_blown_count", "smp_drops", "smp_tail_raw", "rec_state", "rec_heard", "slc_kb_c", "slc_alloc_n", "smp_tables", "smp_pv_state", "trim_zoom", "trim_head_x", "sl_ui_table_now", "smp_push_slot", "sl_rec_knob", "sl_rec_held", "sl_rec_table", "rec_view", "rec_rlen", "rec_link", "rec_room", "as_done", "rec_saved_slot", "rec_rstrt", "rec_thres", "rec_src", "rec_chan", "sl_rec_page", "smp_rec_place", "smp_slot_empty", "smp_pl_dirp", "rec_combo", "rec_overlay", "rt_on", "rt_play", "rt_rplace", "rt_rbytes", "rt_pend", "rt_cur", "rt_manual", "rt_qrec", "rt_qplay", "rt_pos", "rt_steps", "rt_nx_place", "rt_nx_room", "rt_nx_need", "rt_w", "rt_gen", "q_gen", "q_fire", "q_cancel", "rt_fired", "rt_refused", "rt_swaps", "rt_qfired", "rt_why", "rt_trig", "rt_cur_end", "rt_bounce_samp", "rt_is_bounce", "rt_buf_of", "rt_trig_get", "rt_trig_toggle", "rt_rearm", "rt_count", "rt_take_handover", "rt_take_main", "rt_rmain", "rt_regions", "rt_rsteps", "rt_last_step", "rt_used", "rt_fired_at", "rt_fired_trk", "rt_why_trk", "rt_last_key", "bn_page", "bn_yes_at", "bn_active", "bn_led_walk", "bn_led_poll", "bn_led_claims", "bn_open", "bn_save", "bn_pages", "bn_said_at", "bn_said_n", "bn_nothing_at", "rt_frame", "rt_poll", "rt_cut", "smp_rt_sent", "rec_rt_take", "rt_q_set", "rt_q_waiting", "rt_knob", "rt_state", "rt_arm", "rt_req", "bn_sub", "rt_flex_req", "rt_req_waiting", "rt_buf_value", "rt_buf_code", "rt_samp_buf", "smp_samp_direct", "rec_gain", "sl_knob_push", "rt_clear", "bn_clear_ask", "bn_cleared", "bn_cleared_at", "fx_get", "fx_set", "fx_valid", "ms_frame", "fsc_clear_hook", "fsc_cleared", "ms_mask", "ms_frames", "ms_playing_mask", "ms_play_force", "rt_mute_knob", "bn_mute", "rec_peak", "rec_mon", "rec_sent_chan", "tn_retune", "tn_poll", "tn_pop", "tn_draw", "tn_kb_draw", "tn_kb_up", "tn_visible", "tn_set", "tn_offset", "tn_publish", "tn_cur", "tn_root", "tn_mask", "tn_ui", "tn_user", "tn_snap", "tn_sel", "tn_frames", "tn_writes", "tn_reads", "tn_bad", "tn_owner", "tn_opens", "tn_note", "tn_from", "slc_view0", "slc_fv_n", "slc_fv_lo", "slc_fv_hi", "slc_fine_views", "slc_live_sends", "slc_grid_jumps", "smp_save_keep", "kh_on", "kh_close", "kh_set", "slc_follows", "slc_snaps", "smp_fine_reads", "smp_frames_read",
                # DIRECT JUMP (csrc/jump, docs/jump.md)
                "jmp_cue", "jmp_tick", "jmp_arm", "jmp_switch", "jmp_tracks", "jmp_key", "jmp_poll",
                "jmp_on", "jmp_armed", "jmp_pending", "jmp_count", "jmp_last", "jmp_loaded", "jmp_dirty",
                "jmp_reads", "jmp_writes", "jmp_to", "jmp_from", "jmp_guard", "jmp_clip", "jmp_park", "smp_park_sets", "jmp_clip_unit", "tn_drive_own", "tn_touch", "ms_movd", "ms_movd_sends", "smp_set_row", "smp_clip_sets", "smp_sets_asked", "smp_sets_due", "smp_sets_sent", "smp_guard_sets",  # RIFT v0.31: RIFT SETTINGS
                # v0.38: per-project pools (pools.c, hooks.S)
                "smp_pj_begin_hook", "smp_pj_loaded_hook", "smp_pj_end_hook", "smp_pj_new_hook", "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_slot", "smp_pj_newslot", "smp_pj_last", "smp_blank_req", "smp_blank_sent", "smp_pl_on", "smp_pl_owner", "smp_pl_state", "smp_pl_writes", "smp_pl_switches", "smp_pl_lists_written", "smp_pl_events", "smp_pl_src", "smp_pl_boot_case", "smp_pl_gen", "smp_pl_skipped", "smp_pl_mismatch", "smp_discard", "smp_rename",
                 # v0.38: the count to the DSP after a live add (link.c K_HEAD)
                 "smp_heads", "smp_head_due", "smp_head_min", "smp_count_cover",
                 # v0.39: ERASE MOD DATA (erase.c)
                 "smp_er_lock", "smp_er_req", "smp_er_state", "smp_er_err", "smp_er_sector", "smp_er_value",
                 "smp_er_done", "smp_er_total", "smp_er_trims", "smp_er_reads", "smp_er_checks", "smp_er_nchecks",
                 "smp_er_job", "smp_er_start", "smp_er_poll", "smp_fb_menu",
                 "smp_er_retries", "smp_er_waits", "smp_er_resume",   # v0.41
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
LINK_ENTRIES = LINK_ENTRIES + ["smp_ex_send", "smp_ex_run", "smp_ex_up", "smp_ex_c", "smp_ex_watch", "smp_lib_boot"]   # v0.62: the link's own task (link.c smp_rx)
# RIFT v0.44: ROUTE AUDIO TO (route.c, route_hooks.S; kittito's, renamed ro_*): the hooks and the state the checks read
ROUTE_ENTRIES = ["ro_menu_first", "ro_ctor", "ro_draw", "ro_key", "ro_leds", "ro_leds_thunk", "ro_name_fn", "ro_open",
                 "ro_menu_add", "ro_mask", "ro_words", "ro_cur", "ro_gen", "ro_view", "ro_held", "ro_refused",
                 "ro_toggles", "ro_solves", "ro_targets", "ro_load", "ro_said", "ro_watch", "ro_noted", "tn_touch", "smp_ro_sends"]
LINK_ENTRIES = LINK_ENTRIES + ROUTE_ENTRIES
# USB MULTI/MIDI (csrc/usbmulti): what its nine sites reach, and its state
UM_ENTRIES = ["um_dqh", "um_send", "um_mute", "um_start", "um_desc", "um_menu_hook", "um_cfg_get", "um_mode_set", "um_on"]
LINK_ENTRIES = LINK_ENTRIES + UM_ENTRIES
if __import__("dnfw.strata.machines", fromlist=["x"]).FIELD:       # 0.62-t21: STRATA FIELD's row (rec.c)
    LINK_ENTRIES = LINK_ENTRIES + ["str_field_commit", "str_field_type"]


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
                        # (2026-12-22: CONTACT only while it is in the build: a route to a leftover CONTACT track says NO FX)
                        "RO_FX_A": __import__("dnfw.contact.machines" if __import__("dnfw.contact.machines", fromlist=["x"]).ON_DSP
                                              else "dnfw.chorus.machines", fromlist=["x"]).TYPE,
                        "RO_FX_B": __import__("dnfw.chorus.machines", fromlist=["x"]).TYPE})
        if dsp.DSP_ID:                           # 2026-12-20: the DSP's build identity (link.c dsp_id_check)
            _ia, _ib = dsp.dsp_id_sums()
            defines.update({"WR_DSP_ID": 1, "WR_DSP_ID_OFF": hex(dsp.DSP_ID_OFF) + "u",
                            "WR_DSP_ID_A": hex(_ia) + "u", "WR_DSP_ID_B": hex(_ib) + "u"})
        # 0.62: LIGATURE's PATCH editor (lig.c, smp_page.c), out while MACHINE SEL does not list it (the owner: cut until January);
        # a project's wirings are kept, sent and saved as before. 1 puts it back
        defines["WR_LIG_EDIT"] = int(__import__("os").environ.get("DNFW_LIGEDIT", "0"))   # TRIAL BRANCH ONLY
        from ..strata import machines as _stm       # 0.62-t21: STRATA FIELD's row (rec.c str_field_*)
        defines.update({"WR_STR_FIELD": int(_stm.FIELD), "WR_STR_FIELD_REC": _stm.FIELD_RECORD, "WR_STR_FIELD_MARK": hex(_stm.FIELD_MARK) + "u",
                        "WR_STR_FIELD_ROW": _stm.FIELD_ROW, "WR_STR_FIELD_SLOT": _stm.FIELD_SLOT, "WR_STR_TYPE": _stm.TYPE})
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
                     "BUF_N", "BUF_HALVES", "BUF_ENTRY", "BUF_DIR", "BUF_SLOT0", "BOUNCE_TYPE"):   # v0.44 BOUNCE
            defines[name] = int(getattr(SM, name))
        import os
        if os.environ.get("DNFW_SMP_EX_TASK"):      # an emulator-only build: 0, the link as before v0.62 (emu_export_soak.py)
            defines["SMP_EX_TASK"] = int(os.environ["DNFW_SMP_EX_TASK"])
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
