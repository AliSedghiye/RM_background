from flask import Flask, request, render_template, send_file, abort
from werkzeug.utils import secure_filename
import os
from remove import remove
from PIL import Image

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "uploads")

# Ensure uploads is a directory; if a file exists at that path, remove it and create the dir.
if os.path.exists(UPLOAD_FOLDER):
    if not os.path.isdir(UPLOAD_FOLDER):
        os.remove(UPLOAD_FOLDER)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
else:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    app.logger.debug("request.files: %s", request.files)
    file = request.files.get("image")  # must match the form input name
    if file is None or file.filename == "":
        app.logger.debug("No file uploaded or empty filename")
        return abort(400, "No file uploaded")
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    input_image = Image.open(filepath)
    output_image = remove(input_image)
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'output_' + filename)
    output_image.save(output_path)

    return send_file(output_path, mimetype="image/jpeg")

if __name__ == '__main__':
    app.run(debug=True)