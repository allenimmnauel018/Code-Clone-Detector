public class Demo {

    // Type-1: Exact
    public static int addNumbers(int a, int b) {
        // adds two numbers
        return a + b;
    }

    // Type-2: Variable renaming
    public static int sumVals(int x, int y) {
        return x + y;
    }

    // Type-3: Structural similarity
    public static int maxOfTwo(int a, int b) {
        if (a > b) {
            return a;
        } else {
            return b;
        }
    }

    // Type-4: Semantic similarity (different implementation)
    public static int sumArray(int[] arr) {
        int result = 0;
        for(int n : arr) {
            result += n;
        }
        return result;
    }

    public static int addElements(int[] lst) {
        int total = 0;
        int i = 0;
        while(i < lst.length) {
            total += lst[i];
            i++;
        }
        return total;
    }
}
