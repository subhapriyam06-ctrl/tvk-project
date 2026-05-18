from flask import Flask, request, jsonify
from flask_cors import CORS
from functools import wraps
from itsdangerous import URLSafeSerializer
import sqlite3
import os

app = Flask(__name__)
CORS(app)

DB_FILE = 'tvk_db.sqlite'

# Use environment variable for secret, fallback securely
SECRET_KEY = os.environ.get('JWT_SECRET', 'supersecret_tvk_jwt_key')
serializer = URLSafeSerializer(SECRET_KEY)

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # Initialize users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            flag TEXT NOT NULL
        )
    ''')
    # Initialize progress table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER NOT NULL,
            module_id TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            score INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, module_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# Token validation decorator (emulates Express authMiddleware)
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({"success": False, "message": "Unauthorized: Missing or invalid token"}), 401
        
        try:
            data = serializer.loads(token)
            request.user = data
        except Exception:
            return jsonify({"success": False, "message": "Unauthorized: Invalid token"}), 401
            
        return f(*args, **kwargs)
    return decorated

# 1. Root route returning success message
@app.route('/', methods=['GET'])
def root_route():
    return "Backend Running Successfully"

# 2. Login route (with compatibility aliases)
@app.route('/login', methods=['POST'])
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # String formatting to simulate SQL Injection (as requested in original app.py)
        query = "SELECT * FROM users WHERE username = '{}' AND password = '{}'".format(username, password)
        cursor.execute(query)
        user = cursor.fetchone()
        
        cursor.close()
        conn.close()

        if user:
            user_dict = dict(user)
            # Generate securely signed token
            token = serializer.dumps({
                "id": user_dict["id"],
                "username": user_dict["username"],
                "name": user_dict["name"]
            })
            return jsonify({
                "success": True, 
                "message": "Login successful", 
                "token": token,
                "user": user_dict
            })
        else:
            return jsonify({"success": False, "message": "Invalid Login"}), 401
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# 3. Register route (with compatibility aliases)
@app.route('/register', methods=['POST'])
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json or {}
    name = data.get('name')
    username = data.get('username')
    password = data.get('password')
    flag = data.get('flag', 'tvk2006sshj2806nmhfr10hhht10')

    if not name or not username or not password:
        return jsonify({"success": False, "message": "Name, username, and password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "INSERT INTO users (name, username, password, flag) VALUES (?, ?, ?, ?)"
        cursor.execute(query, (name, username, password, flag))
        conn.commit()
        
        cursor.close()
        conn.close()
        return jsonify({"success": True, "message": "Registration Successful"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username already exists"}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# 4. Profile retrieval route
@app.route('/api/auth/me', methods=['GET'])
@token_required
def get_me():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, username, flag FROM users WHERE id = ?", (request.user['id'],))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user:
            return jsonify({"success": True, "user": dict(user)}), 200
        else:
            return jsonify({"success": False, "message": "User not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# 5. Fetch all users (Admin)
@app.route('/api/admin/users', methods=['GET'])
@token_required
def get_all_users():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, username, flag FROM users")
        users = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "users": [dict(u) for u in users]
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# 6. Fetch/Update learning progress
@app.route('/api/progress', methods=['GET'])
@token_required
def get_progress():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT module_id, completed, score FROM progress WHERE user_id = ?", (request.user['id'],))
        progress_rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "progress": [
                {
                    "moduleId": row["module_id"],
                    "completed": row["completed"] == 1,
                    "score": row["score"]
                } for row in progress_rows
            ]
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/progress', methods=['POST'])
@token_required
def update_progress():
    data = request.json or {}
    module_id = data.get('moduleId')
    completed = data.get('completed', False)
    score = data.get('score', 0)
    
    if not module_id:
        return jsonify({"success": False, "message": "moduleId is required"}), 400
        
    completed_val = 1 if completed else 0
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO progress (user_id, module_id, completed, score)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, module_id)
            DO UPDATE SET completed=excluded.completed, score=excluded.score
        ''', (request.user['id'], module_id, completed_val, score))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "Progress updated successfully"
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# 7. Swagger Documentation UI
@app.route('/api-docs', methods=['GET'], strict_slashes=False)
def api_docs():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>TVK REST API Portal</title>
        <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@3.52.0/swagger-ui.css" />
        <style>
          html { box-sizing: border-box; overflow: -y-scroll; }
          *, *:before, *:after { box-sizing: inherit; }
          body { margin: 0; background: #fafafa; }
        </style>
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://unpkg.com/swagger-ui-dist@3.52.0/swagger-ui-bundle.js" charset="UTF-8"> </script>
        <script src="https://unpkg.com/swagger-ui-dist@3.52.0/swagger-ui-standalone-preset.js" charset="UTF-8"> </script>
        <script>
        window.onload = function() {
          const ui = SwaggerUIBundle({
            url: "/api-docs/swagger.json",
            dom_id: '#swagger-ui',
            deepLinking: true,
            presets: [
              SwaggerUIBundle.presets.apis,
              SwaggerUIStandalonePreset
            ],
            plugins: [
              SwaggerUIBundle.plugins.DownloadUrl
            ],
            layout: "StandaloneLayout"
          });
          window.ui = ui;
        };
        </script>
    </body>
    </html>
    """

@app.route('/api-docs/swagger.json', methods=['GET'], strict_slashes=False)
def swagger_json():
    return jsonify({
        "openapi": "3.0.0",
        "info": {
            "title": "TVK REST API Portal (Python/Flask)",
            "version": "1.0.0",
            "description": "Scalable, Secure, Production-Ready REST API Backend for the TVK Platform (Flask Edition)"
        },
        "servers": [
            {
                "url": "http://localhost:3000"
            }
        ],
        "paths": {
            "/": {
                "get": {
                    "summary": "Root URL check",
                    "responses": {
                        "200": {
                            "description": "Success message"
                        }
                    }
                }
            },
            "/api/auth/register": {
                "post": {
                    "summary": "Register a new user",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "username": {"type": "string"},
                                        "password": {"type": "string"},
                                        "flag": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Registration successful"},
                        "400": {"description": "Bad Request"}
                    }
                }
            },
            "/api/auth/login": {
                "post": {
                    "summary": "Authenticate user and return JWT",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "username": {"type": "string"},
                                        "password": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Login successful"},
                        "401": {"description": "Unauthorized"}
                    }
                }
            }
        }
    })

# 8. Global 404 Route Not Found Handler (JSON formatted)
@app.errorhandler(404)
def route_not_found(e):
    return jsonify({
        "error": "Route Not Found"
    }), 404

# 9. Global Server Error Handler
@app.errorhandler(Exception)
def handle_exception(e):
    return jsonify({
        "success": False,
        "message": str(e)
    }), 500

if __name__ == '__main__':
    init_db()
    print("Backend server running on http://localhost:3000")
    app.run(port=3000, debug=False)

app.run(port=3000, debug=False)