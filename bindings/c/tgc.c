#define _POSIX_C_SOURCE 200809L
#include "tgc.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
#include <signal.h>
#include <stdio.h>
#include <stdint.h>
#define LIMIT (4u*1024u*1024u)
int tgc_resolve(const char *app_id, char **json, size_t *length) {
    if (!json || !length) { errno=EINVAL; return -1; }
    *json=NULL; *length=0;
    const char *home=getenv("HOME");
    char *fallback=NULL;
    if(home) {
        const char suffix[]="/.local/bin/termux-gui-config";
        size_t n=strlen(home);
        if(n>SIZE_MAX-sizeof(suffix)) {errno=EOVERFLOW;return -1;}
        fallback=malloc(n+sizeof(suffix));
        if(!fallback)return -1;
        memcpy(fallback,home,n); memcpy(fallback+n,suffix,sizeof(suffix));
    }
    char *buffer=malloc(LIMIT+1);
    if(!buffer){free(fallback);return -1;}
    int fds[2];
    if(pipe(fds)<0){free(buffer);free(fallback);return -1;}
    pid_t pid=fork();
    if(pid<0){int e=errno;close(fds[0]);close(fds[1]);free(buffer);free(fallback);errno=e;return -1;}
    if(pid==0){
        close(fds[0]);
        if(dup2(fds[1],STDOUT_FILENO)<0)_exit(126);
        if(fds[1]!=STDOUT_FILENO)close(fds[1]);
        char *args[]={"termux-gui-config","config","resolve","--json",NULL,NULL,NULL};
        if(app_id&&*app_id){args[4]="--app";args[5]=(char *)app_id;}
        execvp(args[0],args);
        if(errno==ENOENT&&fallback)execv(fallback,args);
        _exit(127);
    }
    free(fallback);close(fds[1]);
    size_t used=0;int error=0,status=0;
    for(;;){
        ssize_t n=read(fds[0],buffer+used,LIMIT+1-used);
        if(n<0&&errno==EINTR)continue;
        if(n<0){error=errno;break;}
        if(n==0)break;
        used+=(size_t)n;
        if(used>LIMIT){error=EOVERFLOW;break;}
    }
    close(fds[0]);
    if(error)kill(pid,SIGKILL);
    pid_t w;
    do{w=waitpid(pid,&status,0);}while(w<0&&errno==EINTR);
    if(w<0&&!error)error=errno;
    if(!error&&(!WIFEXITED(status)||WEXITSTATUS(status)!=0||!used))error=EIO;
    if(error){free(buffer);errno=error;return -1;}
    buffer[used]=0;*json=buffer;*length=used;return 0;
}
