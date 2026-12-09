"""Replace the stock DTB in its verified RSCE index slot without moving logos.
Supports legacy unhashed entries and recognized SHA1/SHA256 hashed entries.
Fail closed when a resource layout differs from the measured WF133 format.
"""
import hashlib
import struct

BLOCK = 512
FDT_MAGIC = b"\xd0\x0d\xfe\xed"

def require(ok, message):
    if not ok:
        raise ValueError("RSCE: " + message)

def replace_dtb(resource, dtb):
    require(resource[:4] == b"RSCE", "resource magic mismatch")
    require(len(resource) >= 2048 and len(resource) % BLOCK == 0, "invalid size")
    require(resource[4:8] == b"\0"*4, "unsupported header version")
    header, offset, stride = resource[8:11]
    count = struct.unpack_from("<I", resource, 12)[0]
    require((header, offset, stride) == (1,1,1) and count == 3, "unexpected index geometry")
    require(dtb[:4] == FDT_MAGIC and len(dtb) >= 40, "invalid new DTB")
    require(struct.unpack_from(">I", dtb, 4)[0] == len(dtb), "new DTB size mismatch")
    oldpos = 2048
    require(resource[oldpos:oldpos+4] == FDT_MAGIC, "stock DTB not at verified offset")
    oldlen = struct.unpack_from(">I", resource, oldpos+4)[0]
    require(oldlen == 108382, "stock DTB size differs from measured firmware")
    require(len(dtb) <= oldlen, "new DTB exceeds old slot")
    original = resource[oldpos:oldpos+oldlen]
    needle = struct.pack("<II", oldpos//BLOCK, oldlen)
    matches = []
    for i in range(count):
        start = (offset + i*stride)*BLOCK
        entry = resource[start:start+BLOCK]
        require(entry[:4] == b"ENTR", "bad entry magic")
        name = entry[4:224].split(b"\0",1)[0]
        for pos in range(8, BLOCK-7, 4):
            if entry[pos:pos+8] == needle and name.endswith(b".dtb"):
                matches.append((start,pos,name))
    require(len(matches) == 1, "could not uniquely locate DTB index entry")
    start,pos,name = matches[0]
    result = bytearray(resource)
    prefix = resource[start+4:start+pos]
    name_end = prefix.find(b"\0")
    require(name_end >= 0, "missing name terminator")
    tail = prefix[name_end+1:]
    if any(tail):
        # Modern RSCE format: 220-byte path, 32-byte hash, 4-byte hash size.
        require(pos == 260, "unrecognized nonzero entry metadata")
        size = struct.unpack_from("<I",resource,start+256)[0]
        require(size in (20,32), "unsupported hash size")
        digest = hashlib.sha1 if size == 20 else hashlib.sha256
        require(resource[start+224:start+224+size] == digest(original).digest(), "stock hash mismatch")
        result[start+224:start+256] = digest(dtb).digest().ljust(32,b"\0")
    struct.pack_into("<I",result,start+pos+4,len(dtb))
    result[oldpos:oldpos+oldlen] = dtb.ljust(oldlen,b"\0")
    print("RSCE: replaced",name.decode("ascii",errors="replace"),oldlen,"->",len(dtb),"bytes",flush=True)
    return bytes(result)
