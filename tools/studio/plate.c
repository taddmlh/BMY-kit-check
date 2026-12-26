// Vibrating metal plate, nonlinear (von Karman) with shallow curvature, solved in sine modes. Optional contact with a second cymbal.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <xmmintrin.h>
#include <pmmintrin.h>
#define M 48
#define N 40
#define GX 64
#define GY 56
typedef float f32; static f32 SX[M][GX],CX[M][GX],SY[N][GY] ,CY[N][GY];
typedef f32 MD[M][N]; typedef f32 GR[GX][GY];
static void syn(MD q,f32 A[M][GX],f32 B[N][GY],GR g){ static f32 t[M][GY]; memset(t,0,sizeof t);
  for(int m=0;m<M;m++)for(int n=0;n<N;n++){f32 c=q[m][n];for(int j=0;j<GY;j++)t[m][j]+=c*B[n][j];}
  memset(g,0,sizeof(GR)); for(int i=0;i<GX;i++)for(int m=0;m<M;m++){f32 c=A[m][i];for(int j=0;j<GY;j++)g[i][j]+=c*t[m][j];} }
static f32 TY[GY][N];
static void ana(GR g,MD q){ static f32 t[GX][N]; memset(t,0,sizeof t);
  for(int i=0;i<GX;i++)for(int j=0;j<GY;j++){f32 c=g[i][j];for(int n=0;n<N;n++)t[i][n]+=c*TY[j][n];}
  memset(q,0,sizeof(MD)); f32 s=4.f/(GX*GY); for(int m=0;m<M;m++)for(int i=0;i<GX;i++){f32 c=SX[m][i]*s;for(int n=0;n<N;n++)q[m][n]+=c*t[i][n];} }
