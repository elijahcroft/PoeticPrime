#include <stdio.h>
#include <gmp.h>
#include <omp.h>
#include <math.h>
int main(){ gmp_randstate_t g;gmp_randinit_default(g);
 long P[]={1040000,780000};
 for(int z=0;z<2;z++){long pb=P[z],M=pb/2+64,b=pb+M;mpz_t K,x,t,q;mpz_inits(K,x,t,q,NULL);
  mpz_urandomb(K,g,pb);mpz_urandomb(x,g,b);int n=300;double s=omp_get_wtime();
  for(int i=0;i<n;i++){mpz_mul(t,x,x);for(int j=0;j<3;j++){mpz_fdiv_r_2exp(q,t,M);mpz_ui_sub(q,0,q);mpz_fdiv_r_2exp(q,q,M);mpz_add(t,t,q);mpz_fdiv_q_2exp(t,t,M);mpz_addmul(t,q,K);}mpz_swap(x,t);}
  s=(omp_get_wtime()-s)/n;double h=s*b/3600,T=b*log(2)*.5615/log(1e13);
  printf("payload %ld bits, N %ld bits %.0f digits: %.2f ms/step, %.2f core-h/test, %.0f tests, %.0f core-h\n",pb,b,b*.30103,s*1e3,h,T,h*T);}
}
