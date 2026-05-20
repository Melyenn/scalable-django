import os
import json
import urllib.request
import urllib.error
from pypdf import PdfReader


def get_openrouter_api_key():
    api_key = os.getenv("OPENROUTER_API_KEY")
    return api_key


def extract_text_from_pdf(pdf_path):
    """
    Extract text content from a PDF file.
    """
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


def split_text_into_chunks(text, max_words=3000):
    """
    Split the text into chunks of maximum words.
    """
    words = text.split()
    chunks = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i + max_words])
        chunks.append(chunk)
    return chunks


def call_api_to_summary_text_in_pdf(text, limit_words=300, is_final=True):
    """
    Call OpenRouter API to get a concise summary of the PDF text.
    """
    api_key = get_openrouter_api_key()
    if not api_key:
        raise Exception("OPENROUTER_API_KEY not found in environment or .env file.")

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Scalable Django App"
    }
    
    if is_final:
        prompt = f"Please summarize the following text extracted from a PDF file. Keep the summary under {limit_words} words, clear and focused on the key information. Rely only on the provided text:\n\n{text}"
    else:
        prompt = f"Summarize this section of a PDF document concisely, keeping it under {limit_words} words:\n\n{text}"

    data = {
        "model": "google/gemini-2.5-flash",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": 1000,
        "temperature": 0.0
    }

    
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        # Timeout after 30 seconds
        with urllib.request.urlopen(req, timeout=30) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            summary = res_data["choices"][0]["message"]["content"]
            return summary.strip()
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise Exception(f"OpenRouter API error {e.code}: {error_body}")
    except Exception as e:
        raise Exception(f"Failed to fetch summary from OpenRouter: {str(e)}")


def generate_pdf_summary(pdf_path, max_words_per_chunk=3000, limit_words=150):
    """
    Main service function to extract, chunk, and summarize PDF.
    """
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        return "No text could be extracted from the PDF."
    
    chunks = split_text_into_chunks(text, max_words=max_words_per_chunk)
    
    # If there is only one chunk, summarize it directly
    if len(chunks) == 1:
        return call_api_to_summary_text_in_pdf(chunks[0], limit_words=limit_words, is_final=True)
    
    # Summarize each chunk (Map step)
    chunk_summaries = []
    for chunk in chunks:
        chunk_summary = call_api_to_summary_text_in_pdf(chunk, limit_words=100, is_final=False)
        chunk_summaries.append(chunk_summary)
        
    # Combine chunk summaries and produce the final summary (Reduce step)
    combined_text = "\n\n".join(chunk_summaries)
    return call_api_to_summary_text_in_pdf(combined_text, limit_words=limit_words, is_final=True)


