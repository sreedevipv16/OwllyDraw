"""
OwllyDraw — Easy text-to-diagram app using PaperBanana.
Enter methodology text and a caption to generate publication-style diagrams.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import dotenv_values, load_dotenv

# ——— Detailed logging setup (before anything else) ———
APP_DIR = Path(__file__).resolve().parent
LOG_FILE = APP_DIR / "owllydraw.log"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

logging.basicConfig(
    level=logging.DEBUG,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stderr),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
# Reduce noise from third-party libs; keep our app and paperbanana verbose
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("paperbanana").setLevel(logging.DEBUG)

logger = logging.getLogger("owllydraw")

# Read .env from the app directory so the key always comes from the file
_env_path = APP_DIR / ".env"
logger.debug("Loading env from path: %s (exists=%s)", _env_path, _env_path.exists())
load_dotenv(_env_path)
_env = dotenv_values(_env_path)
_api_key_from_file = (_env.get("GOOGLE_API_KEY") or "").strip().strip('"').strip("'")
if _api_key_from_file:
    os.environ["GOOGLE_API_KEY"] = _api_key_from_file
    logger.debug("GOOGLE_API_KEY loaded from .env (length=%d)", len(_api_key_from_file))
else:
    logger.warning("GOOGLE_API_KEY not found or empty in .env")

# Page config (must be first Streamlit command)
st.set_page_config(
    page_title="OwllyDraw — Text to Diagram",
    page_icon="🍌",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Custom CSS for a cleaner look
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 0.25rem;
    }
    .sub-header {
        color: #4a4a6a;
        font-size: 1rem;
        margin-bottom: 1.5rem;
    }
    .stTextArea textarea, .stTextInput input {
        border-radius: 8px;
    }
    div[data-testid="stVerticalBlock"] > div:has(> div.stDownloadButton) {
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<p class="main-header">🍌 OwllyDraw</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Create publication-ready diagrams from text using PaperBanana</p>',
    unsafe_allow_html=True,
)

# API key: always from .env file (already loaded above)
api_key = _api_key_from_file
logger.debug("API key check: present=%s, is_placeholder=%s", bool(api_key), api_key == "your-google-api-key-here")
if not api_key or api_key == "your-google-api-key-here":
    logger.warning("Stopping: missing or placeholder API key")
    st.error(
        "**Missing Google Gemini API key.** "
        "Add `GOOGLE_API_KEY=your-key` to the `.env` file in this project. "
        "Get a key from [Google AI Studio](https://makersuite.google.com/app/apikey)."
    )
    st.stop()

with st.sidebar:
    st.caption("**API key:** loaded from `.env` in this project. Restart the app after changing it.")

# Inputs
methodology = st.text_area(
    "Methodology / description",
    height=200,
    placeholder="e.g. Our framework consists of an encoder that processes input through multi-head self-attention, "
    "followed by a decoder that generates output using cross-attention to encoder representations. "
    "We add a routing mechanism that selects relevant encoder states for each decoder step.",
    help="Describe the process, architecture, or concept you want as a diagram.",
)

caption = st.text_input(
    "Figure caption",
    placeholder="e.g. Overview of our encoder-decoder architecture with sparse routing",
    help="Short title that describes what the diagram shows.",
)

col1, col2 = st.columns([1, 3])
with col1:
    iterations = st.number_input(
        "Refinement rounds",
        min_value=1,
        max_value=5,
        value=2,
        help="More rounds can improve quality but take longer.",
    )

generate = st.button("Generate diagram", type="primary", use_container_width=True)

if generate:
    if not methodology.strip():
        logger.warning("Generate clicked but methodology text empty")
        st.warning("Please enter some methodology or description text.")
        st.stop()
    if not caption.strip():
        logger.warning("Generate clicked but caption empty")
        st.warning("Please enter a figure caption.")
        st.stop()

    methodology_clean = methodology.strip()
    caption_clean = caption.strip()
    logger.info(
        "Generation started: methodology_len=%d, caption_len=%d, iterations=%s",
        len(methodology_clean), len(caption_clean), iterations,
    )

    with st.spinner("Generating diagram… (this may take a minute)"):
        try:
            from paperbanana import DiagramType, GenerationInput, PaperBananaPipeline
            from paperbanana.core.config import Settings

            logger.debug("Building Settings: vlm=gemini/gemini-2.0-flash, image=google_imagen/gemini-3-pro-image-preview, refinement_iterations=%s", iterations)
            settings = Settings(
                vlm_provider="gemini",
                vlm_model="gemini-2.0-flash",
                image_provider="google_imagen",
                image_model="gemini-3-pro-image-preview",
                refinement_iterations=iterations,
            )
            pipeline = PaperBananaPipeline(settings=settings)
            logger.debug("PaperBananaPipeline created, calling pipeline.generate()")

            result = asyncio.run(
                pipeline.generate(
                    GenerationInput(
                        source_context=methodology_clean,
                        communicative_intent=caption_clean,
                        diagram_type=DiagramType.METHODOLOGY,
                    )
                )
            )

            logger.info("Pipeline returned: image_path=%s, iterations_count=%s", getattr(result, "image_path", None), len(getattr(result, "iterations", [])))
            image_path = Path(result.image_path)
            if not image_path.exists():
                logger.error("Diagram output file missing: %s", image_path)
                st.error(f"Diagram was generated but file not found: {image_path}")
                st.stop()

            logger.info("Diagram ready: %s (%d bytes)", image_path, image_path.stat().st_size)
            st.success("Diagram ready.")
            st.image(str(image_path), use_container_width=True)

            png_bytes = image_path.read_bytes()
            st.download_button(
                "Download PNG",
                data=png_bytes,
                file_name=image_path.name,
                mime="image/png",
                use_container_width=True,
            )
        except Exception as e:
            # Log full traceback for debugging
            logger.exception("Generation failed: %s", e)
            # Unwrap tenacity RetryError to show the real API error (e.g. Gemini ClientError)
            try:
                from tenacity import RetryError

                if isinstance(e, RetryError) and getattr(e, "last_attempt", None):
                    cause = e.last_attempt.exception() if e.last_attempt else e.__cause__
                    if cause is not None:
                        logger.debug("Unwrapped RetryError cause: %s", cause)
                        e = cause
            except Exception as unwrap_err:
                logger.debug("Could not unwrap RetryError: %s", unwrap_err)
            err_msg = str(e)
            st.error(
                f"**Generation failed:** {err_msg}\n\n"
                "Common causes: invalid or missing API key, quota exceeded, or the model "
                "not available in your region. Check your key at [Google AI Studio](https://makersuite.google.com/app/apikey)."
            )
