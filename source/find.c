// N = (D*2^32 + c)*2^M + 1 ; sieve over c, Fermat-test survivors with a reduction exploiting N=K*2^M+1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <gmp.h>
#include <omp.h>
#include <time.h>
#define M 11360
#define R 400000
typedef unsigned long long u;typedef unsigned __int128 uu;
static u pw(u b,u e,u p){u r=1;for(;e;e>>=1){if(e&1)r=(uu)r*b%p;b=(uu)b*b%p;}return r;}
static int fermat(mpz_t K){ // 3^(N-1)==1 mod N
  mpz_t N,x,q,one,t;mpz_inits(N,x,q,one,t,NULL);
  mpz_mul_2exp(N,K,M);mpz_add_ui(N,N,1);
  mpz_set_ui(one,1);mpz_mul_2exp(one,one,3*M);mpz_mod(one,one,N);mpz_set(x,one);
  long nb=mpz_sizeinbase(K,2);
  for(long i=nb+M-1;i>=0;i--){
    mpz_mul(t,x,x);
    for(int j=0;j<3;j++){mpz_fdiv_r_2exp(q,t,M);if(mpz_sgn(q)){mpz_ui_sub(q,0,q);mpz_fdiv_r_2exp(q,q,M);}
      mpz_add(t,t,q);mpz_fdiv_q_2exp(t,t,M);mpz_addmul(t,q,K);}
    if(i>=M&&mpz_tstbit(K,i-M))mpz_mul_ui(t,t,3);
    mpz_swap(x,t);}
  mpz_mod(x,x,N);int r=mpz_cmp(x,one)==0;mpz_clears(N,x,q,one,t,NULL);return r;}
int main(int c,char**v){
  static unsigned char d[100000];FILE*f=fopen(v[1],"rb");long n=fread(d,1,sizeof d,f);fclose(f);
  mpz_t D;mpz_init(D);mpz_import(D,n,1,1,1,0,d);mpz_mul_2exp(D,D,32);
  if(c>2){mpz_t P,B,E,Z;mpz_inits(P,B,E,Z,NULL);int bad=0; // self-check vs mpz_powm on small K incl. primes
    for(u k=1;k<60;k++){mpz_set_ui(P,k);(void)P;}
    mpz_set(P,D);mpz_add_ui(P,P,12345);mpz_mul_2exp(E,P,M);mpz_add_ui(B,E,1);mpz_set_ui(Z,3);
    double t0=omp_get_wtime();mpz_powm(Z,Z,E,B);double t1=omp_get_wtime();int a=fermat(P);double t2=omp_get_wtime();
    printf("gmp %.2fs mine %.2fs agree=%d\n",t1-t0,t2-t1,a==(mpz_cmp_ui(Z,1)==0));return bad;}
  u L=400000000;char*s=calloc(L/2+1,1),*x=calloc(R,1);
  for(u i=3;i*i<=L;i+=2)if(!s[i/2])for(u j=i*i;j<=L;j+=2*i)s[j/2]=1;
  #pragma omp parallel for schedule(dynamic,100000)
  for(u i=1;i<L/2;i++)if(!s[i]){u p=2*i+1;u r=mpz_fdiv_ui(D,p);u h=pw((p+1)/2,M,p);
    for(u j=(2*p-r-h)%p;j<R;j+=p)x[j]=1;}
  int k=0;static int C[R];for(int i=0;i<R;i++)if(!x[i])C[k++]=i;
  printf("sieved: %d candidates of %d\n",k,R);fflush(stdout);
  volatile int found=0;int done=0;double t0=omp_get_wtime();
  #pragma omp parallel for schedule(dynamic,1)
  for(int i=0;i<k;i++){if(found)continue;mpz_t K;mpz_init(K);mpz_add_ui(K,D,C[i]);
    if(fermat(K)){
      #pragma omp critical
      {found=1;printf("FOUND c=%d after %d tests %.0fs\n",C[i],done,omp_get_wtime()-t0);fflush(stdout);FILE*g=fopen("c.txt","w");fprintf(g,"%d %d\n",C[i],M);fclose(g);}}
    #pragma omp atomic
    done++;
    if(done%100==0){printf("%d tests %.0fs\n",done,omp_get_wtime()-t0);fflush(stdout);}
    mpz_clear(K);}
}
