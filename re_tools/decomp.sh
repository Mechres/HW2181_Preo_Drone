#!/bin/sh
# Decompile function(s) of fw_full.bin with radare2 + r2dec.  Usage: decomp.sh 0x1f30 [0x1cd2 ...]
# (Thumb, base 0.  Output is pseudo-C: verify against re_tools/xref.py dis.)
D=$(dirname "$0")/..
for a in "$@"; do
  r2 -a arm -b 16 -q -c "e cfg.fortunes=false; e scr.color=0; af @ $a; s $a; pdd" "$D/fw_full.bin" 2>&1
done
