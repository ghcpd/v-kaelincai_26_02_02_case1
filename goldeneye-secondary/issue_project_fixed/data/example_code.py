# Example Python code snippet

def fibonacci(n):
    """Calculate Fibonacci numbers recursively."""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


# Test the function
if __name__ == "__main__":
    for i in range(10):
        print(f"F({i}) = {fibonacci(i)}")
