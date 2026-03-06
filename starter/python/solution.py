import sys


def main():
    line = sys.stdin.readline()
    while line:
        line = line.strip()
        if not line:
            line = sys.stdin.readline()
            continue

        parts = line.split()
        command = parts[0]

        if command == "TASK":
            print("TASK", parts[1])

        elif command == "DEPEND":
            pass  # TODO

        elif command == "RESOURCE":
            pass  # TODO

        elif command == "REQUIRE":
            pass  # TODO

        elif command == "RUN":
            pass  # TODO

        elif command == "STATUS":
            pass  # TODO

        elif command == "ORDER":
            pass  # TODO

        elif command == "FAIL":
            pass  # TODO

        elif command == "RETRY":
            pass  # TODO

        elif command == "END":
            break

        line = sys.stdin.readline()


if __name__ == "__main__":
    main()
