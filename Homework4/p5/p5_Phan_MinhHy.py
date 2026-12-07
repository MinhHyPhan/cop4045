"""A small Flask comment board backed by a local SQLite database."""

import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, session, url_for


APP_DIR = Path(__file__).resolve().parent
DATABASE = APP_DIR / "comments.db"
UPLOAD_DIR = APP_DIR / "static" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {".gif", ".jpeg", ".jpg", ".png", ".webp"}
MAX_UPLOAD_SIZE = 5 * 1024 * 1024
HASHTAG_PATTERN = re.compile(r"(?<!\w)#([A-Za-z0-9_]+)")

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY", "local-comment-board-development-key"
)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE


@contextmanager
def get_db_connection():
    """Open a database connection and return rows by column name."""
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    """Create the comments table if this is the first application run."""
    with get_db_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL,
                hashtags TEXT NOT NULL,
                image_filename TEXT
            )
            """
        )
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(comments)")
        }
        if "image_filename" not in columns:
            connection.execute("ALTER TABLE comments ADD COLUMN image_filename TEXT")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_id INTEGER NOT NULL,
                author TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL,
                image_filename TEXT,
                FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE
            )
            """
        )
        reply_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(replies)")
        }
        if "image_filename" not in reply_columns:
            connection.execute("ALTER TABLE replies ADD COLUMN image_filename TEXT")
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_replies_comment_id ON replies(comment_id)"
        )


def has_valid_image_signature(data, extension):
    signatures = {
        ".gif": data.startswith((b"GIF87a", b"GIF89a")),
        ".jpeg": data.startswith(b"\xff\xd8\xff"),
        ".jpg": data.startswith(b"\xff\xd8\xff"),
        ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    }
    return signatures.get(extension, False)


class InvalidImageError(ValueError):
    pass


