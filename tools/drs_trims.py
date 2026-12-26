from level import *
# Matt's DRS drum trims by ear, 2026-12-26: ride +5 dB, crash +2 dB, closed and open hats +6 dB
TR={51:5,98:5,99:5,49:2,105:2,**{k:6 for k in(42,88,89,90,91,46,102,103)}}; ref=m(K[0][1],128,0,G,g3); S='BMY-DRS-RR.sf2'
regain(S,'t.sf2',lambda p,k:-6+TR.get(k,0)); d=round(float(ref+TARGET-m('t.sf2',128,117,G,g3))-6,2)
print('gain',d,'file peak',regain(S,'out/'+S,lambda p,k:d+TR.get(k,0)))
