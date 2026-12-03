import html

from chalice import Chalice, NotFoundError, Response

from chalicelib.analyze import COLLECTION, DATABASE, analyze_book, connect

import logging

from chalice import Chalice

from chalicelib.analyze import analyze_book

# Your public bucket from Lab 06: change mst3k to your computing ID
BUCKET = "public-uqw6qw"

app = Chalice(app_name="book-analyzer")
# Show the logger.info lines of analyze.py in CloudWatch
logging.getLogger().setLevel(logging.INFO)


@app.on_s3_event(bucket=BUCKET, events=["s3:ObjectCreated:*"], suffix=".txt")
def analyze_new_book(event):
    """Analyze a book when it is uploaded to BUCKET."""
    # TODO: call analyze_book() from chalicelib/analyze.py with the arguments it expects
    analyze_book(event.bucket, event.key)

BOOK_FIELDS = {"runs": 0, "llm_analysis.at": 0}

@app.route("/")
def index():
    """Return the number of books in the collection."""
    client = connect()
    try:
        count = client[DATABASE][COLLECTION].count_documents({})
    finally:
        client.close()
    return {"books": count}


@app.route("/books")
def list_books():
    """Return _id, title, and author of the books, sorted by title; ?author= filters."""
    params = app.current_request.query_params or {}
    query = {}
    if "author" in params:
        query["author"] = params["author"]
    client = connect()
    try:
        cursor = (
            client[DATABASE][COLLECTION]
            .find(query, {"title": 1, "author": 1})
            .sort("title", 1)
        )
        return list(cursor)
    finally:
        client.close()


@app.route("/books/{key}")
def get_book(key):
    """Return the document of one book; 404 if there is none."""
    client = connect()
    try:
        doc = client[DATABASE][COLLECTION].find_one({"_id": key}, BOOK_FIELDS)
    finally:
        client.close()
    if doc is None:
        raise NotFoundError(f"No book with key {key}")
    return doc


@app.route("/page")
def page():
    """Return your book list as a web page for the browser."""
    rows = []
    for book in list_books():
        key = html.escape(book["_id"])
        title = html.escape(book.get("title", "(no title)"))
        author = html.escape(book.get("author", "(unknown author)"))
        rows.append(f'<li><a href="books/{key}">{title}</a> by {author}</li>')
    body = "<!doctype html><title>My books</title><h1>My books</h1><ul>" + "".join(rows) + "</ul>"
    return Response(body=body, status_code=200, headers={"Content-Type": "text/html"})