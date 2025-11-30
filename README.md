# DeepTulu

A powerful, autonomous research agent capable of performing deep, multi-step research tasks. Built with a modern React frontend and a robust Python backend, it leverages the [DR-Tulu](https://github.com/rlresearch/dr-tulu) agent architecture.

![DeepTulu Interface](assets/interface_landing.png)

## Features

-   **Deep Research Capabilities**: Performs multi-step reasoning and searching to answer complex questions.
-   **Live Agent Theater**: Watch the agent "think" in real-time, observing its reasoning process and tool usage.
-   **Dynamic Research Modes**:
    -   **Exact Answer**: Concise, direct answers.
    -   **Brief Report**: Short, summarized reports.
    -   **Deep Report**: Comprehensive, detailed research reports.
-   **Live Feed**: Real-time updates of research progress, including search queries and findings.
-   **Search History**: Automatically saves and deduplicates recent research queries.
-   **File Upload**: Analyze PDF documents as part of the research context.

## Screenshots

### Active Research
Watch the agent think and search in real-time.
![Active Research](assets/interface_research.png)

### Final Report
Receive a comprehensive, cited answer.
![Final Report](assets/interface_report.png)

## Prerequisites

-   **Python 3.11+**
-   **Node.js 18+**
-   **Ollama**: Running locally with the `hf.co/mradermacher/DR-Tulu-8B-GGUF:Q5_K_M` model (or similar).

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/vipervs/DeepTulu.git
    cd DeepTulu
    ```

2.  **Backend Setup** (using `uv`):
    ```bash
    cd backend
    uv sync
    ```
    
    Or using traditional `venv`:
    ```bash
    cd backend
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pip install -e ../dr-tulu/agent
    ```

3.  **Frontend Setup**:
    ```bash
    cd frontend
    npm install
    ```

## Usage

1.  **Start Ollama**:
    Ensure Ollama is running:
    ```bash
    ollama serve
    ```

2.  **Start the Backend**:
    ```bash
    cd backend
    uv run python main.py
    ```
    
    Or if using `venv`:
    ```bash
    cd backend
    source venv/bin/activate
    python main.py
    ```
    The backend runs on `http://localhost:8000`.

3.  **Start the Frontend**:
    ```bash
    cd frontend
    npm run dev
    ```
    The frontend runs on `http://localhost:5173`.

4.  **Open your browser** and navigate to `http://localhost:5173`.

## Credits

This project is built upon the excellent work of the [DR-Tulu](https://github.com/rlresearch/dr-tulu) research agent. We have extended it with a modern web interface and additional features for usability.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE) for details.
