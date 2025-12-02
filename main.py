import yaml
import os
import sys

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def main():
    print("Vietlott Power 6/55 Prediction System")
    config = load_config()
    
    # TODO: Add menu or argument parsing to run crawler or simulation
    print("Usage: python main.py [crawl|predict]")
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "crawl":
            print("Starting crawler...")
            from crawler import run_all_crawlers
            run_all_crawlers()
        elif sys.argv[1] == "predict":
            print("Starting prediction...")
    else:
        print("No command specified.")

if __name__ == "__main__":
    main()
