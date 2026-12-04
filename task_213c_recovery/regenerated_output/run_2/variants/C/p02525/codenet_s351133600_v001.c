#include <stdio.h>
#include <math.h>

int main(void){

  while(1){
    int i;
    double m, n, t[1001] = {0}, sig2 = 0, sa = 0, sum = 0;
    scanf(" %lf", &n);
    if(n == 0)
      break;
    for(i = 0; i < n; i++){
      scanf(" %lf", &t[i]);
      sum += t[i];
    }
    m = sum / n;
    for(i = 0; i < n; i++){
      sa += (t[i]-m)*(t[i]-m);
    }
    sig2 = sa / n;
    printf("%.10lf\n", sqrt(sig2));
  }
  return 0;
}