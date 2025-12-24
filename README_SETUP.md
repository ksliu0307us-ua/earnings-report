# Setup Instructions

## Prerequisites

### Option 1: With Docker (Recommended for Submission)
1. Install Docker Desktop: https://www.docker.com/products/docker-desktop
2. Verify installation: `docker --version`
3. Build and run using `./run.sh` or the commands in README.md

### Option 2: Local Testing (Without Docker)
1. Create a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. (Optional) Set up environment variables:
   Create a `.env` file:
   ```
   OPENAI_API_KEY=your_key_here
   ```
   Note: The system works in mock mode without an API key.

4. Test locally:
   ```bash
   python test_local.py
   ```

5. Run the FastAPI server:
   ```bash
   cd src
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

## Troubleshooting

### Docker not found
- Install Docker Desktop from https://www.docker.com/products/docker-desktop
- Restart your terminal after installation
- Verify with: `docker --version`

### Import errors
- Make sure you're in the project root directory
- Check that `PYTHONPATH` includes the project root (or use `python -m` commands)

### API Key issues
- The system works without an API key (uses mock responses)
- To use real LLM: set `OPENAI_API_KEY` in `.env` file or environment variables

