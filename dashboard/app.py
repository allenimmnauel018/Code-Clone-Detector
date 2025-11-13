from flask import Flask, render_template, send_from_directory
import os

app = Flask(__name__)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), 'results')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/results/<path:filename>')
def serve_results(filename):
    return send_from_directory(RESULTS_DIR, filename)

if __name__ == '__main__':
    app.run(debug=True, port=5050)
