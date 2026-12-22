// Usage: sieve model.gz M R LIMIT > survivors.txt
// Candidates are N = (D*2^32 + c)*2^M + 1 for 0 <= c < R; prints each c with no prime factor below LIMIT.
#include <stdio.h>
#include <stdlib.h>
#include <gmp.h>
#include <omp.h>
typedef unsigned long long u;typedef unsigned __int128 uu;
static u pw(u b,u e,u p){u r=1;for(;e;e>>=1){if(e&1)r=(uu)r*b%p;b=(uu)b*b%p;}return r;}
int main(int c,char**v){
  static unsigned char d[1000000];FILE*f=fopen(v[1],"rb");long n=fread(d,1,sizeof d,f);fclose(f);
  u M=atoll(v[2]),R=atoll(v[3]),L=atoll(v[4]);
  mpz_t D;mpz_init(D);mpz_import(D,n,1,1,1,0,d);mpz_mul_2exp(D,D,32);
  char*s=calloc(L/2+1,1),*x=calloc(R,1);
  for(u i=3;i*i<=L;i+=2)if(!s[i/2])for(u j=i*i;j<=L;j+=2*i)s[j/2]=1;
  #pragma omp parallel for schedule(dynamic,100000)
  for(u i=1;i<L/2;i++)if(!s[i]){u p=2*i+1,r=mpz_fdiv_ui(D,p),h=pw((p+1)/2,M,p);for(u j=(2*p-r-h)%p;j<R;j+=p)x[j]=1;}
  for(u i=0;i<R;i++)if(!x[i])printf("%llu\n",i);
}
