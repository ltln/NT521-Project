#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void bad() {
    char *data = (char *)malloc(100 * sizeof(char));
    if (data == NULL) return;

    strcpy(data, "Du lieu quan trong");
    
    free(data);

    strcpy(data, "Ghi de du lieu moi");
    
    printf("%s\n", data);
}

int main() {
    bad();
    return 0;
}