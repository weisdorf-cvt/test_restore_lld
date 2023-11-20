import random

def generate_matrix(rows, cols):
    matrix = [[(random.randint(0, 10000), random.randint(0, 10000), random.randint(0, 10000)) for _ in range(cols)] for _ in range(rows)]
    return matrix

def write_matrix_to_file(matrix, filename):
    with open(filename, 'w') as file:
        for row in matrix:
            for x, y, z in row:
                file.write(f"{x}, {y}, {z}\n")

def main():
    rows = 3840
    cols = 2160
    matrix = generate_matrix(rows, cols)
    filename = 'matrix.txt'
    write_matrix_to_file(matrix, filename)
    print(f"Matrix of size {rows}x{cols} written to {filename}.")

if __name__ == "__main__":
    main()

