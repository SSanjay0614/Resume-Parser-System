# Resume Builder and Parser System

This system helps in building and parsing resumes using a combination of Python FastAPI backend and Ollama with the Mistral model for AI-powered parsing.

## Prerequisites

Before running the system, make sure you have the following installed:
- Python 3.8 or higher
- pip (Python package installer)
- Git

## Installation Steps

1. **Clone the Repository**
   ```bash
   git clone https://github.com/SSanjay0614/resume-builder.git
   cd resume-builder
   ```

2. **Install Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Ollama**
   
   Windows Users:
   - Download and install the Ollama Windows installer from: https://ollama.ai/download
   - After installation, open Command Prompt or PowerShell and verify the installation:
   ```bash
   ollama --version
   ```

   macOS Users:
   - Install using Homebrew:
   ```bash
   brew install ollama
   ```

   Linux Users:
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

4. **Install Mistral Model**
   
   After installing Ollama, run:
   ```bash
   ollama pull mistral
   ```

## Running the System

1. **Start Ollama Service**
   
   Open a new terminal and run:
   ```bash
   ollama run mistral
   ```

2. **Start the FastAPI Server**
   
   Open another terminal in the project directory and run:
   ```bash
   uvicorn api:app --reload
   ```
   The server will start at `http://localhost:8000`

## Usage

1. Open your web browser and navigate to `http://localhost:8000`
2. Upload your resume through the web interface
3. The system will parse your resume and provide structured information

## Project Structure

- `api.py`: Main FastAPI application file
- `resume_parser.py`: Resume parsing logic
- `static/`: Contains frontend files
- `uploads/`: Directory for temporary resume storage
- `resumes/`: Directory for processed resumes

## Troubleshooting

1. If you encounter permission issues with Ollama:
   - Make sure you're running commands with appropriate permissions
   - For Linux/macOS users, you might need to use `sudo`

2. If the server doesn't start:
   - Check if all dependencies are installed correctly
   - Verify that no other service is using port 8000
   - Ensure Ollama service is running

3. If resume parsing fails:
   - Check if Mistral model is properly installed
   - Verify that Ollama service is running
   - Check the supported resume file formats (PDF, DOCX)

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License.
