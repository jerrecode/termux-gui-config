#include "tgc.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
int main(void) {
    char *json=NULL;size_t n=0;
    if(tgc_resolve("c-consumer",&json,&n)<0){perror("tgc_resolve");return 1;}
    int ok=n>0&&strlen(json)==n&&strstr(json,"schema_version")&&strstr(json,"oled-blue");
    free(json);
    return ok?0:1;
}
