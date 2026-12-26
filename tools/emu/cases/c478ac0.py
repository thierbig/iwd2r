"""0x478AC0 CGameArea::SetDusk -- the dusk/nightfall ambient-audio
transition.  Computes m_sndAmbientDayVolume / m_sndAmbientNightVolume
from nIntensity and the area header's ambient volumes, then per side
(day CSound at this+0x8bc, night at this+0x920): IsSoundPlaying ->
SetVolume(amb * vol16 / 100); else when amb * vol16 / 100 > 0, the
CResHelper<CRes>::SetResRef dance (GetMemoryAmount picks the header's
primary vs extended ambient resref; inline == on the CSound's current
cResRef short-circuits; else CancelRequest / GetResObject / Request /
cResRef+pRes+bLoading writes) and the tail SetLoopingFlag(1) /
SetChannel(1, this) / SetVolume / Play(FALSE) when cResRef != "".
Then the TRUE_DAWNDUSK PlaySong(1, 6) gate and the
(m_cInfinity.m_areaType & 2) CInfinity::SetDusk hand-off
(exe 0x478ac0-0x4790c4).  Ours at CGameArea::SetDusk
(src/CGameArea.cpp:6415), same shape.

exe listing (entry 0x478ac0, thiscall, two stack args n/movie, void
return); ours same.  Deltas and waivers:

1. Accessor seam: exe inlines the whole CResHelper<CRes>::SetResRef
   dance (0x478b35-0x478d5b day, 0x478ef0-0x479089 night) while ours
   calls the out-of-line template body (src/CRes.h:93, call sites
   "NOTE: Uninline" in SetDusk).  The leaf callees are stubbed on
   BOTH sides (gro/crq/req below), so the recorded call sequences and
   the CSound-window writes (cResRef/pRes/bLoading) are compared
   regardless of inline shape.  The CResRef ctor/==/!=/= plumbing runs
   REAL un-stubbed on both sides (exe dword-parallel inline compares
   vs ours' calls -- shape not compared; their writes into the
   compared windows are).
2. gro arg0 is a pointer to a stack CResRef temp: frame layouts
   differ between the images, so the address differs; masked 0 (the
   temp's CONTENT is witnessed by the cResRef copy in the compared
   window on every success path).
3. GetMemoryAmount's receiver (g_pChitin+0x542 cDimm) is stubbed on
   both sides and never dereferenced; the g_pChitin static is planted
   with a readable value per side (exe [0x8cf6d8], ours map symbol).
   The mem==1/2 source choice IS observed: the ctor copies the chosen
   header resref into the CSound cResRef window (mem2-extended set).
4. exe gates PlaySong on static byte [0x851970]
   (CInfinity::TRUE_DAWNDUSK_INTENSITY); ours compares the constant
   (128).  The image value is expected to be 128 already (initialized
   .data) -- the n128-playsong set witnesses it; no plant unless the
   runtime says otherwise.
5. The volume-store formulas are the FIXED findings (commit
   f769faeb1): exe 0x478ace zero-extends only the LOW WORD of the
   DWORD m_dayAmbientVolume, and exe 0x478db8-0x478dcc stores the
   night volume SUBTRACTIVELY -- (u16)nightVol - (u16)((n*nightVol)>>8)
   (night fades IN as n drops toward 0).  The highword/wrap sets pin
   both.
6. Stub return values are fixture constants, identical on both sides;
   arg masks ride at declared widths (BYTE/BOOLEAN/SHORT stack args).

Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::SetDusk',
    'short': 'CGameArea::SetDusk',
    'exe': 0x478AC0,
    'ours': 'CGameArea::SetDusk',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'isp_orig': 0x7A9AE0,   # CSound::IsSoundPlaying
        'isp_ours': ('map', '?IsSoundPlaying@CSound@@QAEHXZ'),
        'sv_orig': 0x7AA730,    # CSound::SetVolume(int)
        'sv_ours': ('map', '?SetVolume@CSound@@QAEHH@Z'),
        'sl_orig': 0x7AA690,    # CSound::SetLoopingFlag(int)
        'sl_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'sch_orig': 0x7AA4B0,   # CSound::SetChannel(int, DWORD_PTR)
        'sch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9B10,  # CSound::Play(BOOL)
        'play_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'gma_orig': 0x786390,   # CDimm::GetMemoryAmount
        'gma_ours': ('map', '?GetMemoryAmount@CDimm@@QAEHXZ'),
        'gro_orig': 0x786DF0,   # CDimm::GetResObject(CResRef&,USHORT,BOOL)
        'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'crq_orig': 0x77E370,   # CRes::CancelRequest
        'crq_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'req_orig': 0x77E610,   # CRes::Request
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'psg_orig': 0x479E80,   # CGameArea::PlaySong(SHORT, DWORD)
        'psg_ours': ('map', '?PlaySong@CGameArea@@QAEXFI@Z'),
        'isd_orig': 0x5D1A40,   # CInfinity::SetDusk(BYTE, BOOLEAN)
        'isd_ours': ('map', '?SetDusk@CInfinity@@QAEXEE@Z'),
        'gchitin_orig': 0x8CF6D8,  # g_pChitin static (CChitin*)
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

# exe literals (listing offsets; ours' counterparts asserted equal in
# build()).
EXE_OFF_HEADERSOUND = 0x5C    # CGameArea::m_headerSound
EXE_H_DAYAMB = 0x28           # CAreaSoundsAndMusic::m_dayAmbient (CResRef, 8)
EXE_H_DAYEXT = 0x30           # m_dayAmbientExtended
EXE_H_DAYVOL = 0x38           # m_dayAmbientVolume (DWORD)
EXE_H_NGTAMB = 0x3C           # m_nightAmbient
EXE_H_NGTEXT = 0x44           # m_nightAmbientExtended
EXE_H_NGTVOL = 0x4C           # m_nightAmbientVolume (DWORD)
EXE_OFF_SNDDAY = 0x8BC        # m_sndAmbientDay (CSound)
EXE_OFF_SNDNIGHT = 0x920      # m_sndAmbientNight
EXE_SND_BLOAD = 0x4           # CSound::bLoading (CResHelper base)
EXE_SND_PRES = 0x8            # CSound::pRes
EXE_SND_RESREF = 0xC          # CSound::cResRef
EXE_OFF_AMB = 0x984           # m_sndAmbientVolume (BYTE)
EXE_OFF_DAYVOL = 0x986        # m_sndAmbientDayVolume (WORD)
EXE_OFF_NGTVOL = 0x988        # m_sndAmbientNightVolume (WORD)
EXE_OFF_AREATYPE = 0x624      # m_cInfinity.m_areaType (CInfinity+0x158)

RESOBJ = 0x00A10000  # fake CRes* for success paths (never dereferenced:
                     # crq/req are stubbed; copied into the compared pRes)
THIS_SIZE = 0xA00    # covers m_sndAmbientNightVolume at 0x988


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ga = layout.our_offsets(pdb, 'CGameArea')
    snd = layout.our_offsets(pdb, 'CSound')
    asm = layout.our_offsets(pdb, 'CAreaSoundsAndMusic')
    ci = layout.our_offsets(pdb, 'CInfinity')

    o_hdr = ga['m_headerSound'][0]
    o_sndd = ga['m_sndAmbientDay'][0]
    o_sndn = ga['m_sndAmbientNight'][0]
    o_amb = ga['m_sndAmbientVolume'][0]
    o_dvol = ga['m_sndAmbientDayVolume'][0]
    o_nvol = ga['m_sndAmbientNightVolume'][0]
    o_cinf = ga['m_cInfinity'][0]
    o_bload = snd['bLoading'][0]
    o_pres = snd['pRes'][0]
    o_resref = snd['cResRef'][0]
    r_dayamb = asm['m_dayAmbient'][0]
    r_dayext = asm['m_dayAmbientExtended'][0]
    r_dayvol = asm['m_dayAmbientVolume'][0]
    r_ngtamb = asm['m_nightAmbient'][0]
    r_ngtext = asm['m_nightAmbientExtended'][0]
    r_ngtvol = asm['m_nightAmbientVolume'][0]
    r_areatype = ci['m_areaType'][0]

    # live offsets vs the exe listing (waivers 1-5).
    assert o_hdr == EXE_OFF_HEADERSOUND, hex(o_hdr)
    assert o_sndd == EXE_OFF_SNDDAY, hex(o_sndd)
    assert o_sndn == EXE_OFF_SNDNIGHT, hex(o_sndn)
    assert o_amb == EXE_OFF_AMB, hex(o_amb)
    assert o_dvol == EXE_OFF_DAYVOL, hex(o_dvol)
    assert o_nvol == EXE_OFF_NGTVOL, hex(o_nvol)
    assert o_cinf + r_areatype == EXE_OFF_AREATYPE, hex(r_areatype)
    assert o_bload == EXE_SND_BLOAD, hex(o_bload)
    assert o_pres == EXE_SND_PRES, hex(o_pres)
    assert o_resref == EXE_SND_RESREF, hex(o_resref)
    assert r_dayamb == EXE_H_DAYAMB, hex(r_dayamb)
    assert r_dayext == EXE_H_DAYEXT, hex(r_dayext)
    assert r_dayvol == EXE_H_DAYVOL, hex(r_dayvol)
    assert r_ngtamb == EXE_H_NGTAMB, hex(r_ngtamb)
    assert r_ngtext == EXE_H_NGTEXT, hex(r_ngtext)
    assert r_ngtvol == EXE_H_NGTVOL, hex(r_ngtvol)
    assert o_sndd + o_resref + 8 <= THIS_SIZE

    this_addr = blk_alloc(THIS_SIZE)
    n_addr = blk_alloc(4)
    mv_addr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('n', n_addr, 4, 'val'), ('movie', mv_addr, 4, 'val')])
    w = m.uc.mem_write
    w(n_addr, struct.pack('<I', inp['n']))
    w(mv_addr, struct.pack('<I', inp['movie']))

    # g_pChitin static: any readable value -- GetMemoryAmount is
    # stubbed, the receiver is never dereferenced (waiver 3).
    w(addrs['gchitin_' + side], struct.pack('<I', this_addr))

    def resref(s):
        return (s + '\0' * 8)[:8].encode('ascii')

    # this-window: zero, then plant (offsets asserted equal, so the
    # canonical baseline is the same on both sides).
    w(this_addr, bytes(THIS_SIZE))
    tplants = (
        (o_hdr + r_dayamb, resref(inp['day_h'])),
        (o_hdr + r_dayext, resref(inp['day_ext'])),
        (o_hdr + r_dayvol, struct.pack('<I', inp['dayvol'])),
        (o_hdr + r_ngtamb, resref(inp['ngt_h'])),
        (o_hdr + r_ngtext, resref(inp['ngt_ext'])),
        (o_hdr + r_ngtvol, struct.pack('<I', inp['ngtvol'])),
        (o_sndd + o_bload, struct.pack('<I', inp['day_bload'])),
        (o_sndd + o_pres, struct.pack('<I', RESOBJ if inp['day_pres'] else 0)),
        (o_sndd + o_resref, resref(inp['day_res'])),
        (o_sndn + o_bload, struct.pack('<I', inp['ngt_bload'])),
        (o_sndn + o_pres, struct.pack('<I', RESOBJ if inp['ngt_pres'] else 0)),
        (o_sndn + o_resref, resref(inp['ngt_res'])),
        (o_amb, struct.pack('<B', inp['amb'])),
        (o_cinf + r_areatype, struct.pack('<I', inp['areatype'])),
    )
    canon = bytearray(THIS_SIZE)
    for off, data in tplants:
        w(this_addr + off, data)
        canon[off:off + len(data)] = data
    m.this_init = bytes(canon)

    # --- compared callees (both sides) ---
    # isp: IsSoundPlaying() -- scripted [day, night].
    m.add_stub({'name': 'isp', 'kind': 'code', 'addr': addrs['isp_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'rets': list(inp['isp'])})
    # sv: SetVolume(int) -- the volume-formula witness (finding 5).
    m.add_stub({'name': 'sv', 'kind': 'code', 'addr': addrs['sv_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF], 'default': {'ret': 1}})
    # sl/sch/play: the play tail witnesses.
    m.add_stub({'name': 'sl', 'kind': 'code', 'addr': addrs['sl_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF], 'default': {'ret': 1}})
    m.add_stub({'name': 'sch', 'kind': 'code', 'addr': addrs['sch_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'play', 'kind': 'code', 'addr': addrs['play_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF], 'default': {'ret': 1}})
    # gma: GetMemoryAmount() -- scripted [day, night] (waiver 3).
    m.add_stub({'name': 'gma', 'kind': 'code', 'addr': addrs['gma_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}, 'rets': list(inp['gma'])})
    # gro: GetResObject(&temp, nResType, bWarning) -- arg0 masked (waiver
    # 2); scripted [day, night].
    m.add_stub({'name': 'gro', 'kind': 'code', 'addr': addrs['gro_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                'arg_masks': [0, 0xFFFF, 0xFF],
                'default': {'ret': 0}, 'rets': list(inp['gro'])})
    # crq/req: CancelRequest / Request (presence witnesses).
    m.add_stub({'name': 'crq', 'kind': 'code', 'addr': addrs['crq_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    m.add_stub({'name': 'req', 'kind': 'code', 'addr': addrs['req_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 1}})
    # psg: PlaySong(slot, flags) -- the TRUE_DAWNDUSK witness.
    m.add_stub({'name': 'psg', 'kind': 'code', 'addr': addrs['psg_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFF, 0xFFFFFFFF], 'default': {'ret': 0}})
    # isd: CInfinity::SetDusk(nIntensity, movie) -- the areaType arm.
    m.add_stub({'name': 'isd', 'kind': 'code', 'addr': addrs['isd_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFF, 0xFF], 'default': {'ret': 0}})
    return m


_BASE = dict(n=100, movie=1, amb=100, dayvol=42, ngtvol=42,
             areatype=2, day_h='DAYRES001', day_ext='DAYEXT001',
             ngt_h='NGTRES001', ngt_ext='NGTEXT001',
             day_res='DAYRES001', ngt_res='NGTRES001',
             day_bload=1, ngt_bload=1, day_pres=1, ngt_pres=1,
             isp=[1, 1], gma=[1, 1], gro=[RESOBJ, RESOBJ])

SETS = {
    # both playing: dayVol16=(42*100)>>8=16, nightVol16=42-16=26;
    # sv(day)=16, sv(night)=26, isd(100,1) -- the formula base.
    'both-playing': dict(_BASE),
    # n=127: just below the TRUE_DAWNDUSK gate -- no psg.
    'n127-no-playsong': dict(_BASE, n=127),
    # n=128: psg(1,6) fires (exe static [0x851971] == 128 witness,
    # waiver 4).
    'n128-playsong': dict(_BASE, n=128),
    # n=0: dayVol16=0 (sv 0), nightVol16=42-0=42 (sv 42) -- full night.
    'n0-full-night': dict(_BASE, n=0),
    # n=255: dayVol16=41, nightVol16=1 -- dusk-start boundary.
    'n255-boundary': dict(_BASE, n=255),
    # high word in m_dayAmbientVolume: exe multiplies the LOW WORD
    # only (0x2345), not the dword -- finding 5's day witness.
    'dayvol-highword': dict(_BASE, dayvol=0x12345),
    # high word in m_nightAmbientVolume: subtractive on the low word
    # (9029 - 4570 = 4459) -- finding 5's night witness.
    'ngtvol-highword': dict(_BASE, ngtvol=0x12345),
    # 16-bit wrap: low word 0x0002 minus (100*0x10002)>>8 = 25608
    # wraps to 39930.
    'ngtvol-wrap16': dict(_BASE, ngtvol=0x10002),
    # day not playing, cResRef already == header resref: the dance
    # short-circuits (no gro/crq/req), tail sl/sch/sv/play run.
    'day-dance-skip-loaded': dict(_BASE, isp=[0, 1]),
    # day not playing, stale cResRef, pRes NULL: gro returns NULL ->
    # cResRef zeroed, no tail play.
    'day-dance-null': dict(_BASE, isp=[0, 1], day_res='OLDRES001',
                           day_pres=0, gro=[0, RESOBJ]),
    # day not playing, stale cResRef, pRes set + bLoading: crq fires,
    # gro returns the object, req fires, cResRef = header resref,
    # tail play.
    'day-dance-full': dict(_BASE, isp=[0, 1], day_res='OLDRES001'),
    # day not playing, cResRef empty, pRes NULL: gro NULL again -- the
    # window stays all-zero (no visible write).
    'day-dance-wasempty': dict(_BASE, isp=[0, 1], day_res='',
                               day_pres=0, gro=[0, 0]),
    # night dance full (day playing): crq/gro/req on the night CSound.
    'ngt-dance-full': dict(_BASE, isp=[1, 0], ngt_res='OLDRES001'),
    # night dance null: night cResRef zeroed, no night tail.
    'ngt-dance-null': dict(_BASE, isp=[1, 0], ngt_res='OLDRES001',
                           ngt_pres=0, gro=[RESOBJ, 0]),
    # night already loaded: night dance skips, night tail plays.
    'ngt-dance-skip-loaded': dict(_BASE, isp=[1, 0]),
    # GetMemoryAmount == 2: BOTH dances source the EXTENDED resrefs --
    # the copied cResRef ('DAYEXT001'/'NGTEXT001') witnesses the
    # choice (waiver 3).
    'mem2-extended': dict(_BASE, isp=[0, 0], gma=[2, 2],
                          gro=[RESOBJ, RESOBJ]),
    # amb == 0: both gate products are 0 -- no gma/gro/tail calls at
    # all, only the two volume stores and the isp pair.
    'vol0-no-dance': dict(_BASE, isp=[0, 0], amb=0),
    # movie 0 and areaType without bit 1: no isd, no psg.
    'movie0-noarea': dict(_BASE, movie=0, areatype=0),
}
