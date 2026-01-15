import os
import sqlite3
from wsgiref.simple_server import make_server
from urllib.parse import parse_qs
import html
from datetime import datetime

base_dir = os.path.dirname(__file__)
db_path = os.path.join(base_dir, 'database.sqlite')
conn = sqlite3.connect(db_path, check_same_thread=False)
conn.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL)')
conn.commit()

def h(v):
    return html.escape(v if isinstance(v, str) else str(v), quote=True)

def read_body(environ):
    try:
        length = int(environ.get('CONTENT_LENGTH') or 0)
    except ValueError:
        length = 0
    body = environ['wsgi.input'].read(length) if length > 0 else b''
    return parse_qs(body.decode('utf-8'))

def redirect(start_response, location):
    start_response('302 Found', [('Location', location)])
    return [b'']

def layout(title, body_html):
    return f'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>{h(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font-family: system-ui, Arial, sans-serif; margin: 24px; }}
a {{ text-decoration: none; color: #0a66c2; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 12px; }}
th, td {{ border: 1px solid #ddd; padding: 8px; }}
th {{ background: #f5f5f5; text-align: left; }}
.actions a {{ margin-right: 8px; }}
.error {{ background: #ffe5e5; color: #a60000; padding: 8px; margin: 8px 0; }}
form {{ max-width: 440px; }}
label {{ display: block; margin-top: 12px; }}
input[type=text], input[type=email] {{ width: 100%; padding: 8px; box-sizing: border-box; }}
.btn {{ margin-top: 12px; padding: 8px 12px; background: #0a66c2; color: #fff; border: none; cursor: pointer; display:inline-block; }}
.btn.secondary {{ background: #777; }}
nav {{ margin-bottom: 16px; }}
</style>
</head>
<body>
<nav>
<a href="/">Users</a> |
<a href="/create">Create</a>
</nav>
{body_html}
</body>
</html>'''

def list_users():
    cur = conn.execute('SELECT id, name, email, created_at FROM users ORDER BY id DESC')
    rows = cur.fetchall()
    if not rows:
        return '<h2>Users</h2><p>No users found.</p>'
    items = []
    for r in rows:
        items.append(f'''<tr>
<td>{h(r[0])}</td>
<td>{h(r[1])}</td>
<td>{h(r[2])}</td>
<td>{h(r[3])}</td>
<td class="actions">
<a href="/edit?id={h(r[0])}">Edit</a>
<a href="/delete?id={h(r[0])}">Delete</a>
</td>
</tr>''')
    return '''<h2>Users</h2>
<table>
<thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Created</th><th>Actions</th></tr></thead>
<tbody>''' + ''.join(items) + '''</tbody>
</table>'''

def create_get(errors=None, name='', email=''):
    err = f'''<div class="error">{h(', '.join(errors))}</div>''' if errors else ''
    return f'''<h2>Create User</h2>
{err}
<form method="post" action="/create">
<label>Name
<input type="text" name="name" value="{h(name)}">
</label>
<label>Email
<input type="email" name="email" value="{h(email)}">
</label>
<button class="btn" type="submit">Save</button>
<a class="btn secondary" href="/" style="text-align:center;">Cancel</a>
</form>'''

def edit_get(user, errors=None, name=None, email=None):
    err = f'''<div class="error">{h(', '.join(errors))}</div>''' if errors else ''
    n = name if name is not None else user['name']
    e = email if email is not None else user['email']
    return f'''<h2>Edit User</h2>
{err}
<form method="post" action="/edit?id={h(user['id'])}">
<label>Name
<input type="text" name="name" value="{h(n)}">
</label>
<label>Email
<input type="email" name="email" value="{h(e)}">
</label>
<button class="btn" type="submit">Update</button>
<a class="btn secondary" href="/" style="text-align:center;">Cancel</a>
</form>'''

def delete_get(user):
    return f'''<h2>Delete User</h2>
<p>Delete {h(user['name'])} ({h(user['email'])})?</p>
<form method="post" action="/delete?id={h(user['id'])}">
<input type="hidden" name="confirm" value="yes">
<button class="btn" type="submit">Delete</button>
<a class="btn secondary" href="/" style="text-align:center;">Cancel</a>
</form>'''

def get_user(user_id):
    cur = conn.execute('SELECT id, name, email, created_at FROM users WHERE id = ?', (user_id,))
    row = cur.fetchone()
    if not row:
        return None
    return {'id': row[0], 'name': row[1], 'email': row[2], 'created_at': row[3]}

def application(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET').upper()
    path = environ.get('PATH_INFO') or '/'
    query = parse_qs(environ.get('QUERY_STRING', ''))
    if path == '/':
        html_body = layout('User Management', list_users())
        start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
        return [html_body.encode('utf-8')]
    if path == '/create':
        if method == 'POST':
            data = read_body(environ)
            name = (data.get('name') or [''])[0].strip()
            email = (data.get('email') or [''])[0].strip()
            errors = []
            if not name:
                errors.append('Name is required')
            if not email or '@' not in email:
                errors.append('Valid email is required')
            if errors:
                html_body = layout('Create User', create_get(errors, name, email))
                start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
                return [html_body.encode('utf-8')]
            try:
                conn.execute('INSERT INTO users (name, email, created_at) VALUES (?, ?, ?)', (name, email, datetime.utcnow().isoformat()))
                conn.commit()
                return redirect(start_response, '/')
            except sqlite3.IntegrityError:
                html_body = layout('Create User', create_get(['Email already exists'], name, email))
                start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
                return [html_body.encode('utf-8')]
        html_body = layout('Create User', create_get())
        start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
        return [html_body.encode('utf-8')]
    if path == '/edit':
        id_val = (query.get('id') or [''])[0]
        try:
            user_id = int(id_val)
        except ValueError:
            start_response('404 Not Found', [('Content-Type', 'text/html; charset=utf-8')])
            return [layout('Not Found', '<h2>Not Found</h2><p>The requested item could not be found.</p>').encode('utf-8')]
        user = get_user(user_id)
        if not user:
            start_response('404 Not Found', [('Content-Type', 'text/html; charset=utf-8')])
            return [layout('Not Found', '<h2>Not Found</h2><p>The requested item could not be found.</p>').encode('utf-8')]
        if method == 'POST':
            data = read_body(environ)
            name = (data.get('name') or [''])[0].strip()
            email = (data.get('email') or [''])[0].strip()
            errors = []
            if not name:
                errors.append('Name is required')
            if not email or '@' not in email:
                errors.append('Valid email is required')
            if errors:
                html_body = layout('Edit User', edit_get(user, errors, name, email))
                start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
                return [html_body.encode('utf-8')]
            try:
                conn.execute('UPDATE users SET name = ?, email = ? WHERE id = ?', (name, email, user_id))
                conn.commit()
                return redirect(start_response, '/')
            except sqlite3.IntegrityError:
                html_body = layout('Edit User', edit_get(user, ['Email already exists'], name, email))
                start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
                return [html_body.encode('utf-8')]
        html_body = layout('Edit User', edit_get(user))
        start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
        return [html_body.encode('utf-8')]
    if path == '/delete':
        id_val = (query.get('id') or [''])[0]
        try:
            user_id = int(id_val)
        except ValueError:
            start_response('404 Not Found', [('Content-Type', 'text/html; charset=utf-8')])
            return [layout('Not Found', '<h2>Not Found</h2><p>The requested item could not be found.</p>').encode('utf-8')]
        user = get_user(user_id)
        if not user:
            start_response('404 Not Found', [('Content-Type', 'text/html; charset=utf-8')])
            return [layout('Not Found', '<h2>Not Found</h2><p>The requested item could not be found.</p>').encode('utf-8')]
        if method == 'POST':
            data = read_body(environ)
            confirm = (data.get('confirm') or [''])[0]
            if confirm == 'yes':
                conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
                conn.commit()
                return redirect(start_response, '/')
        html_body = layout('Delete User', delete_get(user))
        start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
        return [html_body.encode('utf-8')]
    start_response('404 Not Found', [('Content-Type', 'text/html; charset=utf-8')])
    return [layout('Not Found', '<h2>Not Found</h2><p>The requested item could not be found.</p>').encode('utf-8')]

if __name__ == '__main__':
    with make_server('localhost', 8000, application) as httpd:
        httpd.serve_forever()

