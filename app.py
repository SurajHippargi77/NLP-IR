import os
import re
from difflib import SequenceMatcher
import PyPDF2
from flask import Flask, request, jsonify, render_template, send_from_directory, abort, url_for
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
DOCUMENT_FOLDER = "documents"


def normalize_text(text):
    """Lowercases and normalizes spacing/punctuation for robust matching."""
    text = text.lower().replace("_", " ").replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def extract_text(path):
    """Extracts text from PDF and returns a lowercase string."""
    text = ""
    try:
        with open(path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                content = page.extract_text()
                if content:
                    text += content + " "
    except Exception as e:
        print(f"Error reading {path}: {e}")
    return normalize_text(text)

def load_corpus():
    """Loads all PDFs into a list for the IR model."""
    docs = []
    filenames = []
    filename_texts = []
    if os.path.exists(DOCUMENT_FOLDER):
        for file in os.listdir(DOCUMENT_FOLDER):
            if file.lower().endswith(".pdf"):
                path = os.path.join(DOCUMENT_FOLDER, file)
                content = extract_text(path)
                filename_text = normalize_text(os.path.splitext(file)[0])
                # Keep every uploaded PDF searchable even if text extraction is weak/empty.
                searchable_text = f"{filename_text} {filename_text} {content}".strip()
                docs.append(searchable_text)
                filenames.append(file)
                filename_texts.append(filename_text)
    return docs, filenames, filename_texts

def count_occurrences(text, query):
    """Count exact phrase matches; fallback to word co-occurrence for multi-word queries."""
    phrase_count = text.count(query)
    if phrase_count > 0:
        return phrase_count

    words = [w for w in query.split() if w]
    if len(words) <= 1:
        return phrase_count

    # If phrase ordering/spacing differs in extracted text, estimate by term overlap.
    word_counts = [text.count(word) for word in words]
    return min(word_counts) if word_counts else 0

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download/<path:filename>')
def download(filename):
    normalized = os.path.basename(filename)
    if not normalized.lower().endswith('.pdf'):
        abort(404)
    path = os.path.join(DOCUMENT_FOLDER, normalized)
    if not os.path.isfile(path):
        abort(404)
    return send_from_directory(DOCUMENT_FOLDER, normalized, as_attachment=True)

@app.route('/search', methods=['POST'])
def search():
    query = normalize_text(request.json.get("query", ""))
    if not query:
        return jsonify([])

    corpus, filenames, filename_texts = load_corpus()
    
    if not corpus:
        return jsonify([])

    # ngram_range=(1, 2) creates both unigrams (chocolate) and bigrams (chocolate cake)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(corpus)
    
    # Vectorize the user query
    query_vec = vectorizer.transform([query])
    
    # Compute Cosine Similarity between query and all documents
    # This measures the 'angle' between vectors in N-dimensional space
    scores = cosine_similarity(query_vec, tfidf_matrix).flatten()
    
    results = []
    for i, score in enumerate(scores):
        title_match = query in filename_texts[i]
        content_match = query in corpus[i]
        if score > 0 or title_match or content_match:
            # Count the exact occurrence of the N-gram phrase
            count = count_occurrences(corpus[i], query)
            boosted_score = float(score)
            if title_match:
                boosted_score = max(boosted_score, 0.95)
            results.append({
                "title": filenames[i],
                "score": round(boosted_score, 4),
                "occurrences": count,
                "download_url": url_for('download', filename=filenames[i])
            })

    # Fallback for misspellings and close recipe-name queries (e.g., "panner" -> "paneer").
    if not results:
        for i, title_text in enumerate(filename_texts):
            word_similarities = [
                SequenceMatcher(None, query, word).ratio()
                for word in title_text.split()
            ]
            title_similarity = max(
                [SequenceMatcher(None, query, title_text).ratio()] + word_similarities
            )
            if title_similarity >= 0.68:
                results.append({
                    "title": filenames[i],
                    "score": round(float(title_similarity), 4),
                    "occurrences": count_occurrences(corpus[i], query),
                    "download_url": url_for('download', filename=filenames[i])
                })
    
    # Sort by relevance score first, then phrase frequency as a tie-breaker.
    results = sorted(results, key=lambda x: (x['score'], x['occurrences']), reverse=True)
    return jsonify(results)

if __name__ == "__main__":
    app.run(debug=True)