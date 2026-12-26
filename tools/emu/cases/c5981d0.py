"""0x5981D0 CInfToolTip::GetFrame.

From the listing 0x5981d0..0x5982bc.  The sequence and the frame are brought into
the cell's range: a sequence past the end becomes 0 (0 sequences count as 256), a
frame past the end becomes 0 in a looping cell and the last one otherwise
(0x59825d), a frame below 0 the last one in a looping cell and 0 otherwise.
CResCell::GetFrame's answer is kept and says whether there is a frame.
"""
import accessor

CASE = {
    'name': 'CInfToolTip::GetFrame',
    'short': 'GetFrame',
    'exe': 0x5981D0,
    'ours': ('map', '?GetFrame@CInfToolTip@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'ret': 'u32',
    'objects': {'this': 'CInfToolTip', 'res': 'CResCell', 'header': None, 'copy': None,
                'sequences': None, 'frame': None},
    'size': {'this': 0x700, 'res': 0x100, 'header': 0x20, 'copy': 0x20, 'sequences': 0x400,
             'frame': 0x10},
    'fields': {
        'pres': ('this', 0xA8, ('pRes',), 4),
        'number': ('this', 0xC4, ('m_nCurrentFrame',), 2),
        'sequence': ('this', 0xC6, ('m_nCurrentSequence',), 2),
        'loops': ('this', 0xC8, ('field_C8',), 4),
        'pframe': ('this', 0xD0, ('m_pFrame',), 4),
        'double': ('this', 0xD6, ('m_bDoubleSize',), 4),
        'pheader': ('res', 0x54, ('m_pBamHeader',), 4),
        'pcopy': ('res', 0x58, ('m_pBamHeaderCopy',), 4),
        'psequences': ('res', 0x60, ('m_pSequences',), 4),
        'cached': ('res', 0x7E, ('m_bCacheHeader',), 4),
    },
    'callees': [
        ('CResCell::GetFrame', 'getframe', 'thiscall', ['u16', 'u16', 'u32']),
    ],
    'extra': {
        'getframe': 0x77F520,
        'getframe_ours': ('map', '?GetFrame@CResCell@@QAEPAUframeTableEntry_st@@GGH@Z'),
    },
}
build = accessor.builder(CASE)

import struct

LENGTHS = [5, 1, 0, 9]


def ask(sequence, number, loops=0, cached=0, count=4, frame='&frame'):
    head = lambda n: bytes(10) + bytes([n]) + bytes(21)
    return {'pres': '&res', 'pheader': '&header', 'pcopy': '&copy', 'psequences': '&sequences',
            'header': head(1 if cached else count), 'copy': head(count if cached else 1),
            'sequences': b''.join(struct.pack('<HH', n, 40 + i)
                                  for i, n in enumerate(LENGTHS * 64)),
            'cached': cached, 'sequence': sequence, 'number': number, 'loops': loops, 'double': 1,
            'ret': frame}


SETS = {
    'plain': ask(0, 2),
    'cached-header': ask(3, 8, cached=1),
    'last': ask(0, 4),
    'one-past': ask(0, 5),
    # not just one frame back
    'far-past': ask(0, 50),
    'far-past-loops': ask(0, 50, 1),
    'below-zero': ask(0, -3),
    'below-zero-loops': ask(0, -3, 1),
    'no-frames': ask(2, 0),
    'no-frames-loops': ask(2, 0, 1),
    'sequence-past': ask(4, 3),
    'zero-sequences': ask(200, 3, count=0),
    'no-frame': ask(0, 2, frame=0),
}
