#include<stdio.h>
#include<string.h>
int gcd(int a,int b){
  if(a<b)return gcd(b,a);
  if(b==0)return a;
  return gcd(b,a%b);
}
int main(){
  int n,i,j,k;
  char s[300],c[300];
  scanf("%d\n",&n);
  while(n--){
    fgets(s,257,stdin);//printf("%s",s);
    for(j=1;1;j++){
      if(gcd(26,j)-1)continue;//printf("%d\n",j);
      for(k=0;k<26;k++){
    for(i=0;s[i];i++){
	  if('a'<=s[i]&&s[i]<='z')c[i]=((s[i]-'a')*j+k)%26+'a';
      else c[i]=s[i];
    }
    c[i]=0;
	if(strstr(c,"this")||strstr(c,"that"))break;
      }
      if(k-26)break;
    }
    printf("%s",c);
  }
  return 0;
}
  