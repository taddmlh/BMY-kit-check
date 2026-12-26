import numpy as np,pickle,sys; from desc import *
R=pickle.load(open('targets.pkl','rb'))
def ref(nm):
    r=[v for (n,vi,k),v in R.items() if n==nm and vi==(3 if k=='Big Rusty' else 5)]; return np.median([x[0] for x in r],0),np.median([x[1] for x in r],0),np.median([x[2] for x in r])
if __name__=='__main__':
    for nm in sys.argv[1:]:
        show(nm+' REAL',ref(nm))
        for li in (0,3,5):
            x=np.load(f'raw/{nm}_0_{li}.npy')
            if x.shape[1]==5:
                for c,n in enumerate(('head','hoop','bottom','wires','force')):
                    if abs(x[:,c]).max()>1e-7: show(f'  L{li+1} {n} pk{abs(x[:,c]).max():.2g}',desc(x[:,c]))
                h=x[:,2]; 
            else: show(f'  L{li+1}',desc(x))
