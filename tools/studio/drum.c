// Two-headed drum: batter + resonant head in circular-membrane modes, joined by the air inside, with a real stick/beater contact,
// tension that rises with stretch (natural pitch drop), shell/hoop modes, and snare wires bouncing on the bottom head.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <xmmintrin.h>
#include <pmmintrin.h>
#define MX 700
static unsigned long long rs; static double ur(){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (rs>>11)*(1.0/9007199254740992.0);}
static double P[64]; static int np; static double g(char*k,int c,char**v){int l=strlen(k);for(int i=2;i<c;i++)if(!strncmp(v[i],k,l)&&v[i][l]=='=')return atof(v[i]+l+1);fprintf(stderr,"missing %s\n",k);exit(1);}
#define G(k) double k=g(#k,c,v)
static float W[128][MX];
int main(int c,char**v){ _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);_MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
  G(dur);G(a);G(depth);G(fb);G(fr);G(sb);G(sr);G(d0);G(d1);G(dr0);G(cav);G(leak);G(r0);G(ms);G(vs);G(ks);G(al);G(hy);G(tm);G(fmax);G(mic);G(wires);G(wgap);G(wm);G(wf);G(wd);G(wk);G(hoop);G(seed);G(cs);G(sbend);G(md);
  const double SR=96000,dt=1/SR; rs=88172645463325252ULL^((long long)cs*7919ULL+3); for(int i=0;i<20;i++)ur();
  // modes of a circular membrane: (m,n,cos|sin)
  static double z[MX],nm[MX],w[2][MX],s[2][MX],mass[2][MX],in[MX],vol[MX],ou[2][MX],om[2][MX],ph[MX]; static int mm[MX],cn[MX]; int M=0;
  double jm=2.404826; double c0=2*M_PI*fb*a/jm; double zmax=2*M_PI*fmax*a/c0;
  for(int m=0;m<200;m++){ int cnt=0; double x0=m+ (m?.5:1.0),y0=jn(m,x0); for(double x=x0+.05;x<zmax;x+=.05){double y=jn(m,x); if(y0*y<0){double lo=x-.05,hi=x;for(int i=0;i<40;i++){double q=(lo+hi)/2;if(jn(m,lo)*jn(m,q)<=0)hi=q;else lo=q;}
        for(int k=0;k<(m?2:1);k++)if(M<MX){z[M]=(lo+hi)/2;mm[M]=m;cn[M]=k;M++;} cnt++;} y0=y;} if(!cnt&&m>zmax)break; }
  double mang=.35+.05*sin(cs),thr=.1+.22*sin(seed*1.7); double frs=ur()*6.28;
  for(int i=0;i<M;i++){ int m=mm[i]; double J=jn(m+1,z[i]); nm[i]=M_PI*a*a*J*J/(m?2:1);   // integral phi^2
    double sh=jn(m,z[i]*r0); double lp=exp(-pow(z[i]*sbend/a,2)/4); in[i]=sh*(cn[i]?sin(m*thr):cos(m*thr))*lp; vol[i]=m?0:2*M_PI*a*a*jn(1,z[i])/z[i];
    for(int b=0;b<2;b++){ double sg=b?sr:sb,f=(b?fr:fb)*z[i]/jm; double air=1/sqrt(1+.9*1.2*a/(sg*(z[i]))); double air0=1/sqrt(1+.9*1.2*a/(sg*jm)); f*=air/air0*(1+.012*(ur()-.5)); w[b][i]=2*M_PI*f; mass[b][i]=sg*nm[i];
      s[b][i]=(b?dr0:1)*(d0*(m?1:md)+d1*f/1000.); double rm=mic*(b?.9:1),pm=jn(m,z[i]*rm)*(cn[i]?sin(m*(mang+b)):cos(m*(mang+b))),pn=jn(m,z[i]*rm*.8)*(cn[i]?sin(m*(mang+b+1.9)):cos(m*(mang+b+1.9))); double rad=1; ou[b][i]=pm*rad;om[b][i]=pn*rad; } }
  static float q[2][MX],p[2][MX]; double Ka=1.2*343*343/(M_PI*a*a*depth)*cav; double th=0; // cavity
  int NW=wires>0?96:0; double wc=2.2e-5; static double lp[128]; static double wx[128],wv[128],wmx[128],ww[128]; for(int k=0;k<NW;k++){double x=-.8+1.6*((k%16)+.5+.3*(ur()-.5))/16,y=.18*((k/16)-2.5)/2.5; double r=hypot(x,y),t=atan2(y,x); for(int i=0;i<M;i++)W[k][i]=jn(mm[i],z[i]*r)*(cn[i]?sin(mm[i]*t):cos(mm[i]*t)); wx[k]=0;wv[k]=0;wmx[k]=wm*wires/NW;ww[k]=2*M_PI*wf*(.6+.8*ur());}
  double gapk[128]; for(int k=0;k<NW;k++)gapk[k]=wgap*(.3+1.4*ur());
  // shell + hoop modes
  double hf[8]={410,633,968,1390,1890,2480,3150,3900},hq[8],hp[8],hw[8],hs[8],ha[8]; for(int k=0;k<8;k++){hf[k]*=.1778/a*(1+.06*(ur()-.5));hq[k]=hp[k]=0;hw[k]=2*M_PI*hf[k];hs[k]=14+hf[k]*.012;ha[k]=.5+ur();}
  rs^=(long long)seed*104729ULL; for(int i=0;i<20;i++)ur();
  int L=dur*48000; float*o=malloc(L*5*sizeof(float)); double xs=0,vv=vs; int off=0; double fprev=0; double Tstr=0; double wsum=0; double hpf=0;
  static float cc[2][MX],ss[2][MX],sv[2][MX]; double hist[4]={0},hF=0;double lastd=0;
  for(int n=0;n<L*2;n++){
    if(n%4==0){ double e[2]={0,0}; for(int b=0;b<2;b++)for(int i=0;i<M;i++)e[b]+=q[b][i]*q[b][i]*z[i]*z[i]/(a*a)*nm[i]; for(int b=0;b<2;b++){double k=1+tm*e[b]/(M_PI*a*a); if(k>1.6)k=1.6; k=sqrt(k); for(int i=0;i<M;i++){double W0=w[b][i]*k,x=W0*dt,ex=1-s[b][i]*dt; double sn=x*(1-x*x/6*(1-x*x/20)),cs_=1-x*x/2*(1-x*x/12*(1-x*x/30)); cc[b][i]=cs_*ex;ss[b][i]=sn/W0*ex;sv[b][i]=-sn*W0*ex;} } }
    double F=0; if(!off){ float d=0,dv=0; for(int i=0;i<M;i++){d+=q[0][i]*(float)in[i];} double pen=xs-d; if(pen>0){ double pv=(pen-lastd)/dt; F=ks*pow(pen,al)*(1+hy*pv); if(F<0)F=0; } lastd=pen; vv-=F/ms*dt; xs+=vv*dt; if(pen<-.004&&n>50)off=1; }
    double V=0; for(int i=0;i<M;i++)if(!mm[i])V+=vol[i]*(q[0][i]-q[1][i]); double pr=Ka*V;
    static float fb2[MX]; memset(fb2,0,sizeof(float)*M); wsum=0;
    if(NW)for(int k=0;k<NW;k++){ float d=0; for(int i=0;i<M;i++)d+=W[k][i]*q[1][i]; double pen=d-(wx[k]+gapk[k]); double f=0; if(pen>0){ f=wk*(pen+wc*(pen-lp[k])/dt); if(f<0)f=0; } lp[k]=pen; wv[k]+=dt*(f/wmx[k]-ww[k]*ww[k]*wx[k]-2*wd*wv[k]); wx[k]+=dt*wv[k]; wsum+=f*(k%2?1:-1)*(.6+.05*(k%16)); if(f)for(int i=0;i<M;i++)fb2[i]-=f*W[k][i]; }
    for(int k=0;k<8;k++){ hp[k]+=dt*(hoop*F*ha[k]-hw[k]*hw[k]*hq[k]-2*hs[k]*hp[k]); hq[k]+=dt*hp[k]; }
    double lk=leak*1000; float l=0,r=0,bl=0,br_=0; for(int i=0;i<M;i++){ double f0=F*in[i]-(mm[i]?lk*nm[i]*(q[0][i]-q[1][i]):pr*vol[i]),f1=fb2[i]+(mm[i]?lk*nm[i]*(q[0][i]-q[1][i]):pr*vol[i]);
      float p0=p[0][i]+dt*f0/mass[0][i],p1=p[1][i]+dt*f1/mass[1][i],q0=q[0][i],q1=q[1][i]; q[0][i]=cc[0][i]*q0+ss[0][i]*p0;p[0][i]=sv[0][i]*q0+cc[0][i]*p0;q[1][i]=cc[1][i]*q1+ss[1][i]*p1;p[1][i]=sv[1][i]*q1+cc[1][i]*p1;
      l+=ou[0][i]*p[0][i];r+=om[0][i]*p[0][i];bl+=ou[1][i]*p[1][i]; }
    double hh=0;for(int k=0;k<8;k++)hh+=hp[k]*ha[k]; hF+=.5*F;hist[0]+=.5*l;hist[1]+=.5*r;hist[2]+=.5*bl;hist[3]+=.5*wsum; 
    if(n&1){ int j=n/2; o[5*j]=hist[0];o[5*j+1]=hh;o[5*j+2]=hist[2];o[5*j+3]=hist[3];o[5*j+4]=hF;hF=0; hist[0]=hist[1]=hist[2]=hist[3]=0; if(!(fabs(o[5*j])<1e7)){fprintf(stderr,"BLEW UP %d\n",n);return 2;} } }
  fprintf(stderr,"modes %d\n",M); FILE*fo=fopen(v[1],"wb");fwrite(o,4,L*5,fo);fclose(fo);return 0; }
