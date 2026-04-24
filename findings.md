## 1

#include <stdio.h>

int compute_dead_code(int a, int b) {
    int unused_var = a * b * 100; // Dead code
    int x = 10;
    
    if (x < 5) {
        return a + b; // Unreachable code
    }
    
    return x;
}

int main() {
    int result = compute_dead_code(5, 5);
    printf("Result: %d\n", result);
    return 0;
}

In the above code we compared all 5 models and compared the output. Standard model did nothing. Heuristics got an agent reward score of 37 points. Agent Model started running.In the inital steps it showed a score of 0 then 10 then 18 and then finally 45, outperforming the Heuristics and Standard models significantly..

## 2

#include <stdio.h>

int main() {
    int a = 10;
    int b = 20;
    int c = 30;
    
    // The expression below can be completely evaluated at compile time.
    int result = (a * b) + (c / 10) - 5;
    
    printf("Result is: %d\n", result);
    return 0;
}

In the above code we compared all 5 models and compared the output. Standard model did nothing. Heuristics got an agent reward score of 30 points. Agent Model started running.In the inital steps it showed a score of 0 then 12 but then it didn't show any more improvements. In this case Heuristics performed better than Agent Model.

## 3

#include <stdio.h>

int main() {
    int sum = 0;
    
    // A small loop with a known bound
    for (int i = 0; i < 5; i++) {
        sum += i * 2;
    }
    
    printf("Sum: %d\n", sum);
    return 0;
}

In the above code we compared all 5 models and compared the output. Standard model did nothing. Heuristics got an agent reward score of 19 points. Agent Model started running.In the inital steps it showed a score of 0 then 7 and then 18. Sequence model generated some non-reproducible results and so we could not compare it. Here Heuristics performed slightly better than Agent Model.

## 4

#include <stdio.h>

static inline int add(int x, int y) {
    return x + y;
}

static inline int multiply(int x, int y) {
    return x * y;
}

int main() {
    int a = 5;
    int b = 10;
    
    int result = multiply(add(a, b), 2);
    
    printf("Computed Result: %d\n", result);
    return 0;
}

In this case, for all models except the sequence model, the resulting output was the same. All achieved a score of 35 points. In this case almost all models performed similarly well.

## 5

#include <stdio.h>

int main() {
    int arr[5] = {1, 2, 3, 4, 5};
    int sum = 0;
    
    for (int i = 0; i < 5; i++) {
        sum += arr[i];
    }
    
    printf("Total: %d\n", sum);
    return 0;
}

In the above code we compared all 5 models and compared the output. Standard model did nothing. Heuristics got an agent reward score of 19 points. Agent Model started running.In the inital steps it showed a score of 9 and then 23. In this case Agent model performed better than Heuristics.