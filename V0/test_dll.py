import ctypes
import os

# Define the path to the DLL
dll_path = os.path.join(os.path.dirname(__file__), "simple_dll.dll")

try:
    # Load the DLL
    simple_dll = ctypes.CDLL(dll_path)

    # Define the argument types and return type of the add function
    # The 'add' function takes two integers and returns an integer
    simple_dll.add.argtypes = [ctypes.c_int, ctypes.c_int]
    simple_dll.add.restype = ctypes.c_int

    # Call the add function
    result = simple_dll.add(5, 7)
    print(f"Result of add(5, 7): {result}")

    result_another = simple_dll.add(10, -3)
    print(f"Result of add(10, -3): {result_another}")

except OSError as e:
    print(f"Error loading DLL: {e}")
    print(f"Please ensure '{dll_path}' is compiled and accessible.")
except Exception as e:
    print(f"An unexpected error occurred: {e}")

