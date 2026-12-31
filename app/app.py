from flask import Flask, jsonify

app = Flask(__name__)

@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    response.headers['Cache-Control'] = 'no-store'
    return response

@app.route('/')
def home():
    return jsonify({
        "project": "AI-Assisted DevSecOps Pipeline",
        "message": "Welcome to our secure application!",
        "status": "Running"
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "Healthy"
    })

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
