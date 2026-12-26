"""0x484730 CGameDialogEntry::RemoveReplies.

Differential check for the dialog-entry reply cleanup (thiscall, 3
stack args: LONG lMarker, COLORREF rgbNameColor, const CString& sName;
ret 0xc).  exe shape (0x484730-0x4848e8, SEH frame):

  * walk m_pData/m_nSize (CArray {vptr, data, count} @ [this+4]/[this+8]):
    per reply [[edi+4]+esi*4] -- skip if flags byte & 0x20 @0x484743,
    skip if [reply+0x58] displayPosition NULL @0x484752; otherwise
    bl = [reply+0x5c] removeIfPicked @0x48475c (only when esi ==
    [esp+0x88] lMarker), ebp = [reply+4] replyText, RemoveText
    0x692630 on the display position (receiver [chitin+0x1c88]
    m_pEngineWorld), [reply+0x58] = 0.
  * the display gate: bl is INITIALIZED TO 1 @0x484777 before the
    loop, post-loop `test bl,bl / jne end` @0x4847cd -- the name/text
    display fires only when the loop actually hit the marker reply
    with removeIfPicked == 0.  Display arm: range re-check 0x4847d5,
    Fetch 0x7941d0 (receiver [chitin+0x1cac] m_cTlkTable, strref =
    marker reply's m_replyText, out STR_RES local), DisplayText 6-arg
    0x692290 (sName, &szText, rgbNameColor, RGB(160,200,215), -1,
    FALSE -- the -1 via exe static [0x84c960]), two CString("")
    construct temps 0x7fcc88, DisplayText 4-arg 0x692460 (-1, FALSE),
    then ~CSound 0x7a8e20 + ~CString 0x7fcc1a on the STR_RES local.

ours (src/CGameDialog.cpp:851, marker // 0x484730): same walk, but the
removeIfPicked latch starts FALSE (bRemoveIfPicked = FALSE) -- found
DIFF (see evidence): exe latches 1, so ours also displays when no
marker reply was hit at all (count 0, marker out of range, marker
reply flags&0x20 or displayPosition NULL).  Fixed to init TRUE citing
exe 0x484777.

Stub plan:
  * RemoveText / both DisplayText overloads / Fetch -- COMPARED (not
    inline_ok): they are the row's observable claims (which replies
    are unmarshalled, and which strref the display Fetch reads).
    DisplayText(6) arg_masks: receiver 0, sName compare (the arg block
    address is identical via the deterministic blk_alloc reset),
    &szText stack-local 0, rgbNameColor / color / marker / flag
    compare exact.  DisplayText(4): all three ref args are per-side
    stack temps -> 0, marker/flag exact.  Fetch: strref exact (pins
    strReplyText), &STR_RES stack 0.
  * CSound ctor/dtor + CString ctor/dtor temps -- inline_ok no-action
    (STR_RES sub-objects; ours' ctor call sites may inline).
The fake chitin/game pattern is c502eb0's: per-side g_pBaldurChitin
static (exe literal 0x8cf6dc / ours map), engine world + tlk table
planted per side (exe 0x1c88/0x1cac literals, ours via PDB layout).

SET COVERAGE (reply dicts: flags/text-strref/displayPosition/
removeIfPicked): 'empty' count 0; 'marker_live' hit, rip 0 -> both
RemoveText and the display arm; 'marker_rip' hit, rip 1 -> RemoveText
only; 'marker_nopos' hit but position NULL -> no calls; 'marker_flags'
hit but flags 0x20 -> no calls; 'marker_neg'/'marker_oob' marker -1 /
== count -> no match; 'two_marker1' two replies, marker 1 -> RemoveText
x2 + display of reply 1's strref.  CHECK REACH: 'marker_live' shows
RemoveText + Fetch + both DisplayText calls per side; every no-hit set
shows only RemoveText when a live reply exists and none otherwise.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameDialogEntry::RemoveReplies',
    'short': 'c484730',
    'exe': 0x484730,
    'ours': ('map', '?RemoveReplies@CGameDialogEntry@@QAEXHIABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogEntry',
    'this_size': 0x44,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'removetext_orig': 0x692630,
        'removetext_ours': ('map',
                            '?RemoveText@CScreenWorld@@QAEXPAU__POSITION@@@Z'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'dt1_orig': 0x692290,
        'dt1_ours': ('map',
                     '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                     'ABVCString@@0IIHE@Z'),
        'dt2_orig': 0x692460,
        'dt2_ours': ('map',
                     '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                     'ABVCString@@0HE@Z'),
        'csoundctor_orig': 0x7A8BB0,
        'csoundctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'csounddtor_orig': 0x7A8E20,
        'csounddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'cstrctor_orig': 0x7FCC88,
        'cstrctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}

SETS = {
    # no replies at all: pure early-out walk.
    'empty': dict(replies=[], marker=0,
                  rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    # hit with removeIfPicked 0 and a live position: RemoveText AND the
    # full display arm (Fetch strref == this reply's text).
    'marker_live': dict(replies=[dict(flags=0, text=0x1000, pos=0x111,
                                      rip=0)],
                        marker=0,
                        rgb=0x00FF0000),  # lint: ok (COLORREF value)
    # hit with removeIfPicked 1: RemoveText fires, display arm skipped.
    'marker_rip': dict(replies=[dict(flags=0, text=0x1000, pos=0x111,
                                     rip=1)],
                       marker=0,
                       rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    # marker reply exists but displayPosition NULL: walked, not removed.
    'marker_nopos': dict(replies=[dict(flags=0, text=0x1000, pos=0,
                                       rip=0)],
                         marker=0,
                         rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    # marker reply has flags 0x20: skipped by the first guard.
    'marker_flags': dict(replies=[dict(flags=0x20, text=0x1000, pos=0x111,
                                       rip=0)],
                         marker=0,
                         rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    # marker -1 / == count: never matches -> no display arm.
    'marker_neg': dict(replies=[dict(flags=0, text=0x1000, pos=0x111,
                                     rip=0)],
                       marker=-1,
                       rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    'marker_oob': dict(replies=[dict(flags=0, text=0x1000, pos=0x111,
                                     rip=0)],
                       marker=1,
                       rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
    # two replies, marker 1: RemoveText x2, display shows reply 1's text.
    'two_marker1': dict(replies=[dict(flags=0, text=0x1000, pos=0x111,
                                      rip=0),
                                 dict(flags=0, text=0x2000, pos=0x222,
                                      rip=0)],
                        marker=1,
                        rgb=0x00C0C0C0),  # lint: ok (COLORREF value)
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    entry = blk_alloc(size)
    arr = blk_alloc(4 * max(1, len(inp['replies'])))
    chitin = blk_alloc(0x2000)
    world = blk_alloc(0x40)
    tlk = blk_alloc(0x40)
    sname = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', entry, CASE['this_size'],
                [('marker', blk_alloc(4), 4, 'val'),
                 ('rgb', blk_alloc(4), 4, 'val'),
                 ('sname', sname, 4, 'ref')])

    if side == 'orig':
        # CArray head {vptr, m_pData, m_nSize} + reply/chitin members,
        # all from the exe listing (annotate 0x484730).
        o = {'pdata': 4, 'pnsize': 8, 'r_flags': 0, 'r_text': 4,
             'r_pos': 0x58, 'r_rip': 0x5C, 'world': 0x1C88, 'tlk': 0x1CAC}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameDialogEntry')
        ro = layout.our_offsets(pdb, 'CGameDialogReply')
        cho = layout.our_offsets(pdb, 'CBaldurChitin')
        o = {'pdata': eo['m_pData'][0], 'pnsize': eo['m_nSize'][0],
             'r_flags': ro['m_flags'][0], 'r_text': ro['m_replyText'][0],
             'r_pos': ro['m_displayPosition'][0],
             'r_rip': ro['m_removeIfPicked'][0],
             'world': cho['m_pEngineWorld'][0], 'tlk': cho['m_cTlkTable'][0]}

    m.uc.mem_write(entry + o['pdata'], pack('<I', arr))
    m.uc.mem_write(entry + o['pnsize'], pack('<I', len(inp['replies'])))
    for i, r in enumerate(inp['replies']):
        rb = blk_alloc(0x64)
        m.uc.mem_write(arr + 4 * i, pack('<I', rb))
        m.uc.mem_write(rb + o['r_flags'], pack('<I', r['flags']))
        m.uc.mem_write(rb + o['r_text'], pack('<I', r['text']))
        m.uc.mem_write(rb + o['r_pos'], pack('<I', r['pos']))
        m.uc.mem_write(rb + o['r_rip'], pack('<I', r['rip']))

    # caller's sName CString (MFC layout: data ptr at [obj], chars at
    # [data], length at [data-8]).
    name = inp.get('name', b'Moblin')
    d = blk_alloc(0x20)
    m.uc.mem_write(d - 8, pack('<i', len(name)))
    m.uc.mem_write(d, name + b'\0')
    m.set_arg('sname', 0, pack('<I', d))

    # fake chitin: engine world + tlk table receivers.
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['world'], pack('<I', world))
    m.uc.mem_write(chitin + o['tlk'], pack('<I', tlk))

    for stub in (
        # the row's claims: which replies get unmarshalled + which
        # strref the display Fetch reads.  COMPARED (not inline_ok).
        {'name': 'CScreenWorld::RemoveText', 'kind': 'code',
         'addr': addrs['removetext_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'default': {'ret': 0}},
        {'name': 'CTlkTable::Fetch', 'kind': 'code',
         'addr': addrs['fetch_' + side], 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
         'default': {'ret': 0}},
        {'name': 'CScreenWorld::DisplayText(6)', 'kind': 'code',
         'addr': addrs['dt1_' + side], 'conv': 'thiscall',
         'nargs': 6, 'pop': 24,
         'arg_masks': [0, None, 0, None, None, None, None],
         'default': {'ret': 0}},
        {'name': 'CScreenWorld::DisplayText(4)', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, None, None],
         'default': {'ret': 0}},
        # STR_RES sub-object ctor/dtor traffic: not this row's claim.
        {'name': 'CSound::CSound', 'kind': 'code',
         'addr': addrs['csoundctor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CSound::~CSound', 'kind': 'code',
         'addr': addrs['csounddtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CString::CString(pbd)', 'kind': 'code',
         'addr': addrs['cstrctor_' + side], 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'default': {'ret': 0}, 'inline_ok': True},
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True},
    ):
        m.add_stub(stub)
    return m
