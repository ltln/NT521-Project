#include <stdio.h>
#include <stdlib.h>
#include <limits.h>

void bad() {
    int count;

    printf("Nhap so luong phan tu: ");
    scanf("%d", &count);

    int size = count + 1; 

    int *buffer = (int *)malloc(size * sizeof(int));

    if (buffer == NULL) { return; }

    for (int i = 0; i < count; i++) {
        buffer[i] = 0;
    }

    free(buffer);
}

int main() {
    bad();
    return 0;
}

