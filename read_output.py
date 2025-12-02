def read_output():
    try:
        # PowerShell > redirects to UTF-16LE by default on Windows
        with open("predict_output.txt", "r", encoding="utf-16") as f:
            print(f.read())
    except Exception as e:
        print(f"Error reading output: {e}")

if __name__ == "__main__":
    read_output()
