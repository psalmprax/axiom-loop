R4 m3..11 primitive BCH independent fallback. Joint failure <=9.282655734778133e-25 for the full 10,317,378 logical capacity including padding under the existing 13 noise windows plus destructive readout endpoint model. Both full native basis replays each processed 48,804,574 data samples, zero logical target and padding errors. Native high-noise control 0.1 fails 4,999,943/10M; 8,500 bounded correctable and 1,200 over-capacity controls passed. Modeled footprint 87,291,770, higher than R3. Exact homogeneous ordered-product DP certifies no homogeneous candidate below 87,291,770 meets the 1e-23 bound, for catalog m3..11. Numerical heterogeneous screen (including widened single-tile cap, 13,237 candidate product profiles) recovers the same two tiles, not a global mixed optimum proof. No claims of active extraction, physical hardware, or globally optimal coding.

Replay:
python screen.py
python screen_broad.py
python prove_hom.py
python certify.py
g++ -O3 -std=c++17 decode.cpp -o decode
./decode . run x 254923820937480855 2027010101 manifest.txt
./decode . run z 254923820937480855 2027010102 manifest.txt
./decode . test x 254923820937480855 2027010103 manifest.txt
./decode . run x 1844674407370955161 2027010104 manifest.txt
python finalize.py