def save_uploaded_image(uploaded_image):
    extension = Path(uploaded_image.filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise InvalidImageError("Choose a GIF, JPEG, PNG, or WebP image.")

    image_header = uploaded_image.read(12)
    uploaded_image.seek(0)
    if not has_valid_image_signature(image_header, extension):
        raise InvalidImageError("The uploaded file is not a valid supported image.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    image_filename = f"{uuid.uuid4().hex}{extension}"
    image_path = UPLOAD_DIR / image_filename
    try:
        uploaded_image.save(image_path)
    except OSError:
        if image_path.exists():
            image_path.unlink()
        raise
    return image_filename, image_path


def remove_uploaded_image(image_path):
    if image_path is not None and image_path.exists():
        image_path.unlink()


def add_replies_to_comments(comments):
    comments = [dict(comment) for comment in comments]
    if not comments:
        return comments

    comment_ids = [comment["id"] for comment in comments]
    placeholders = ", ".join("?" for _ in comment_ids)
    with get_db_connection() as connection:
        replies = connection.execute(
            f"""
            SELECT comment_id, author, body, created_at, image_filename
            FROM replies
            WHERE comment_id IN ({placeholders})
            ORDER BY id
            """,
            comment_ids,
        ).fetchall()

    replies_by_comment = {comment_id: [] for comment_id in comment_ids}
    for reply in replies:
        replies_by_comment[reply["comment_id"]].append(dict(reply))
    for comment in comments:
        comment["replies"] = replies_by_comment[comment["id"]]
    return comments


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "name" in request.form:
            name = request.form.get("name", "").strip()
            if not name:
                flash("Please enter your name.")
            elif len(name) > 80:
                flash("Your name must be 80 characters or fewer.")
            else:
                session["username"] = name
            return redirect(url_for("index"))

        author = session.get("username")
        body = request.form.get("comment", "").strip()
        uploaded_image = request.files.get("image")
        has_upload = uploaded_image is not None and bool(uploaded_image.filename)
        if not author:
            flash("Enter your name before posting a comment.")
        elif len(body) > 2000:
            flash("Comments must be 2,000 characters or fewer.")
        elif not body and not has_upload:
            flash("Please enter a comment or choose an image.")
        else:
            image_filename = None
            image_path = None
            if has_upload:
                try:
                    image_filename, image_path = save_uploaded_image(uploaded_image)
                except InvalidImageError as error:
                    flash(str(error))
                    return redirect(url_for("index"))

            hashtags = list(dict.fromkeys(HASHTAG_PATTERN.findall(body)))
            created_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
            try:
                with get_db_connection() as connection:
                    connection.execute(
                        """
                        INSERT INTO comments
                            (author, body, created_at, hashtags, image_filename)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            author,
                            body,
                            created_at,
                            ", ".join(f"#{tag}" for tag in hashtags),
                            image_filename,
                        ),
                    )
            except sqlite3.Error:
                remove_uploaded_image(image_path)
                raise
            flash("Your comment was posted.")
        return redirect(url_for("index"))

    with get_db_connection() as connection:
        comments = connection.execute(
            """
            SELECT id, author, body, created_at, hashtags, image_filename
            FROM comments ORDER BY id DESC
            """
        ).fetchall()
    return render_template(
        "index.html",
        comments=add_replies_to_comments(comments),
        username=session.get("username"),
    )


@app.route("/search")
def search():
    author = request.args.get("author", "").strip()
    items = request.args.get("items", "").strip()
    terms = [term for term in re.split(r"[\s,]+", items) if term]
    query = """
        SELECT id, author, body, created_at, hashtags, image_filename
        FROM comments
    """
    conditions = []
    parameters = []

    if author:
        escaped_author = author.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        conditions.append("author LIKE ? ESCAPE '!' COLLATE NOCASE")
        parameters.append(f"%{escaped_author}%")

    for term in terms:
        escaped_term = term.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        conditions.append("body LIKE ? ESCAPE '!' COLLATE NOCASE")
        parameters.append(f"%{escaped_term}%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY id DESC"

    with get_db_connection() as connection:
        comments = connection.execute(query, parameters).fetchall()
    return render_template(
        "search.html",
        comments=add_replies_to_comments(comments),
        author=author,
        items=items,
        username=session.get("username"),
    )


@app.route("/reply/<int:comment_id>", methods=["POST"])
def reply(comment_id):
    author = session.get("username")
    body = request.form.get("body", "").strip()
    uploaded_image = request.files.get("image")
    has_upload = uploaded_image is not None and bool(uploaded_image.filename)
    if not author:
        flash("Enter your name before replying.")
    elif len(body) > 1000:
        flash("Replies must be 1,000 characters or fewer.")
    elif not body and not has_upload:
        flash("Enter a reply or choose an image.")
    else:
        with get_db_connection() as connection:
            post_exists = connection.execute(
                "SELECT 1 FROM comments WHERE id = ?", (comment_id,)
            ).fetchone()

        if not post_exists:
            flash("That post no longer exists.")
        else:
            image_filename = None
            image_path = None
            if has_upload:
                try:
                    image_filename, image_path = save_uploaded_image(uploaded_image)
                except InvalidImageError as error:
                    flash(str(error))
                    return redirect(url_for("index"))

            created_at = datetime.now().astimezone().strftime(
                "%Y-%m-%d %H:%M:%S %Z"
            )
            try:
                with get_db_connection() as connection:
                    connection.execute(
                        """
                        INSERT INTO replies
                            (comment_id, author, body, created_at, image_filename)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (comment_id, author, body, created_at, image_filename),
                    )
            except sqlite3.Error:
                remove_uploaded_image(image_path)
                raise
            flash("Your reply was posted.")
    return redirect(url_for("index"))


@app.errorhandler(413)
def request_entity_too_large(_error):
    flash("Uploads must be 5 MB or smaller.")
    return redirect(url_for("index"))


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("username", None)
    return redirect(url_for("index"))


initialize_database()


if __name__ == "__main__":
    app.run(debug=True)