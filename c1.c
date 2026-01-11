#include <stdio.h>
#include <string.h>

void bad() {
    char dataBuffer[10];
    char sourceInput[] = "Chuoi_nay_dai_hon_10_ky_tu_rat_nhieu";

    strcpy(dataBuffer, sourceInput); 
    
    printf("Data: %s\n", dataBuffer);
}

int main() {
    bad();
    return 0;
}