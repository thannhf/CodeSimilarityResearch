#include <stdio.h>

int main(void)
{
    int D,c[26],i,j;
	scanf("%d",&D);
    for(i=0;i<26;i++){
		scanf("%d",&c[i]);
    }
    int s[D][26];
    for(i=0;i<D;i++){
        for(j=0;j<26;j++){
			scanf("%d",&s[i][j]);
        }
    }
	
    int v[D],t[D],score=0,day[26];
    for(i=0;i<D;i++){
		scanf("%d",&t[i]);
        t[i]--;
    }
    for(i=0;i<26;i++){
    day[i]=-1;
    }
	
    for(i=0;i<D;i++){
        score += s[i][t[i]];
        day[t[i]] = i;;
        for(j=0;j<26;j++){
            score -= c[j]*(i - day[j]);
        }
        v[i]=score;
		printf("%d\n",v[i]);
    }
    return 0;
}