from flask import Flask, request, render_template
import os
from remove import remove
from PIL import Image

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads/'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/remove-bg', methods=['POST'])
def remove_bg():
    if 'file' not in request.files:
        return 'No file part', 400
    file = request.files['file']
    if file.filename == '':
        return 'No selected file', 400
    if file:
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'output_' + file.filename)
        file.save(input_path)
        
        input_image = Image.open(input_path)
        output_image = remove(input_image)
        output_image.save(output_path)

        return render_template('result.html', output_image='uploads/output_' + file.filename)

if __name__ == '__main__':
    app.run(debug=True)