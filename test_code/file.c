#include <stdio.h>

// Type-1: Exact
int add_numbers(int a, int b) {
    // adds two numbers
    return a + b;
}

// Type-2: Variable renaming
int sum_vals(int x, int y) {
    return x + y;
}

// Type-3: Structural similarity
int max_of_two(int a, int b) {
    if (a > b)
        return a;
    else
        return b;
}

// Type-4: Semantic similarity (different implementation)
int sum_array(int arr[], int n) {
    int sum = 0;
    for(int i=0;i<n;i++)
        sum += arr[i];
    return sum;
}

int sum_array_reduce(int arr[], int n) {
    int total = 0;
    int i=0;
    while(i<n) {
        total += arr[i];
        i++;
    }
    return total;
}