static unsigned long long rs; static double ur(){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (rs>>11)*(1.0/9007199254740992.0);}
static double T60[10]; static double fc[10]={45,90,180,355,710,1400,2800,5600,11000,18000};
static double t60(double f){ if(f<=fc[0])return T60[0]; for(int i=0;i<9;i++)if(f<fc[i+1]){double a=log(f/fc[i])/log(fc[i+1]/fc[i]);return exp((1-a)*log(T60[i])+a*log(T60[i+1]));}return T60[9]; }
int main(int c,char**v){ _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);_MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
  // out dur h diam dome bell sx sy mom tau nl gap K seed detuneseed T60x10
  int a=1; char*out=v[a++]; double dur=atof(v[a++]),h=atof(v[a++]),dia=atof(v[a++]),dome=atof(v[a++]),bell=atof(v[a++]),sx=atof(v[a++]),sy=atof(v[a++]),mom=atof(v[a++]),tau=atof(v[a++]),nl=atof(v[a++]),gap=atof(v[a++]),K=atof(v[a++]); int seed=atoi(v[a++]); int cseed=atoi(v[a++]); for(int i=0;i<10;i++)T60[i]=atof(v[a++]);
  double E=1.1e11,rho=8700,nu=.34,SR=48000,dt=1/SR,Ar=M_PI*dia*dia/4,Lx=sqrt(Ar*1.193),Ly=Ar/Lx,kap=h*sqrt(E/(12*rho*(1-nu*nu)));
  for(int m=0;m<M;m++)for(int i=0;i<GX;i++){double x=(i+.5)/GX*M_PI*(m+1);SX[m][i]=sin(x);CX[m][i]=cos(x);} for(int n=0;n<N;n++)for(int j=0;j<GY;j++){double y=(j+.5)/GY*M_PI*(n+1);SY[n][j]=TY[j][n]=sin(y);CY[n][j]=cos(y);}
  static MD q,p,ka,kb,kab,k4,cw,sw,sv,wl,wr,fin,t1,P,fh; static GR wx,wy,wz,Fx,Fy,Fz,br,ww,zx,zy,zz,g0; rs=88172645463325252ULL^(cseed*7919ULL+1); for(int i=0;i<20;i++)ur();
  double pts[2][5][3]; for(int s=0;s<2;s++)for(int k=0;k<5;k++){pts[s][k][0]=(s?.55:.08)+.37*ur();pts[s][k][1]=.1+.8*ur();pts[s][k][2]=ur()<.5?-1:1;}
  for(int i=0;i<GX;i++)for(int j=0;j<GY;j++){double x=(i+.5)/GX-.5,y=(j+.5)/GY-.5,r2=x*x+y*y;g0[i][j]=dome*sin(M_PI*(x+.5))*sin(M_PI*(y+.5))+bell*exp(-r2/(2*.09*.09));} MD w0; ana(g0,w0);
  for(int m=0;m<M;m++)for(int n=0;n<N;n++){ double A=M_PI*(m+1)/Lx,B=M_PI*(n+1)/Ly,k2=A*A+B*B,w=kap*k2*(1+.03*(ur()-.5)); ka[m][n]=-A*A;kb[m][n]=-B*B;kab[m][n]=A*B;k4[m][n]=-(E/(2*rho))/(k2*k2)*nl;
    double f=w/2/M_PI,s=6.91/t60(f); int ok=f<21500; double wd=w*dt,ex=ok?exp(-s*dt):0; cw[m][n]=cos(wd)*ex;sw[m][n]=sin(wd)/w*ex;sv[m][n]=-w*sin(wd)*ex;
    double L=0,R=0; for(int k=0;k<5;k++){L+=pts[0][k][2]*sin(M_PI*(m+1)*pts[0][k][0])*sin(M_PI*(n+1)*pts[0][k][1]);R+=pts[1][k][2]*sin(M_PI*(m+1)*pts[1][k][0])*sin(M_PI*(n+1)*pts[1][k][1]);}
    double rad=f*f/(f*f+900.*900.); wl[m][n]=L*rad;wr[m][n]=R*rad; double sp=exp(-k2*.0025*.0025/2); fin[m][n]=4/(rho*h*Lx*Ly)*sin(M_PI*(m+1)*sx)*sin(M_PI*(n+1)*sy)*sp; }
  #define D3(q,X,Y,Z) for(int m=0;m<M;m++)for(int n=0;n<N;n++)t1[m][n]=q[m][n]*ka[m][n]; syn(t1,SX,SY,X); for(int m=0;m<M;m++)for(int n=0;n<N;n++)t1[m][n]=q[m][n]*kb[m][n]; syn(t1,SX,SY,Y); for(int m=0;m<M;m++)for(int n=0;n<N;n++)t1[m][n]=q[m][n]*kab[m][n]; syn(t1,CX,CY,Z);
  D3(w0,zx,zy,zz); int hat=K>0; static f32 mask[GX][GY]; rs^=seed*104729ULL; for(int i=0;i<30;i++)ur(); for(int i=0;i<GX;i++)for(int j=0;j<GY;j++)mask[i][j]=ur()<.35?1+ur():0; static GR gp; for(int i=0;i<GX;i++)for(int j=0;j<GY;j++)gp[i][j]=gap*(.2+1.6*ur());
  int L=dur*SR; f32*o=malloc(L*2*sizeof(f32)); f32 krh=K/(rho*h); double F0=mom*M_PI/(2*tau);
  for(int i=0;i<L;i++){ double tt=i*dt; f32 f=tt<tau?F0*sin(M_PI*tt/tau)*dt:0;
    D3(q,wx,wy,wz); for(int x=0;x<GX;x++)for(int y=0;y<GY;y++)br[x][y]=2*(wx[x][y]*wy[x][y]-wz[x][y]*wz[x][y])+2*(zx[x][y]*wy[x][y]+zy[x][y]*wx[x][y]-2*zz[x][y]*wz[x][y]);
    ana(br,P); for(int m=0;m<M;m++)for(int n=0;n<N;n++)P[m][n]*=k4[m][n]; D3(P,Fx,Fy,Fz);
    for(int x=0;x<GX;x++)for(int y=0;y<GY;y++)br[x][y]=(wx[x][y]+zx[x][y])*Fy[x][y]+(wy[x][y]+zy[x][y])*Fx[x][y]-2*(wz[x][y]+zz[x][y])*Fz[x][y];
    if(hat){ syn(q,SX,SY,ww); for(int x=0;x<GX;x++)for(int y=0;y<GY;y++){f32 d=-(ww[x][y]+gp[x][y]); d=d>0?d:0; d=d>2e-4f?2e-4f:d; br[x][y]+=krh*d*mask[x][y];} }
    ana(br,fh); f32 sl=0,sr=0,dtf=dt;
    for(int m=0;m<M;m++)for(int n=0;n<N;n++){ f32 pp=p[m][n]+dtf*fh[m][n]-f*fin[m][n],qq=q[m][n]; q[m][n]=cw[m][n]*qq+sw[m][n]*pp; p[m][n]=sv[m][n]*qq+cw[m][n]*pp; sl+=wl[m][n]*p[m][n]; sr+=wr[m][n]*p[m][n]; }
    o[2*i]=sl;o[2*i+1]=sr; if(!(fabsf(sl)<1e6)){fprintf(stderr,"BLEW UP at %g s\n",tt);return 2;} }
  FILE*fo=fopen(out,"wb");fwrite(o,4,L*2,fo);fclose(fo);return 0; }
