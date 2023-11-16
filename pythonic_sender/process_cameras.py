from multiprocessing import Process
from cpp_functions import check_and_launch_cpp_program

def create_processes():
    """
    Function to create and return a list of processes.
    """
    process_list = []

    for index in range(3):
        process = Process(target=check_and_launch_cpp_program, args=(index,))
        process_list.append(process)

    return process_list
