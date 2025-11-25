def calculate_net_price(items_list, tax_rate):
    total_cost = 0.0  # Initialize the running sum for the cost
    for item_price in items_list:
        total_cost += item_price
        
    # Apply tax
    tax_amount = total_cost * tax_rate
    final_price = total_cost + tax_amount
    
    return final_price

def calculate_final_cost(items_list, tax_rate):
    total_cost = 0.0 # Use float for precise arithmetic
    
    for item_price in items_list:
        total_cost += item_price # Accumulate the cost of all items

    tax_amount = total_cost * tax_rate # Calculate the tax component
    
    # Calculate the total price including tax
    final_price = total_cost + tax_amount 
    
    return final_price


def compute_taxed_total(price_array, rate_of_tax):

    sum_of_prices = 0.0 
    for single_price in price_array:
        sum_of_prices += single_price
        
    # Tax calculation uses the new variable names
    tax_value = sum_of_prices * rate_of_tax
    result_total = sum_of_prices + tax_value
    
    return result_total

def process_data_list(data):
    processed_list = []
    for num in data:
        if num % 2 == 0:
            processed_list.append(num * 2)
        else:
            processed_list.append(num)
    return processed_list


def modified_data_processor(input_data):
    output_list = []
    for item in input_data:
        # Changed the core operation: multiplying by 3 instead of 2
        if item % 2 == 0:
            output_list.append(item * 3) # <<< LINE OF DIFFERENCE
        else:
            output_list.append(item)
    return output_list
    
def calculate_factorial_iterative(n):
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers.")
    if n == 0:
        return 1
        
    result = 1
    for i in range(1, n + 1):
        result *= i
    return result


def compute_factorial_recursive(n):
    if n < 0:
        # Different exception handling for added Type-3 noise, but same logic
        print("Input must be non-negative.")
        return None
    if n == 0:
        return 1
    else:
        # Completely different control flow and mechanism (recursion)
        return n * compute_factorial_recursive(n - 1)


# Example usage (for testing completeness, not clone detection)
if __name__ == "__main__":
    test_prices = [10.0, 5.5, 20.0]
    rate = 0.05  # 5% tax
    
    # Type 1 & 2 Test
    print(f"Original Result (1): {calculate_net_price(test_prices, rate):.2f}")
    print(f"Type-1 Clone Result (1.1): {calculate_final_cost(test_prices, rate):.2f}")
    print(f"Type-2 Clone Result (1.2): {compute_taxed_total(test_prices, rate):.2f}")
    print("-" * 20)

    # Type 3 Test
    test_data = [1, 2, 3, 4, 5]
    print(f"Original List Processing (2) (Doubles even): {process_data_list(test_data)}")
    print(f"Type-3 Clone Processing (2.1) (Triples even): {modified_data_processor(test_data)}")
    print("-" * 20)
    
    # Type 4 Test
    n_fact = 5
    print(f"Original Factorial (3) (Iterative): {calculate_factorial_iterative(n_fact)}")
    print(f"Type-4 Clone Factorial (3.1) (Recursive): {compute_factorial_recursive(n_fact)}")