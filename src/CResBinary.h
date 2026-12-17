#ifndef CRESBINARY_H_
#define CRESBINARY_H_

#include "CRes.h"

class CResBinary : public CRes {
public:
    CResBinary();
    ~CResBinary();
    void* Demand();
    int Release();

    // NOTE: 0x50 points four bytes into the demanded data (the payload past
    // the resource's 4-byte prefix) and is set on the first successful
    // demand; 0x54 latches that demand and is cleared again by Release once
    // the demand count drops to zero.
    /* 0050 */ void* field_50;
    /* 0054 */ int field_54;
};

#endif /* CRESBINARY_H_ */
