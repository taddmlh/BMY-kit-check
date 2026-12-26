from level import *
# Matt, 2026-12-26: Crocell kick down 3 dB, then the kit back to the shared level
TR={36:-3,96:-3,97:-3}; ref=m(K[0][1],128,0,G,g3); S=H+'BMY-Crocell-RR.sf2'
regain(S,'t.sf2',lambda p,k:-6+TR.get(k,0)); d=round(float(ref+TARGET-m('t.sf2',128,110,G,g3))-6,2)
print('gain',d,'file peak',regain(S,'out/BMY-Crocell-RR.sf2',lambda p,k:d+TR.get(k,0)))
