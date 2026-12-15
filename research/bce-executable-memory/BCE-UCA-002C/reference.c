#include <stdio.h>
#include <stdint.h>
int main(int argc,char **argv){
 if(argc!=2)return 1;
 FILE *f=fopen(argv[1],"rb"); if(!f)return 2;
 int n=fgetc(f), initial=fgetc(f); if(n<1||initial<0||initial>=n)return 3;
 unsigned char t[255][2],o[255];
 for(int i=0;i<n;i++)for(int b=0;b<2;b++){int v=fgetc(f);if(v<0||v>=n)return 4;t[i][b]=(unsigned char)v;}
 for(int i=0;i<n;i++){int v=fgetc(f);if(v<0||v>1)return 5;o[i]=(unsigned char)v;}
 if(fgetc(f)!=EOF||ferror(f))return 6;
 if(fclose(f))return 6;
 int c,dirty=0;unsigned int s=(unsigned int)initial;
 while((c=getchar())!=EOF){if(c=='0'||c=='1'){s=t[s][c-'0'];dirty=1;}else if(c=='\n'){if(printf("%u\n",(unsigned)o[s])<0)return 7;s=(unsigned int)initial;dirty=0;}else{return 8;}}
 if(ferror(stdin)||dirty||fflush(stdout))return 9;
 return 0;
}
