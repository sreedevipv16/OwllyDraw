# OwllyDraw

Create **publication-ready diagrams from text** using [PaperBanana](https://github.com/llmsresearch/paperbanana) — an AI-powered pipeline that turns methodology descriptions into academic-style figures.

## Prerequisites

- **Python 3.10+**
- **Google Gemini API key** (free at [Google AI Studio](https://makersuite.google.com/app/apikey))

## Setup

1. **Clone or open this project**, then create a virtual environment (recommended):

   ```bash
   cd OwllyDraw
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your API key:**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set your key:

   ```
   GOOGLE_API_KEY=your-actual-key-here
   ```

## Run the app

```bash
streamlit run app.py
```

Your browser will open to the app. Enter your methodology text and a figure caption, then click **Generate diagram**. The first run may take a minute while the pipeline runs.

## Usage tips

- **Methodology text**: Describe the process, architecture, or workflow you want illustrated (e.g. “Our model has an encoder, then a decoder, with attention between them”).
- **Figure caption**: A short title for the diagram (e.g. “Overview of the encoder–decoder architecture”).
- **Refinement rounds**: Higher values can improve quality but take longer (default: 2).

## How it works

OwllyDraw uses PaperBanana’s multi-agent pipeline (Retriever → Planner → Stylist → Visualizer → Critic) with Google Gemini to produce diagrams that match academic style and your description.

## License

This app is MIT-licensed. PaperBanana is also MIT; see [PaperBanana](https://github.com/llmsresearch/paperbanana) for details and citation.
