from level import *
# Matt, 2026-12-26: "Shaker is a bit too loud" -> all four strokes -3 dB, then another -2, in the percussion set and the trap percussion
SH={82:-5,88:-5,89:-5,90:-5}
print('peaks',regain('perc1.sf2','out/BMY-Percussion.sf2',lambda p,k:2.78+SH.get(k,0)),regain(H+'BMY-Trap.sf2','out/BMY-Trap.sf2',lambda p,k:-14.56 if p!=113 or k in(28,35,39) else -7.85+SH.get(k,0)))
for f,p in(('BMY-Percussion',111),('BMY-Trap',113)): print(f,{g:lufs('out/'+f+'.sf2',128,p,PG[g])[0] for g in('shaker','congas')})
