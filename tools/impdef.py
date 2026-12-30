"""List import library entries (module, ordinal, name)."""
import sys
def entries(path):
    b=open(path,'rb').read(); i=0; out=[]
    while i+3<len(b):
        t=b[i]; n=b[i+1]|b[i+2]<<8
        if t==0 or t==0xF1: i+=1; continue
        r=b[i+3:i+3+n-1]
        if t==0x88 and len(r)>4 and r[1]==0xA0 and r[2]==1:
            of=r[3]; p=4; k=r[p]; nm=r[p+1:p+1+k].decode('latin1'); p+=1+k; k=r[p]; mod=r[p+1:p+1+k].decode('latin1'); p+=1+k
            out.append((mod,(r[p]|r[p+1]<<8) if of else None,nm))
        i+=3+n
    return out
if __name__=='__main__':
    want={int(x) for x in sys.argv[2:]}
    for m,o,n in entries(sys.argv[1]):
        if not want or o in want: print(m,o,n)
