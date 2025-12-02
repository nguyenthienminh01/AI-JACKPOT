# 🎰 AI Jackpot - Vietlott Prediction System

![Status](https://img.shields.io/badge/Status-Active-success)
![Python](https://img.shields.io/badge/Python-3.8+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

**AI Jackpot** is an advanced lottery prediction system designed for Vietlott games (Power 6/55, Mega 6/45, Max 3D Pro). It leverages automated data crawling and Retrieval-Augmented Generation (RAG) to analyze historical patterns and generate intelligent predictions.

## ✨ Features

-   **Multi-Game Support**:
    -   **Power 6/55**: Full support for crawling and prediction.
    -   **Mega 6/45**: Full support for crawling and prediction.
    -   **Max 3D Pro**: Specialized crawling and simulation logic.
-   **Automated Data Crawling**:
    -   Fetches the latest results directly from `ketquadientoan.com`.
    -   **Incremental Updates**: Automatically detects the last crawled date and only fetches new data, saving time and bandwidth.
-   **AI Prediction Engine**:
    -   Uses **RAG (Retrieval-Augmented Generation)** to combine historical data with statistical knowledge.
    -   Simulates draws based on frequency analysis and game-specific rules.
-   **Configurable System**:
    -   Easily enable/disable specific games via `config.yaml`.
    -   Customizable date ranges for data analysis.

## 🚀 Installation

### Prerequisites
-   Python 3.8 or higher
-   `pip` package manager

### Setup
1.  Clone the repository:
    ```bash
    git clone https://github.com/yourusername/AI-Jackpot.git
    cd AI-Jackpot
    ```
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuration

The system is controlled via `config.yaml`. You can enable or disable games and set crawl parameters here.

**Example `config.yaml`:**
```yaml
lottery_games:
  - name: "Power655"
    display_name: "Power 6/55"
    enabled: true  # Set to false to disable
    # ... other settings

  - name: "Max3DPro"
    display_name: "Max 3D Pro"
    enabled: true
    # ... other settings

crawl:
  start_date: "01-01-2020"
  end_date: "current"
```

## 🖥️ Usage

### 1. Data Crawling
Update your local database with the latest lottery results:
```bash
python crawler.py
```
*The crawler will check `data/*.csv` files and only fetch missing data.*

### 2. Generate Predictions
Run the AI prediction engine:
```bash
python rag_predict.py
```
*The agent will analyze data for all enabled games and output suggested numbers with reasoning.*

## 📂 Project Structure

-   `crawler.py`: Main script for fetching and parsing lottery data.
-   `rag_predict.py`: AI prediction logic using Vector DB and historical analysis.
-   `config.yaml`: Central configuration file.
-   `data/`: Directory storing CSV files for each game (`power655_results.csv`, etc.).
-   `brain/`: Vector database storage for RAG.

## 🤝 Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License
This project is licensed under the MIT License.
