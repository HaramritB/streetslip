#include <mach-o/dyld.h>
#include <limits.h>
#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>
#include <libgen.h>

int main(int argc, char **argv) {
    char raw[PATH_MAX], absolute[PATH_MAX], player[PATH_MAX];
    uint32_t size=sizeof(raw);
    if (_NSGetExecutablePath(raw,&size)!=0 || !realpath(raw,absolute))return 1;
    snprintf(player,sizeof(player),"%s/../Resources/Runtime/StreetSlip",dirname(absolute));
    argv[0]=player;
    execv(player,argv);
    perror("StreetSlip player");
    return 1;
}
