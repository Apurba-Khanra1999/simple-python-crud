# Basic User Management (Python WSGI)

A simple, dependency-free CRUD application for managing users.

## Features

- **No Frameworks**: Built using Python's standard `wsgiref` and `sqlite3`.
- **Single File**: Logic contained in `app.py`.
- **SQLite Database**: Automatically creates `database.sqlite`.
- **Operations**: List, Create, Edit, and Delete users.

## Requirements

- Python 3.x

## How to Run

1.  Open a terminal in the project directory.
2.  Run the application:
    ```bash
    python app.py
    ```
3.  Open your browser to [http://localhost:8000](http://localhost:8000).

## Project Structure

- `app.py`: Main application logic (Server, Router, Views, Database).
- `database.sqlite`: SQLite database file (created on first run).
