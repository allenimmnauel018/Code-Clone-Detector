# Type-1: Exact (only whitespace/comment difference)
def add_numbers(a, b):
    # adds two numbers
    return a + b

# Type-2: Identical logic but variable names changed
def sum_vals(x, y):
    return x + y

# Type-3: Structural similarity (similar control flow)
def max_of_two(a, b):
    if a > b:
        return a
    else:
        return b

# Type-4: Semantic similarity (different implementation)
def sum_list(nums):
    result = 0
    for n in nums:
        result += n
    return result

def add_elements(lst):
    from functools import reduce
    return reduce(lambda x, y: x + y, lst)
