#include<stdio.h>
int main(void)
{
    int d,l,x,y,ans;
	scanf("%d %d",&d,&l);
    x=d/l;
    y=d%l;
    ans=x+y;
	printf("%d\n",ans);
    return 0;
}
