import os
import sys

def main():
    os.system("daphne -p 8000 core.asgi:application")

if __name__ == "__main__":
    main()
